#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Build and verify release artifacts with SHA-256 checksums.

Does NOT publish or deploy anything. Produces:
  - Per-skill ZIP packages (valid for Claude.ai / ChatGPT Desktop upload).
  - Canonical `.agents/skills/` bundle ZIP.
  - Platform adapter bundle ZIPs (claude-code, cline, continue, etc.).
  - `manifest.json` with version, commit, artifact sizes, and SHA-256 hashes.
  - `SHA256SUMS.txt` compatible with `sha256sum -c`.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"
ZIP_FIXED_DATE = (2026, 1, 1, 0, 0, 0)


def _ensure_utf8_stdio() -> None:
    """Make console output UTF-8 regardless of the locale code page.

    Release paths may contain non-ASCII characters; on Windows the default
    cp1252 console would raise UnicodeEncodeError when printing them.
    """
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load tool module from {TOOL_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_output(*args: str) -> str | None:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    return res.stdout.strip()


def current_commit() -> str:
    """Provenance for the manifest, without overclaiming.

    Returns "unknown" unless REPO_ROOT is itself the git worktree root
    (a parent repository's HEAD does not describe this tree). A dirty
    working tree is marked "-dirty" because the artifacts were built
    from uncommitted content, not from the named commit alone.
    """
    toplevel = _git_output("rev-parse", "--show-toplevel")
    if not toplevel:
        return "unknown"
    if os.path.normcase(str(Path(toplevel).resolve())) != os.path.normcase(
        str(REPO_ROOT.resolve())
    ):
        return "unknown"
    head = _git_output("rev-parse", "--short=12", "HEAD")
    if not head:
        return "unknown"
    status = _git_output("status", "--porcelain")
    if status is None:
        return "unknown"
    return head + "-dirty" if status else head

def _write_deterministic_zip(zip_path: Path, entries: list[tuple[str, Path]]) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".rel-", suffix=".zip.tmp", dir=zip_path.parent)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for arc, src_path in sorted(entries, key=lambda x: x[0]):
                zi = zipfile.ZipInfo(arc, date_time=ZIP_FIXED_DATE)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.create_system = 3
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, src_path.read_bytes())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, zip_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def _verify_zip(zip_path: Path, expected_entries: dict[str, Path]) -> list[str]:
    problems: list[str] = []
    with zipfile.ZipFile(zip_path) as zf:
        if zf.testzip() is not None:
            problems.append(f"{zip_path.name}: corrupt ZIP archive")
            return problems
        names = zf.namelist()
        if sorted(names) != sorted(expected_entries):
            problems.append(f"{zip_path.name}: entry mismatch")
            return problems
        for arc, src in expected_entries.items():
            if zf.read(arc) != src.read_bytes():
                problems.append(f"{zip_path.name}: byte mismatch for {arc}")
        for info in zf.infolist():
            if (
                info.date_time != ZIP_FIXED_DATE
                or info.create_system != 3
                or info.external_attr != (0o100644 << 16)
            ):
                problems.append(f"{zip_path.name}: non-deterministic entry metadata for {info.filename}")
    return problems


def _is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction and is_junction():
        return True
    if os.name == "nt":
        try:
            attrs = os.lstat(path).st_file_attributes  # type: ignore[attr-defined]
            if attrs & 0x400:
                return True
        except (OSError, AttributeError):
            pass
    return False


def _has_release_marker(out_dir: Path) -> bool:
    """True if out_dir looks like a prior release output of this tool.

    The marker is a regular (non-symlink) manifest.json that parses as
    this project's release manifest. Anything else is treated as user
    data that must never be replaced wholesale.
    """
    manifest = out_dir / "manifest.json"
    if _is_link_or_junction(manifest) or not manifest.is_file():
        return False
    try:
        if manifest.stat().st_size > 1024 * 1024:
            return False
        text = manifest.read_text(encoding="utf-8")

        def _no_duplicates(pairs: list) -> dict:
            obj: dict = {}
            for key, value in pairs:
                if key in obj:
                    raise ValueError(f"duplicate JSON key {key!r}")
                obj[key] = value
            return obj

        data = json.loads(text, object_pairs_hook=_no_duplicates)
    except (OSError, ValueError):
        return False
    if not (
        isinstance(data, dict)
        and data.get("name") == "naab-skills"
        and isinstance(data.get("version"), str)
        and re.fullmatch(r"\d+\.\d+\.\d+", data["version"])
        and isinstance(data.get("artifact_count"), int)
        and isinstance(data.get("artifacts"), list)
        and data["artifact_count"] == len(data["artifacts"])
        and len(data["artifacts"]) > 0
    ):
        return False
    return all(
        isinstance(a, dict)
        and isinstance(a.get("path"), str)
        and isinstance(a.get("sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", a["sha256"])
        and isinstance(a.get("bytes"), int)
        for a in data["artifacts"]
    )


def _replaceable_problem(out_dir: Path) -> str | None:
    """None if out_dir may be replaced, else a refusal reason.

    New and empty directories are fine, as is a prior release directory
    (manifest.json marker). A non-empty directory without the marker is
    refused: replacing it would delete arbitrary user data.
    """
    if not out_dir.exists():
        return None
    if not out_dir.is_dir():
        return f"output path exists and is not a directory: {out_dir}"
    try:
        has_entries = any(out_dir.iterdir())
    except OSError as exc:
        return f"cannot list output directory {out_dir}: {exc}"
    if not has_entries or _has_release_marker(out_dir):
        return None
    return (
        f"refusing to replace non-empty output directory without a prior "
        f"naab-skills manifest.json marker: {out_dir} "
        "(choose an empty/new directory, or remove it yourself first)"
    )


STAGING_MARKER = ".naab-release-staging"


def _clean_stale_staging(parent: Path) -> None:
    """Remove leftover .naab-release-* staging dirs from crashed builds.

    Only real directories this tool marked as its own staging (marker
    file written at creation, or a completed release manifest from a
    build that crashed before the swap) are removed. A foreign
    directory that merely shares the name prefix is user data and is
    left in place with a warning; symlinks/files are never removed.
    """
    if not parent.is_dir():
        return
    try:
        entries = sorted(parent.iterdir())
    except OSError:
        return
    for entry in entries:
        if not entry.name.startswith(".naab-release-"):
            continue
        if _is_link_or_junction(entry) or not entry.is_dir():
            print(
                f"warning: stale release staging entry left in place "
                f"(not a plain directory): {entry}",
                file=sys.stderr,
            )
            continue
        marker = entry / STAGING_MARKER
        marker_ok = False
        if marker.is_file() and not _is_link_or_junction(marker):
            try:
                marker_ok = (
                    marker.read_text(encoding="utf-8")
                    == "naab-skills release staging directory; safe to delete.\n"
                )
            except OSError:
                marker_ok = False
        if not (marker_ok or _has_release_marker(entry)):
            print(
                f"warning: directory left in place (no naab-skills staging "
                f"marker, not removed): {entry}",
                file=sys.stderr,
            )
            continue
        try:
            shutil.rmtree(entry)
            print(f"warning: removed stale release staging directory: {entry}", file=sys.stderr)
        except OSError as exc:
            print(
                f"warning: could not remove stale release staging directory "
                f"'{entry}': {exc}",
                file=sys.stderr,
            )


def build_release(out_dir: Path) -> tuple[dict, list[str]]:
    tool = load_tool()
    infos, errors = tool.validate_all()
    if errors:
        return {}, [f"canonical validation failed: {e}" for e in errors]
    if tool.overlaps_skills_root(out_dir):
        return {}, [f"output directory overlaps canonical skills root: {out_dir}"]
    if tool.has_link_ancestor(out_dir):
        return {}, [f"output directory is or is under a symbolic link or junction: {out_dir}"]
    # A file anywhere in the parent chain (e.g. --output <file>/release)
    # is a clean error, not a traceback from mkdir.
    ancestor = out_dir.parent
    while not ancestor.exists() and ancestor != ancestor.parent:
        ancestor = ancestor.parent
    if not ancestor.is_dir():
        return {}, [f"output parent is not a directory: {ancestor}"]
    problem = _replaceable_problem(out_dir)
    if problem:
        return {}, [problem]
    version = tool.VERSION
    _clean_stale_staging(out_dir.parent)
    try:
        out_dir.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {}, [f"cannot create output parent directory '{out_dir.parent}': {exc}"]
    # Build in a fresh staging directory and swap it into place only on
    # success, so stale artifacts never survive and a failed build never
    # leaves a manifest/checksums describing bad or partial artifacts.
    try:
        staging = Path(tempfile.mkdtemp(prefix=".naab-release-", dir=out_dir.parent))
        (staging / STAGING_MARKER).write_text(
            "naab-skills release staging directory; safe to delete.\n",
            encoding="utf-8",
        )
    except OSError as exc:
        return {}, [f"cannot create staging directory in '{out_dir.parent}': {exc}"]
    try:
        manifest, problems = _build_into(tool, infos, version, staging)
        if problems:
            return {}, problems
        # Re-check right before the swap: the destination may have been
        # created or filled while the build was running.
        problem = _replaceable_problem(out_dir)
        if problem:
            return {}, [problem]
        # The staging marker must not ship in the release output. A crash
        # after this point still leaves a manifest.json marker behind.
        (staging / STAGING_MARKER).unlink(missing_ok=True)
        if out_dir.exists():
            backup = Path(tempfile.mkdtemp(prefix=".naab-release-old-", dir=out_dir.parent))
            backup.rmdir()
            os.replace(out_dir, backup)
            try:
                os.replace(staging, out_dir)
            except OSError:
                os.replace(backup, out_dir)
                raise
            try:
                shutil.rmtree(backup)
            except OSError as exc:
                print(
                    f"warning: could not remove previous release backup "
                    f"'{backup}': {exc}",
                    file=sys.stderr,
                )
        else:
            os.replace(staging, out_dir)
        return manifest, []
    except OSError as exc:
        return {}, [f"release build failed: {exc}"]
    finally:
        if staging.exists():
            try:
                shutil.rmtree(staging)
            except OSError as exc:
                print(
                    f"warning: could not remove staging directory '{staging}': {exc}",
                    file=sys.stderr,
                )

def _build_into(tool, infos, version, out_dir: Path) -> tuple[dict, list[str]]:
    artifacts: list[dict] = []
    problems: list[str] = []

    # 1. Per-skill ZIP packages (for manual upload platforms such as Claude.ai / ChatGPT).
    skills_dir = out_dir / "skills"
    for info in infos:
        src_dir: Path = info["dir"]
        zp = tool.build_zip(src_dir, skills_dir, force=True)
        expected = {
            f"{info['name']}/{p.relative_to(src_dir).as_posix()}": p
            for p in tool.iter_skill_files(src_dir)
        }
        problems.extend(_verify_zip(zp, expected))
        rel = zp.relative_to(out_dir).as_posix()
        artifacts.append({"path": rel, "kind": "skill-zip", "bytes": zp.stat().st_size, "sha256": sha256_file(zp)})

    # 2. Canonical bundle (.agents/skills/...).
    canon_zip = out_dir / f"naab-skills-canonical-{version}.zip"
    canon_entries: list[tuple[str, Path]] = []
    canon_map: dict[str, Path] = {}
    for info in infos:
        src_dir = info["dir"]
        for p in tool.iter_skill_files(src_dir):
            arc = f".agents/skills/{info['name']}/{p.relative_to(src_dir).as_posix()}"
            canon_entries.append((arc, p))
            canon_map[arc] = p
    _write_deterministic_zip(canon_zip, canon_entries)
    problems.extend(_verify_zip(canon_zip, canon_map))
    artifacts.append({
        "path": canon_zip.name,
        "kind": "canonical-bundle",
        "bytes": canon_zip.stat().st_size,
        "sha256": sha256_file(canon_zip),
    })

    # 3. Adapter platform bundles for copy-mode platforms requiring non-canonical paths.
    for platform, spec in tool.PLATFORMS.items():
        if spec["mode"] != "copy" or spec["status"] != "Adapter Required":
            continue
        pzip = out_dir / f"naab-skills-{platform}-{version}.zip"
        prefix = spec["target"].rstrip("/")
        p_entries: list[tuple[str, Path]] = []
        p_map: dict[str, Path] = {}
        for info in infos:
            src_dir = info["dir"]
            for p in tool.iter_skill_files(src_dir):
                arc = f"{prefix}/{info['name']}/{p.relative_to(src_dir).as_posix()}"
                p_entries.append((arc, p))
                p_map[arc] = p
        _write_deterministic_zip(pzip, p_entries)
        problems.extend(_verify_zip(pzip, p_map))
        artifacts.append({
            "path": pzip.name,
            "kind": f"adapter-bundle:{platform}",
            "bytes": pzip.stat().st_size,
            "sha256": sha256_file(pzip),
        })

    if problems:
        return {}, problems
    # 4. Write manifest.json and SHA256SUMS.txt atomically via temp file + os.replace.
    manifest = {
        "name": "naab-skills",
        "version": version,
        "git_commit": current_commit(),
        "artifact_count": len(artifacts),
        "artifacts": sorted(artifacts, key=lambda a: a["path"]),
    }
    manifest_path = out_dir / "manifest.json"
    _write_text_atomic(manifest_path, json.dumps(manifest, indent=2) + "\n")

    checksum_lines = [f"{a['sha256']}  {a['path']}" for a in manifest["artifacts"]]
    checksum_lines.append(f"{sha256_file(manifest_path)}  manifest.json")
    sums_path = out_dir / "SHA256SUMS.txt"
    _write_text_atomic(sums_path, "\n".join(checksum_lines) + "\n")
    return manifest, problems


def _write_text_atomic(dest: Path, text: str) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".rel-", suffix=".tmp", dir=dest.parent)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        tmp_path.write_bytes(text.encode("utf-8"))  # LF on every platform
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, dest)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Build and verify NaaB Skills release packages and checksums.")
    parser.add_argument("--output", help="output directory (default: dist/release)")
    parser.add_argument("--check-only", action="store_true", help="build in a temp directory, verify, and clean up")
    args = parser.parse_args(argv)
    if args.check_only and args.output is not None:
        print("error: --output cannot be combined with --check-only (the output is ignored in check mode)", file=sys.stderr)
        return 2

    try:
        if args.check_only:
            with tempfile.TemporaryDirectory(prefix="naab-release-check-") as tmp:
                manifest, problems = build_release(Path(tmp))
        else:
            if args.output is not None:
                if not args.output.strip():
                    print("error: --output must not be empty", file=sys.stderr)
                    return 2
                output = Path(args.output).expanduser()
                if not output.is_absolute():
                    # Absolute without resolving symlinks: build_release
                    # refuses symlinked ancestors, and resolving first
                    # would silently write through one.
                    output = Path.cwd() / output
            else:
                output = REPO_ROOT / "dist" / "release"
            manifest, problems = build_release(output)
    except OSError as exc:
        print(f"FAIL: release build failed: {exc}")
        return 1

    if problems:
        print(f"FAIL: {len(problems)} release packaging problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(
        f"PASS: built and verified {manifest['artifact_count']} release artifacts "
        f"for v{manifest['version']} (commit {manifest['git_commit']}) with SHA256SUMS.txt."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
