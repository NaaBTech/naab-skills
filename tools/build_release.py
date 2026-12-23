#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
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
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"
ZIP_FIXED_DATE = (2026, 1, 1, 0, 0, 0)


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_commit() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def _write_deterministic_zip(zip_path: Path, entries: list[tuple[str, Path]]) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".rel-", suffix=".zip.tmp", dir=zip_path.parent)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for arc, src_path in sorted(entries, key=lambda x: x[0]):
                zi = zipfile.ZipInfo(arc, date_time=ZIP_FIXED_DATE)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, src_path.read_bytes())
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
    return problems


def build_release(out_dir: Path) -> tuple[dict, list[str]]:
    tool = load_tool()
    infos, errors = tool.validate_all()
    if errors:
        return {}, [f"canonical validation failed: {e}" for e in errors]
    if tool.overlaps_skills_root(out_dir):
        return {}, [f"output directory overlaps canonical skills root: {out_dir}"]

    version = tool.VERSION
    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts: list[dict] = []
    problems: list[str] = []

    # 1. Per-skill ZIP packages (for manual upload platforms such as Claude.ai / ChatGPT).
    skills_dir = out_dir / "skills"
    for info in infos:
        src_dir: Path = info["dir"]
        zp = tool.build_zip(src_dir, skills_dir)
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
        tmp_path.write_text(text, encoding="utf-8")
        os.replace(tmp_path, dest)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and verify NaaB Skills release packages and checksums.")
    parser.add_argument("--output", default=str(REPO_ROOT / "dist" / "release"))
    parser.add_argument("--check-only", action="store_true", help="build in a temp directory, verify, and clean up")
    args = parser.parse_args(argv)

    if args.check_only:
        with tempfile.TemporaryDirectory(prefix="naab-release-check-") as tmp:
            manifest, problems = build_release(Path(tmp))
    else:
        manifest, problems = build_release(Path(args.output).resolve())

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
