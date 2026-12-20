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
import hashlib
import re
import shutil
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
DIST_DIR = REPO_ROOT / "dist"
VERSION = "0.1.0"

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")
LINK_RE = re.compile(r"\]\(([^)]+)\)")
REF_PATH_RE = re.compile(r"(?<![\w/.-])references/[A-Za-z0-9._-]+\.md")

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
    "antigravity": {
        "mode": "native",
        "target": ".agents/skills",
        "status": "Native",
    },
    "codex": {
        "mode": "native",
        "target": ".agents/skills",
        "status": "Native",
    },
    "freebuff": {
        "mode": "native",
        "target": ".agents/skills",
        "status": "Native",
    },
    "opencode": {
        "mode": "copy",
        "target": ".opencode/skills",
        "status": "Native",
    },
    "cursor": {
        "mode": "copy",
        "target": ".cursor/skills",
        "status": "Native",
    },
    "claude-code": {
        "mode": "copy",
        "target": ".claude/skills",
        "status": "Adapter Required",
    },
    "copilot": {
        "mode": "copy",
        "target": ".github/skills",
        "status": "Native",
    },
    "gemini-cli": {
        "mode": "copy",
        "target": ".gemini/skills",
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
    "windsurf": {
        "mode": "copy",
        "target": ".devin/skills",
        "status": "Native",
    },
    "continue": {
        "mode": "copy",
        "target": ".continue/skills",
        "status": "Adapter Required",
    },
    "claude-ai": {
        "mode": "package",
        "target": "dist/claude-ai",
        "status": "Importable",
    },
}


class ValidationError(Exception):
    pass


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        data[key] = value
        i += 1

    body = "\n".join(lines[end + 1 :])
    return data, body


def skill_dirs(root: Path = SKILLS_ROOT) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))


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
    if not skill_md.is_file() or skill_md.is_symlink():
        errors.append("missing SKILL.md (or SKILL.md is a symbolic link)")
        return info
    if skill_dir.is_symlink():
        errors.append("skill directory must not be a symbolic link")
    if not NAME_RE.match(skill_dir.name) or len(skill_dir.name) > MAX_NAME_LEN:
        errors.append(f"directory name '{skill_dir.name}' is not valid kebab-case (max {MAX_NAME_LEN})")
    if not skill_dir.name.startswith("naab-"):
        errors.append("skill directory name must start with 'naab-'")

    # Canonical layout: only SKILL.md and direct references/*.md files.
    for path in skill_dir.rglob("*"):
        rel = path.relative_to(skill_dir)
        rel_posix = rel.as_posix()
        if path.is_symlink():
            errors.append(f"symbolic links are not allowed in canonical skills: {rel_posix}")
            continue
        if path.is_dir():
            if rel_posix != "references":
                errors.append(f"unexpected directory in canonical skill layout: {rel_posix}")
            continue
        if rel_posix == "SKILL.md":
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

    # Nested SKILL.md files would create unintended discoverable skills.
    for nested in skill_dir.rglob("SKILL.md"):
        if nested != skill_md:
            errors.append(f"unexpected nested SKILL.md: {nested.relative_to(skill_dir)}")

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
    if all(section in headings for section in REQUIRED_SECTIONS) and found_required != list(REQUIRED_SECTIONS):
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

    # Relative links and reference paths must exist and stay inside the skill.
    referenced: set[str] = set()
    candidates = set(LINK_RE.findall(body)) | set(REF_PATH_RE.findall(body))
    remote_schemes = ("http:", "https:", "mailto:")
    for target in sorted(candidates):
        target = target.strip().split("#", 1)[0]
        if not target or target.startswith(remote_schemes):
            continue
        resolved = (skill_dir / target).resolve()
        try:
            resolved.relative_to(skill_dir.resolve())
        except ValueError:
            errors.append(f"link escapes skill directory: {target}")
            continue
        if not resolved.is_file():
            errors.append(f"linked file does not exist: {target}")
        else:
            referenced.add(target.replace("\\", "/"))

    ref_dir = skill_dir / "references"
    if ref_dir.is_dir():
        for path in sorted(ref_dir.glob("*.md")):
            rel = path.relative_to(skill_dir).as_posix()
            info["references"].append(rel)
            if rel not in referenced:
                errors.append(f"reference is not linked from SKILL.md: {rel}")
    return info


def validate_all(root: Path = SKILLS_ROOT) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    if root.is_symlink():
        errors.append(f"skills root must not be a symbolic link: {root}")
    if root.is_dir():
        for entry in sorted(root.iterdir()):
            if entry.is_symlink():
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
        if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts
    )


def export_copy(infos: list[dict], target_root: Path, force: bool) -> int:
    exit_code = 0
    if target_root.exists() and not target_root.is_dir():
        print(f"error: target exists and is not a directory: {target_root}")
        return 1
    for info in infos:
        src: Path = info["dir"]
        dest = target_root / src.name
        if dest.is_symlink():
            print(f"error: destination is a symbolic link, refusing to overwrite: {dest}")
            exit_code = 1
            continue
        if dest.exists():
            if dest.is_dir():
                src_files = sorted(p.relative_to(src).as_posix() for p in iter_skill_files(src))
                dst_files = sorted(p.relative_to(dest).as_posix() for p in iter_skill_files(dest))
                identical = src_files == dst_files and all(
                    sha256_file(src / rel) == sha256_file(dest / rel) for rel in src_files
                )
                if identical:
                    print(f"unchanged  {src.name} -> {dest}")
                    continue
            if not force:
                print(
                    f"error: {dest} already exists and differs from the canonical skill. "
                    "Use --force to overwrite."
                )
                exit_code = 1
                continue
            if dest.is_dir():
                shutil.rmtree(dest)
            else:
                dest.unlink()
        dest.mkdir(parents=True, exist_ok=True)
        for src_file in iter_skill_files(src):
            rel = src_file.relative_to(src)
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, out)
        print(f"exported   {src.name} -> {dest}")
    return exit_code


def build_zip(skill_dir: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{skill_dir.name}-{VERSION}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in iter_skill_files(skill_dir):
            arc = f"{skill_dir.name}/{path.relative_to(skill_dir).as_posix()}"
            zf.write(path, arc)
    return zip_path


def cmd_list(_: argparse.Namespace) -> int:
    infos, _ = validate_all()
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
        print(f"error: unknown platform '{platform}'. Known platforms: {', '.join(sorted(PLATFORMS))}")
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
        for info in infos:
            zip_path = build_zip(info["dir"], target)
            print(f"packaged   {info['name']} -> {zip_path}")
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
    zip_path = build_zip(by_name[args.skill]["dir"], out_dir)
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
    p_export.add_argument("--platform", required=True, help=f"one of: {', '.join(sorted(PLATFORMS))}")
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
