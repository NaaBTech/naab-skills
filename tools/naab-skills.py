#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""NaaB Skills local utility.

Single canonical source: .agents/skills/<skill-name>/SKILL.md (+ references/).

Commands:
  list                         List canonical skills with basic statistics.
  validate                     Validate every canonical skill.
  export --platform <name>     Copy canonical skills to a platform directory,
                               or build ZIP packages for claude-ai.
  package --skill <name>       Build a ZIP package for one skill.

Uses only the Python standard library. Works on Windows, Linux and macOS.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
DIST_DIR = REPO_ROOT / "dist"
VERSION_FILE = REPO_ROOT / "VERSION"


def read_version(version_file: Path = VERSION_FILE) -> str:
    """Read the authoritative repository version from root `VERSION`."""
    if not version_file.is_file():
        raise ValidationError(f"missing authoritative VERSION file: {version_file}")
    ver = version_file.read_text(encoding="utf-8").strip()
    if not re.match(r"^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$", ver):
        raise ValidationError(f"invalid version string in {version_file}: {ver!r}")
    return ver


VERSION = read_version()

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")
LINK_RE = re.compile(r"\]\(([^)]+)\)")
REF_PATH_RE = re.compile(r"(?<![\w/.-])references/[A-Za-z0-9._-]+\.md")
EXTERNAL_URL_RE = re.compile(r"(?:https?|ftp|file)://", re.IGNORECASE)
ZIP_FIXED_DATE = (2026, 1, 1, 0, 0, 0)

MAX_NAME_LEN = 64
MAX_DESC_LEN = 1024
MAX_BODY_BYTES = 24000  # Antigravity preload body limit
MAX_BODY_LINES = 500    # Agent Skills recommendation
ALLOWED_FRONTMATTER = ("name", "description")
FORBIDDEN_DESC_CHARS = ("<", ">")

REQUIRED_SECTIONS = (
    "Purpose",
    "When to Use",
    "Scope",
    "Core Principles",
    "Workflow",
    "Decision Making",
    "Best Practices",
    "Security and Safety",
    "Verification",
    "Expected Deliverables",
    "References",
)

# Platform registry. mode:
#   native   -> platform already reads .agents/skills; export is a no-op.
#   copy     -> platform needs a copy in its own directory.
#   package  -> platform needs one ZIP per skill.
PLATFORMS = {
    "claude-code": {
        "mode": "copy",
        "target": ".claude/skills",
        "status": "Adapter Required",
    },
    "claude-ai": {
        "mode": "package",
        "target": "dist/claude-ai",
        "status": "Importable",
    },
    "codex": {
        "mode": "native",
        "target": ".agents/skills",
        "status": "Native",
    },
    "antigravity": {
        "mode": "native",
        "target": ".agents/skills",
        "status": "Native",
    },
    "gemini-cli": {
        "mode": "copy",
        "target": ".gemini/skills",
        "status": "Native",
    },
    "copilot": {
        "mode": "copy",
        "target": ".github/skills",
        "status": "Native",
    },
    "cursor": {
        "mode": "copy",
        "target": ".cursor/skills",
        "status": "Native",
    },
    "windsurf": {
        "mode": "copy",
        "target": ".devin/skills",
        "status": "Native",
    },
    "opencode": {
        "mode": "copy",
        "target": ".opencode/skills",
        "status": "Native",
    },
    "cline": {
        "mode": "copy",
        "target": ".cline/skills",
        "status": "Adapter Required",
    },
    "roo": {
        "mode": "copy",
        "target": ".roo/skills",
        "status": "Native",
    },
    "continue": {
        "mode": "copy",
        "target": ".continue/skills",
        "status": "Adapter Required",
    },
    "freebuff": {
        "mode": "native",
        "target": ".agents/skills",
        "status": "Native",
    },
}


class ValidationError(Exception):
    pass


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_link_or_junction(path: Path) -> bool:
    """Return True if path is a symbolic link or (on Windows Python 3.12+) an NTFS junction."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def has_exact_case_path(base: Path, rel_posix: str) -> bool:
    """Verify every path segment under base matches filesystem case exactly.

    Prevents links that pass on case-insensitive filesystems (Windows/macOS)
    from breaking on Linux.
    """
    current = base.resolve()
    parts = [p for p in rel_posix.split("/") if p and p != "."]
    for part in parts:
        if part == "..":
            current = current.parent
            continue
        try:
            entries = {entry.name for entry in current.iterdir()}
        except OSError:
            return False
        if part not in entries:
            return False
        current = current / part
    return current.is_file()


def overlaps_skills_root(target: Path, skills_root: Path = SKILLS_ROOT) -> bool:
    """Return True if target equals, contains, or is inside the canonical skills root."""
    target_resolved = target.resolve()
    skills_resolved = skills_root.resolve()
    return target_resolved.is_relative_to(skills_resolved) or skills_resolved.is_relative_to(
        target_resolved
    )


def unescape_yaml_quoted(raw: str) -> str:
    """Unescape basic single- or double-quoted YAML scalar values."""
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        inner = raw[1:-1]
        return re.sub(
            r'\\([\\"\'nt])',
            lambda m: {"\\": "\\", '"': '"', "'": "'", "n": "\n", "t": "\t"}[m.group(1)],
            inner,
        )
    return raw


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse the restricted YAML frontmatter used by canonical skills.

    Supports `key: value` and folded/literal block scalars (`>`, `>-`, `|`, `|-`).
    Rejects nested mappings and lists because canonical frontmatter must stay
    limited to `name` and `description`.
    """
    if not text.startswith("---"):
        raise ValidationError("file must start with YAML frontmatter ('---')")
    lines = text.splitlines()
    if lines[0].strip() != "---":
        raise ValidationError("first line must be '---'")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration as exc:
        raise ValidationError("frontmatter closing '---' not found") from exc

    data: dict[str, str] = {}
    i = 1
    while i < end:
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0] in (" ", "\t"):
            raise ValidationError(f"unexpected indentation at frontmatter line {i + 1}")
        if ":" not in raw:
            raise ValidationError(f"invalid frontmatter line {i + 1}: missing ':'")
        key, _, value = raw.partition(":")
        key = key.strip()
        value = value.strip()
        if not key:
            raise ValidationError(f"empty key at frontmatter line {i + 1}")
        if key in data:
            raise ValidationError(f"duplicate frontmatter key: {key}")
        if value in (">", ">-", "|", "|-"):
            block: list[str] = []
            i += 1
            while i < end and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            if value.startswith(">"):
                data[key] = " ".join(part for part in block if part).strip()
            else:
                data[key] = "\n".join(block).strip()
            continue
        if value == "" or value.startswith(("[", "{", "&", "*", "!")):
            raise ValidationError(
                f"unsupported YAML value for '{key}': canonical frontmatter must be a plain string or block scalar"
            )
        value = unescape_yaml_quoted(value)
        data[key] = value
        i += 1

    body = "\n".join(lines[end + 1 :])
    return data, body


def skill_dirs(root: Path = SKILLS_ROOT) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(
        p
        for p in root.iterdir()
        if p.is_dir() and not p.name.startswith(".") and not is_link_or_junction(p)
    )


def parse_skill(skill_dir: Path) -> dict:
    """Validate one skill directory. Returns info dict with errors and warnings."""
    errors: list[str] = []
    warnings: list[str] = []
    info: dict = {
        "dir": skill_dir,
        "name": skill_dir.name,
        "errors": errors,
        "warnings": warnings,
        "references": [],
    }
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file() or is_link_or_junction(skill_md):
        errors.append("missing SKILL.md (or SKILL.md is a symbolic link)")
        return info
    if is_link_or_junction(skill_dir):
        errors.append("skill directory must not be a symbolic link or junction")
    if not NAME_RE.match(skill_dir.name) or len(skill_dir.name) > MAX_NAME_LEN:
        errors.append(f"directory name '{skill_dir.name}' is not valid kebab-case (max {MAX_NAME_LEN})")
    if not skill_dir.name.startswith("naab-"):
        errors.append("skill directory name must start with 'naab-'")

    # Canonical layout: only SKILL.md and direct references/*.md files.
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        rel_posix = rel.as_posix()
        if is_link_or_junction(path):
            errors.append(f"symbolic links are not allowed in canonical skills: {rel_posix}")
            continue
        if path.is_dir():
            if rel_posix != "references":
                errors.append(f"unexpected directory in canonical skill layout: {rel_posix}")
            continue
        if rel_posix == "SKILL.md":
            continue
        # Nested SKILL.md files would create unintended discoverable skills.
        if path.name == "SKILL.md":
            errors.append(f"unexpected nested SKILL.md: {rel_posix}")
            continue
        if len(rel.parts) == 2 and rel.parts[0] == "references" and path.suffix.lower() == ".md":
            if not REF_NAME_RE.match(path.name):
                errors.append(f"reference name must be lowercase kebab-case with .md: {rel_posix}")
            continue
        errors.append(
            "unexpected file in canonical skill layout (only SKILL.md and references/*.md allowed): "
            + rel_posix
        )
    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        errors.append("SKILL.md is not valid UTF-8")
        return info

    try:
        meta, body = parse_frontmatter(text)
    except ValidationError as exc:
        errors.append(str(exc))
        return info

    info["meta"] = meta
    info["body"] = body
    info["body_bytes"] = len(body.encode("utf-8"))
    info["body_lines"] = len(body.splitlines())

    extra = [k for k in meta if k not in ALLOWED_FRONTMATTER]
    if extra:
        errors.append(
            "canonical frontmatter may only contain 'name' and 'description'; found: "
            + ", ".join(sorted(extra))
        )
    for key in ALLOWED_FRONTMATTER:
        if key not in meta or not meta[key].strip():
            errors.append(f"missing required frontmatter field: {key}")

    name = meta.get("name", "")
    if name:
        if len(name) > MAX_NAME_LEN:
            errors.append(f"name exceeds {MAX_NAME_LEN} characters")
        if not NAME_RE.match(name):
            errors.append("name must be lowercase kebab-case (a-z, 0-9, single hyphens)")
        if not name.startswith("naab-"):
            errors.append("name must start with 'naab-'")
        if name != skill_dir.name:
            errors.append(f"name '{name}' does not match directory name '{skill_dir.name}'")

    desc = meta.get("description", "")
    if desc:
        if len(desc) > MAX_DESC_LEN:
            errors.append(f"description exceeds {MAX_DESC_LEN} characters ({len(desc)})")
        if len(desc) < 30:
            errors.append("description is too short to describe capability and activation")
        if any(ch in desc for ch in FORBIDDEN_DESC_CHARS):
            errors.append("description must not contain '<' or '>' characters")
        if "use when" not in desc.lower():
            errors.append("description must state activation conditions with 'Use when'")

    # Required section headings, in the standard order and without duplicates.
    heading_list = re.findall(r"^## +(.+?)\s*$", body, flags=re.MULTILINE)
    headings = set(heading_list)
    for section in REQUIRED_SECTIONS:
        if section not in headings:
            errors.append(f"missing required section: '## {section}'")
    found_required = [h for h in heading_list if h in REQUIRED_SECTIONS]
    duplicates = sorted({h for h in found_required if found_required.count(h) > 1})
    if duplicates:
        errors.append("duplicate required section(s): " + ", ".join(duplicates))
    elif all(section in headings for section in REQUIRED_SECTIONS) and found_required != list(REQUIRED_SECTIONS):
        errors.append(
            "required sections must each appear once, in the standard order: "
            + ", ".join(REQUIRED_SECTIONS)
        )

    if info["body_bytes"] > MAX_BODY_BYTES:
        errors.append(
            f"SKILL.md body is {info['body_bytes']} bytes; limit is {MAX_BODY_BYTES} (move detail to references/)"
        )
    if info["body_lines"] > MAX_BODY_LINES:
        errors.append(
            f"SKILL.md body has {info['body_lines']} lines; limit is {MAX_BODY_LINES}"
        )

    # Canonical Skills must not contain external URLs.
    if EXTERNAL_URL_RE.search(body):
        errors.append("external URL is not allowed in canonical SKILL.md content")

    # Relative links and reference paths must exist, match case, and stay inside the skill.
    referenced: set[str] = set()
    candidates = set(LINK_RE.findall(body)) | set(REF_PATH_RE.findall(body))
    remote_schemes = ("http:", "https:", "mailto:", "ftp:", "file:")
    for raw_target in sorted(candidates):
        target = raw_target.strip()
        if target.startswith("<") and ">" in target:
            target = target[1 : target.index(">")].strip()
        else:
            target = re.split(r'\s+["\']', target, maxsplit=1)[0].strip()
        target = target.split("#", 1)[0].strip()
        if not target:
            continue
        if target.startswith("//") or target.lower().startswith(remote_schemes):
            errors.append(f"external or non-portable link target is not allowed: {raw_target}")
            continue
        if "\\" in target:
            errors.append(f"link must use forward slashes ('/'), not backslashes: {target}")
            continue
        resolved = (skill_dir / target).resolve()
        try:
            resolved.relative_to(skill_dir.resolve())
        except ValueError:
            errors.append(f"link escapes skill directory: {target}")
            continue
        if not resolved.is_file():
            errors.append(f"linked file does not exist: {target}")
        elif not has_exact_case_path(skill_dir, target):
            errors.append(f"link path case does not match filesystem: {target}")
        else:
            referenced.add(resolved.relative_to(skill_dir.resolve()).as_posix())

    ref_dir = skill_dir / "references"
    if ref_dir.is_dir() and not is_link_or_junction(ref_dir):
        for path in sorted(ref_dir.glob("*.md")):
            if is_link_or_junction(path):
                continue
            rel = path.relative_to(skill_dir).as_posix()
            info["references"].append(rel)
            if rel not in referenced:
                errors.append(f"reference is not linked from SKILL.md: {rel}")
    return info


def validate_all(root: Path = SKILLS_ROOT) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    if is_link_or_junction(root):
        errors.append(f"skills root must not be a symbolic link or junction: {root}")
    if root.is_dir():
        for entry in sorted(root.iterdir()):
            if is_link_or_junction(entry):
                errors.append(f"{entry.name}: symbolic links are not allowed in the skills root")
            elif entry.is_dir():
                if entry.name.startswith("."):
                    errors.append(f"{entry.name}: unexpected hidden directory in the skills root")
            else:
                errors.append(f"{entry.name}: unexpected file in the skills root (expected skill directories only)")
    dirs = skill_dirs(root)
    if not dirs:
        errors.append(f"no skills found under {root}")
    infos: list[dict] = []
    seen_names: dict[str, str] = {}
    for d in dirs:
        info = parse_skill(d)
        infos.append(info)
        for err in info["errors"]:
            errors.append(f"{d.name}: {err}")
        for warn in info["warnings"]:
            errors.append(f"{d.name}: warning: {warn}")
        meta = info.get("meta", {})
        n = meta.get("name", "")
        if n:
            if n in seen_names:
                errors.append(f"{d.name}: duplicate skill name '{n}' (also in {seen_names[n]})")
            seen_names[n] = d.name
    return infos, errors


def iter_skill_files(skill_dir: Path) -> list[Path]:
    return sorted(
        p for p in skill_dir.rglob("*")
        if p.is_file() and not is_link_or_junction(p) and "__pycache__" not in p.parts
    )


def _skill_tree_snapshot(root: Path) -> tuple[list[str], list[str], bool]:
    """Return (files, dirs, has_link) relative POSIX paths inside root."""
    files: list[str] = []
    dirs: list[str] = []
    has_link = False
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if is_link_or_junction(path):
            has_link = True
        elif path.is_dir():
            dirs.append(rel)
        elif path.is_file():
            files.append(rel)
    return files, dirs, has_link


def _trees_identical(src: Path, dest: Path) -> bool:
    """Return True if src and dest contain the exact same dirs, files, hashes, and no links."""
    if not dest.is_dir() or is_link_or_junction(dest):
        return False
    src_files, src_dirs, src_has_link = _skill_tree_snapshot(src)
    dst_files, dst_dirs, dst_has_link = _skill_tree_snapshot(dest)
    return (
        not src_has_link
        and not dst_has_link
        and src_files == dst_files
        and src_dirs == dst_dirs
        and all(sha256_file(src / rel) == sha256_file(dest / rel) for rel in src_files)
    )


def _nearest_existing_parent(path: Path) -> Path:
    cur = path
    while not cur.exists() and cur != cur.parent:
        cur = cur.parent
    return cur


def _preflight_export(
    infos: list[dict],
    target_root: Path,
    force: bool,
    skills_root: Path,
) -> tuple[list[dict], list[str], list[str]]:
    """Validate the complete export plan before modifying any destination.

    Returns (to_export, unchanged_names, errors).
    """
    errors: list[str] = []
    to_export: list[dict] = []
    unchanged: list[str] = []

    if is_link_or_junction(target_root):
        errors.append(f"target directory is a symbolic link or junction, refusing to export: {target_root}")
        return to_export, unchanged, errors
    if overlaps_skills_root(target_root, skills_root):
        errors.append(
            f"target directory '{target_root}' overlaps the canonical skills root "
            f"'{skills_root}'; refusing to write into canonical source."
        )
        return to_export, unchanged, errors
    if target_root.exists() and not target_root.is_dir():
        errors.append(f"target exists and is not a directory: {target_root}")
        return to_export, unchanged, errors

    probe = _nearest_existing_parent(target_root)
    if not probe.is_dir() or not os.access(probe, os.W_OK):
        errors.append(f"target parent directory is not writable: {probe}")
        return to_export, unchanged, errors

    for info in infos:
        src: Path = info["dir"]
        if is_link_or_junction(src) or not src.is_dir():
            errors.append(f"source skill directory is missing or unsafe: {src}")
            continue
        dest = target_root / src.name
        if is_link_or_junction(dest):
            errors.append(f"destination is a symbolic link or junction, refusing to overwrite: {dest}")
            continue
        if dest.exists():
            if dest.is_dir() and _trees_identical(src, dest):
                unchanged.append(src.name)
                continue
            if not force:
                errors.append(
                    f"{dest} already exists and differs from the canonical skill. "
                    "Use --force to overwrite."
                )
                continue
        to_export.append(info)
    return to_export, unchanged, errors


def _remove_path(path: Path) -> None:
    if is_link_or_junction(path):
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def export_copy(
    infos: list[dict],
    target_root: Path,
    force: bool,
    skills_root: Path = SKILLS_ROOT,
) -> int:
    """Export canonical skills using full preflight, staging, verification, and rollback.

    Multi-directory replacement cannot be single-syscall atomic across filesystems
    and operating systems. Existing destinations are preserved until every staged
    skill is copied and hash-verified; if any swap fails, previously swapped
    destinations are rolled back before returning an error.
    """
    to_export, unchanged, errors = _preflight_export(infos, target_root, force, skills_root)
    if errors:
        for err in errors:
            print(f"error: {err}")
        return 1

    for name in unchanged:
        print(f"unchanged  {name} -> {target_root / name}")
    if not to_export:
        return 0

    created_root = not target_root.exists()
    try:
        target_root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"error: cannot create target directory '{target_root}': {exc}")
        return 1

    try:
        staging_root = Path(tempfile.mkdtemp(prefix=".naab-stage-", dir=target_root))
    except OSError as exc:
        print(f"error: cannot create staging directory in '{target_root}': {exc}")
        if created_root:
            try:
                if not any(target_root.iterdir()):
                    target_root.rmdir()
            except OSError:
                pass
        return 1
    staged_dir = staging_root / "staged"
    backup_dir = staging_root / "backup"
    staged_dir.mkdir()
    backup_dir.mkdir()

    swapped: list[tuple[Path, Path | None]] = []
    rollback_failed = False
    try:
        # Phase 1: Stage and byte-verify every skill before touching any destination.
        staged_pairs: list[tuple[dict, Path, Path]] = []
        for info in to_export:
            src: Path = info["dir"]
            dest = target_root / src.name
            if dest.parent != target_root:
                raise OSError(f"unsafe destination path escapes target root: {dest}")
            stage = staged_dir / src.name
            stage.mkdir(parents=True, exist_ok=True)
            for src_file in iter_skill_files(src):
                rel = src_file.relative_to(src)
                out = stage / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, out)
            if not _trees_identical(src, stage):
                raise OSError(f"staged copy verification failed for '{src.name}'")
            staged_pairs.append((info, stage, dest))

        # Phase 2: Swap destinations, keeping backups for rollback until all succeed.
        for _info, stage, dest in staged_pairs:
            backup_path: Path | None = None
            if dest.exists() or is_link_or_junction(dest):
                backup_path = backup_dir / dest.name
                os.replace(dest, backup_path)
            try:
                os.replace(stage, dest)
                swapped.append((dest, backup_path))
            except OSError:
                if backup_path is not None and backup_path.exists() and not dest.exists():
                    try:
                        os.replace(backup_path, dest)
                    except OSError:
                        rollback_failed = True
                        print(f"error: failed to restore backup '{backup_path}' -> '{dest}'")
                raise

        for info, _, dest in staged_pairs:
            print(f"exported   {info['name']} -> {dest}")
        return 0
    except OSError as exc:
        # Roll back every swap that completed in this batch.
        for dest, backup_path in reversed(swapped):
            try:
                _remove_path(dest)
                if backup_path is not None and backup_path.exists():
                    os.replace(backup_path, dest)
            except OSError as rb_exc:
                rollback_failed = True
                print(f"error: rollback incomplete for '{dest}' (backup at '{backup_path}'): {rb_exc}")
        if rollback_failed:
            print(f"error: export failed and rollback was incomplete; backups preserved in '{backup_dir}': {exc}")
        else:
            print(f"error: export failed and was rolled back: {exc}")
        return 1
    finally:
        if not rollback_failed:
            with contextlib.suppress(OSError):
                shutil.rmtree(staging_root)
        if created_root and target_root.is_dir():
            with contextlib.suppress(OSError):
                if not any(target_root.iterdir()):
                    target_root.rmdir()


def build_zip(skill_dir: Path, out_dir: Path, skills_root: Path = SKILLS_ROOT) -> Path:
    if is_link_or_junction(out_dir):
        raise ValidationError(f"output directory is a symbolic link or junction: {out_dir}")
    if overlaps_skills_root(out_dir, skills_root):
        raise ValidationError(
            f"output directory '{out_dir}' overlaps the canonical skills root '{skills_root}'"
        )
    if out_dir.exists() and not out_dir.is_dir():
        raise ValidationError(f"output path exists and is not a directory: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{skill_dir.name}-{VERSION}.zip"
    if is_link_or_junction(zip_path):
        raise ValidationError(f"refusing to overwrite symbolic link ZIP path: {zip_path}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{skill_dir.name}-", suffix=".zip.tmp", dir=out_dir)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in iter_skill_files(skill_dir):
                arc = f"{skill_dir.name}/{path.relative_to(skill_dir).as_posix()}"
                zi = zipfile.ZipInfo(arc, date_time=ZIP_FIXED_DATE)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, path.read_bytes())
        os.replace(tmp_path, zip_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    return zip_path


def cmd_list(_: argparse.Namespace) -> int:
    infos, errors = validate_all()
    if not infos:
        print("No skills found.")
        return 1
    print(f"NaaB Skills v{VERSION} - {len(infos)} canonical skills in .agents/skills/")
    print(f"{'NAME':<32} {'LINES':>5} {'BYTES':>6} {'REFS':>4}")
    for info in infos:
        print(
            f"{info['name']:<32} {info.get('body_lines', 0):>5} "
            f"{info.get('body_bytes', 0):>6} {len(info['references']):>4}"
        )
    if errors:
        print(
            f"warning: {len(errors)} validation problem(s) found; run 'validate' for details.",
            file=sys.stderr,
        )
        return 1
    return 0


def cmd_validate(_: argparse.Namespace) -> int:
    infos, errors = validate_all()
    if errors:
        print(f"Validation FAILED with {len(errors)} problem(s):")
        for err in errors:
            print(f"  - {err}")
        return 1
    refs = sum(len(i["references"]) for i in infos)
    print(f"Validation passed: {len(infos)} skills, {refs} references, 0 problems.")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    platform = args.platform
    if platform not in PLATFORMS:
        print(f"error: unknown platform '{platform}'. Known platforms: {', '.join(PLATFORMS)}")
        return 2
    infos, errors = validate_all()
    if errors:
        print("error: canonical skills failed validation; fix problems before exporting.")
        for err in errors:
            print(f"  - {err}")
        return 1

    spec = PLATFORMS[platform]
    if spec["mode"] == "native":
        print(
            f"Platform '{platform}' reads .agents/skills/ directly ({spec['target']}); "
            "no export is required. The canonical skills are already usable."
        )
        return 0

    target = Path(args.target) if args.target else REPO_ROOT / spec["target"]
    if not target.is_absolute():
        target = (Path.cwd() / target).resolve()

    if spec["mode"] == "package":
        try:
            for info in infos:
                zip_path = build_zip(info["dir"], target)
                print(f"packaged   {info['name']} -> {zip_path}")
        except ValidationError as exc:
            print(f"error: {exc}")
            return 1
        return 0
    return export_copy(infos, target, args.force)


def cmd_package(args: argparse.Namespace) -> int:
    infos, errors = validate_all()
    if errors:
        print("error: canonical skills failed validation; fix problems before packaging.")
        for err in errors:
            print(f"  - {err}")
        return 1
    by_name = {i["name"]: i for i in infos}
    if args.skill not in by_name:
        print(f"error: unknown skill '{args.skill}'. Known skills: {', '.join(sorted(by_name))}")
        return 2
    out_dir = Path(args.output) if args.output else DIST_DIR
    if not out_dir.is_absolute():
        out_dir = (Path.cwd() / out_dir).resolve()
    try:
        zip_path = build_zip(by_name[args.skill]["dir"], out_dir)
    except ValidationError as exc:
        print(f"error: {exc}")
        return 1
    print(f"packaged   {args.skill} -> {zip_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="naab-skills",
        description="List, validate, export and package NaaB Skills from the canonical .agents/skills/ source.",
    )
    parser.add_argument("--version", action="version", version=f"NaaB Skills {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list canonical skills").set_defaults(func=cmd_list)
    sub.add_parser("validate", help="validate all canonical skills").set_defaults(func=cmd_validate)

    p_export = sub.add_parser("export", help="export canonical skills for a platform")
    p_export.add_argument("--platform", required=True, help=f"one of: {', '.join(PLATFORMS)}")
    p_export.add_argument("--target", help="override the destination directory")
    p_export.add_argument("--force", action="store_true", help="overwrite existing differing files")
    p_export.set_defaults(func=cmd_export)

    p_pkg = sub.add_parser("package", help="build a ZIP package for one skill")
    p_pkg.add_argument("--skill", required=True, help="skill directory name, e.g. naab-security")
    p_pkg.add_argument("--output", help="output directory (default: dist/)")
    p_pkg.set_defaults(func=cmd_package)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
