#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Regression and safety tests for tools/naab-skills.py.

Uses temporary directories only; never modifies canonical Skills or repo files.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_valid_skill(root: Path, name: str = "naab-demo", extra_body: str = "") -> Path:
    tool = load_tool()
    skill_dir = root / name
    (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    ref_file = skill_dir / "references" / "guide.md"
    ref_file.write_text("# Demo Guide\n\nRead this when testing demo behavior.\n", encoding="utf-8")
    sections = []
    for sec in tool.REQUIRED_SECTIONS:
        if sec == "References":
            sections.append(
                "## References\n\n- [Demo guide](references/guide.md) — Read when testing.\n"
            )
        else:
            sections.append(f"## {sec}\n\nContent for {sec}.\n")
    body = "\n".join(sections) + extra_body
    content = (
        f"---\nname: {name}\ndescription: >-\n"
        "  Provides demo guidance for testing validation. Use when running tool tests.\n"
        f"---\n\n# Demo Skill\n\n{body}"
    )
    (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")
    return skill_dir


def main() -> int:
    tool = load_tool()
    failures: list[str] = []

    def check(label: str, cond: bool, detail: str = "") -> None:
        if not cond:
            failures.append(f"{label}: {detail}" if detail else label)

    # 1. YAML quoted string unescaping.
    fm_single, _ = tool.parse_frontmatter(
        "---\nname: naab-demo\ndescription: 'It''s great. Use when testing quotes.'\n---\n"
    )
    check("single-quoted YAML unescape", fm_single["description"] == "It's great. Use when testing quotes.")
    fm_double, _ = tool.parse_frontmatter(
        '---\nname: naab-demo\ndescription: "Say \\"hi\\". Use when testing quotes."\n---\n'
    )
    check("double-quoted YAML unescape", fm_double["description"] == 'Say "hi". Use when testing quotes.')

    with tempfile.TemporaryDirectory(prefix="naab-tool-test-") as tmp:
        tmp_path = Path(tmp)

        # 2. Baseline valid synthetic skill passes.
        good_root = tmp_path / "good"
        good_skill = write_valid_skill(good_root)
        infos, errs = tool.validate_all(good_root)
        check("valid synthetic skill passes", not errs and len(infos) == 1, str(errs))

        # 3. Duplicate required section caught even when another section is missing.
        dup_root = tmp_path / "dup"
        dup_skill = write_valid_skill(dup_root)
        dup_md = dup_skill / "SKILL.md"
        txt = dup_md.read_text(encoding="utf-8")
        txt = txt.replace("## Verification\n\nContent for Verification.\n", "## Purpose\n\nDup.\n")
        dup_md.write_text(txt, encoding="utf-8")
        _, errs = tool.validate_all(dup_root)
        check("duplicate required section caught", any("duplicate required section" in e for e in errs), str(errs))

        # 4. External URL (case-insensitive) caught by validator.
        url_root = tmp_path / "url"
        url_scheme = "HT" + "TPS"
        url_skill = write_valid_skill(url_root, extra_body=f"\nSee [x]({url_scheme}://example.invalid).\n")
        _, errs = tool.validate_all(url_root)
        check("uppercase external URL caught", any("external" in e.lower() for e in errs), str(errs))

        # 5. Backslash link caught by validator.
        bs_root = tmp_path / "bs"
        bs_skill = write_valid_skill(bs_root)
        bs_md = bs_skill / "SKILL.md"
        bs_md.write_text(bs_md.read_text(encoding="utf-8").replace("references/guide.md", r"references\guide.md"), encoding="utf-8")
        _, errs = tool.validate_all(bs_root)
        check("backslash link rejected", any("forward slashes" in e for e in errs), str(errs))

        # 6. Case mismatch in link target caught even on case-insensitive filesystems.
        case_root = tmp_path / "case"
        case_skill = write_valid_skill(case_root)
        case_md = case_skill / "SKILL.md"
        case_md.write_text(case_md.read_text(encoding="utf-8").replace("references/guide.md", "references/Guide.md"), encoding="utf-8")
        _, errs = tool.validate_all(case_root)
        check(
            "link case mismatch caught",
            any("case does not match" in e or "does not exist" in e for e in errs),
            str(errs),
        )

        # 7. Nested SKILL.md reported once with clear message.
        nest_root = tmp_path / "nest"
        nest_skill = write_valid_skill(nest_root)
        (nest_skill / "references" / "SKILL.md").write_text("# Nested\n", encoding="utf-8")
        _, errs = tool.validate_all(nest_root)
        nested_msgs = [e for e in errs if "nested SKILL.md" in e]
        dup_msgs = [e for e in errs if "unexpected file" in e and "SKILL.md" in e]
        check("nested SKILL.md reported cleanly once", len(nested_msgs) == 1 and not dup_msgs, str(errs))

        # 8. Export refuses to overlap canonical skills root.
        with contextlib.redirect_stdout(io.StringIO()):
            rc_overlap_same = tool.export_copy(infos, good_root, force=True, skills_root=good_root)
            rc_overlap_inside = tool.export_copy(infos, good_skill, force=True, skills_root=good_root)
            rc_overlap_parent = tool.export_copy(infos, tmp_path, force=True, skills_root=good_root)
        check("export blocks same skills_root", rc_overlap_same == 1)
        check("export blocks inside skills_root", rc_overlap_inside == 1)
        check("export blocks parent of skills_root", rc_overlap_parent == 1)

        # 9. Export detects extra file and extra empty dir as differing.
        exp_root = tmp_path / "exported"
        with contextlib.redirect_stdout(io.StringIO()):
            rc_init = tool.export_copy(infos, exp_root, force=False, skills_root=good_root)
            rc_repeat = tool.export_copy(infos, exp_root, force=False, skills_root=good_root)
        check("initial export succeeds", rc_init == 0)
        check("repeat export unchanged", rc_repeat == 0)
        (exp_root / "naab-demo" / "empty-dir").mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            rc_extra_dir = tool.export_copy(infos, exp_root, force=False, skills_root=good_root)
            rc_force_clean = tool.export_copy(infos, exp_root, force=True, skills_root=good_root)
        check("export detects extra empty dir", rc_extra_dir == 1)
        check(
            "export --force removes extra dir",
            rc_force_clean == 0 and not (exp_root / "naab-demo" / "empty-dir").exists(),
        )

        # 10. Package refuses overlapping skills_root and builds deterministic ZIPs.
        try:
            tool.build_zip(good_skill, good_root, skills_root=good_root)
            check("build_zip blocks skills_root overlap", False, "expected ValidationError")
        except tool.ValidationError:
            check("build_zip blocks skills_root overlap", True)

        out_a = tmp_path / "zip-a"
        out_b = tmp_path / "zip-b"
        zip_a = tool.build_zip(good_skill, out_a, skills_root=good_root)
        zip_b = tool.build_zip(good_skill, out_b, skills_root=good_root)
        check("ZIPs are byte-reproducible", zip_a.read_bytes() == zip_b.read_bytes())
        with zipfile.ZipFile(zip_a) as zf:
            check("ZIP integrity ok", zf.testzip() is None)
            check(
                "ZIP root entries valid",
                sorted(zf.namelist()) == ["naab-demo/SKILL.md", "naab-demo/references/guide.md"],
                str(zf.namelist()),
            )
            check("no temp files left behind", len(list(out_a.iterdir())) == 1)

        # 11. Symlink checks (best effort on Windows where privileges may be absent).
        sym_root = tmp_path / "sym"
        sym_skill = write_valid_skill(sym_root)
        sym_target = tmp_path / "outside.md"
        sym_target.write_text("outside", encoding="utf-8")
        symlink_supported = True
        try:
            os.symlink(sym_target, sym_skill / "references" / "link.md")
        except (OSError, NotImplementedError):
            symlink_supported = False
        if symlink_supported:
            _, errs = tool.validate_all(sym_root)
            check("symlink in skill rejected", any("symbolic link" in e for e in errs), str(errs))

        # 12. cmd_list returns 0 on valid skills and non-zero when validation fails.
        orig_root = tool.SKILLS_ROOT
        orig_validate = tool.validate_all
        try:
            tool.SKILLS_ROOT = good_root
            tool.validate_all = lambda root=good_root: orig_validate(root)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc_list_ok = tool.cmd_list(None)
            check("cmd_list returns 0 on valid skills", rc_list_ok == 0)

            tool.SKILLS_ROOT = dup_root
            tool.validate_all = lambda root=dup_root: orig_validate(root)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc_list = tool.cmd_list(None)
            check("cmd_list returns non-zero on invalid skills", rc_list == 1)
        finally:
            tool.validate_all = orig_validate
            tool.SKILLS_ROOT = orig_root

        # 13. Leading './' in relative reference link resolves cleanly.
        dot_root = tmp_path / "dot"
        dot_skill = write_valid_skill(dot_root)
        dot_md = dot_skill / "SKILL.md"
        dot_md.write_text(
            dot_md.read_text(encoding="utf-8").replace("references/guide.md", "./references/guide.md"),
            encoding="utf-8",
        )
        _, errs = tool.validate_all(dot_root)
        check("dot-slash reference link normalized", not errs, str(errs))

        # 14. ftp:// and file:// URLs are rejected in canonical SKILL.md body.
        ftp_root = tmp_path / "ftp"
        ftp_scheme = "f" + "tp"
        write_valid_skill(ftp_root, extra_body=f"\nSee {ftp_scheme}://example.invalid/pub.\n")
        _, errs = tool.validate_all(ftp_root)
        check("ftp URL rejected in SKILL.md", any("external URL" in e for e in errs), str(errs))

        # 15. Symlinked skill directory is skipped by skill_dirs and reported only once.
        symdir_root = tmp_path / "symdir"
        symdir_root.mkdir(parents=True, exist_ok=True)
        try:
            os.symlink(good_skill, symdir_root / "naab-linked", target_is_directory=True)
            symdir_supported = True
        except (OSError, NotImplementedError):
            symdir_supported = False
        if symdir_supported:
            check("skill_dirs skips symlinked dir", not tool.skill_dirs(symdir_root))
            _, errs = tool.validate_all(symdir_root)
            sym_errs = [e for e in errs if "naab-linked" in e]
            check("symlinked skill dir reported once", len(sym_errs) == 1, str(errs))

        # Ensure unused vars don't bother readers.
        _ = url_skill

    if failures:
        print(f"FAIL: {len(failures)} tool regression check(s) failed")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("PASS: all tool regression and safety checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
