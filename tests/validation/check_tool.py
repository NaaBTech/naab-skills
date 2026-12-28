#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Regression and safety tests for tools/naab-skills.py.

Uses temporary directories only; never modifies canonical Skills or repo files.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest.mock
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


def load_release():
    spec = importlib.util.spec_from_file_location(
        "naab_build_release", REPO_ROOT / "tools" / "build_release.py"
    )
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

    # 1b. Block scalars: leading blank lines keep their line breaks (folded and literal).
    fm_fold_lead, _ = tool.parse_frontmatter(
        "---\nname: naab-demo\ndescription: >\n\n  Use when folded text starts after a blank line here.\n---\n"
    )
    check(
        "folded scalar leading blank line preserved",
        fm_fold_lead["description"] == "\nUse when folded text starts after a blank line here.\n",
        repr(fm_fold_lead["description"]),
    )
    fm_lit_lead, _ = tool.parse_frontmatter(
        "---\nname: naab-demo\ndescription: |\n\n  Use when literal text starts after a blank line here.\n---\n"
    )
    check(
        "literal scalar leading blank line preserved",
        fm_lit_lead["description"] == "\nUse when literal text starts after a blank line here.\n",
        repr(fm_lit_lead["description"]),
    )

    # 1c. Plain scalars YAML would resolve as non-strings must be quoted.
    for typed in ("123", "yes", "null", "~", "1.5", "0x1F", ".inf", "on"):
        try:
            tool.parse_frontmatter(f"---\nname: naab-demo\ndescription: {typed}\n---\n")
            check(f"typed plain scalar rejected ({typed})", False, "parsed without error")
        except tool.ValidationError as exc:
            check(f"typed plain scalar rejected ({typed})", "non-string" in str(exc), str(exc))
    fm_quoted_typed, _ = tool.parse_frontmatter(
        '---\nname: "123"\ndescription: "yes, use when quoting typed words works."\n---\n'
    )
    check("quoted typed scalars stay strings", fm_quoted_typed["name"] == "123" and fm_quoted_typed["description"].startswith("yes,"))

    # 1d. Console encoding helper never raises, even without reconfigure support.
    _real_stdout = sys.stdout
    try:
        sys.stdout = io.StringIO()
        tool._ensure_utf8_stdio()
        _recorded: list[dict] = []

        class _FakeStream(io.StringIO):
            def reconfigure(self, **kwargs):
                _recorded.append(kwargs)

        sys.stdout = _FakeStream()
        tool._ensure_utf8_stdio()
        check("utf-8 stdio helper reconfigures stdout", _recorded == [{"encoding": "utf-8", "errors": "backslashreplace"}], repr(_recorded))
        release = load_release()
        sys.stdout = _FakeStream()
        _recorded.clear()
        release._ensure_utf8_stdio()
        check("utf-8 stdio helper (build_release)", any(k.get("encoding") == "utf-8" for k in _recorded), repr(_recorded))
    finally:
        sys.stdout = _real_stdout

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
            any("does not match filesystem" in e or "does not exist" in e for e in errs),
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

        # 16. Preflight aborts mixed clean+conflict batch with ZERO partial writes.
        multi_root = tmp_path / "multi"
        s1 = write_valid_skill(multi_root, name="naab-alpha")
        s2 = write_valid_skill(multi_root, name="naab-beta")
        multi_infos, errs = tool.validate_all(multi_root)
        check("multi synthetic skills valid", not errs and len(multi_infos) == 2)
        mixed_dest = tmp_path / "mixed-dest"
        (mixed_dest / "naab-beta").mkdir(parents=True)
        (mixed_dest / "naab-beta" / "old.txt").write_text("keep-me", encoding="utf-8")
        unrelated = mixed_dest / "unrelated-folder"
        unrelated.mkdir()
        (unrelated / "note.txt").write_text("do-not-touch", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            rc_mixed = tool.export_copy(multi_infos, mixed_dest, force=False, skills_root=multi_root)
        check("mixed batch aborts before writing", rc_mixed == 1)
        check("no partial write of naab-alpha", not (mixed_dest / "naab-alpha").exists())
        check("existing naab-beta preserved", (mixed_dest / "naab-beta" / "old.txt").exists())

        # 17. --force replaces differing skill while preserving unrelated sibling folder.
        with contextlib.redirect_stdout(io.StringIO()):
            rc_force_multi = tool.export_copy(multi_infos, mixed_dest, force=True, skills_root=multi_root)
        check("force batch succeeds", rc_force_multi == 0)
        check("force preserved unrelated folder", (unrelated / "note.txt").read_text(encoding="utf-8") == "do-not-touch")
        check("force replaced naab-beta", not (mixed_dest / "naab-beta" / "old.txt").exists())
        check("force exported naab-alpha", (mixed_dest / "naab-alpha" / "SKILL.md").is_file())

        # 18. File-vs-directory conflict rejected without --force and cleanly replaced with --force.
        fv_dest = tmp_path / "file-vs-dir"
        fv_dest.mkdir()
        (fv_dest / "naab-alpha").write_text("i-am-a-file", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            rc_fv = tool.export_copy(multi_infos, fv_dest, force=False, skills_root=multi_root)
        check("file-vs-dir conflict rejected", rc_fv == 1 and (fv_dest / "naab-alpha").is_file())
        with contextlib.redirect_stdout(io.StringIO()):
            rc_fv_force = tool.export_copy(multi_infos, fv_dest, force=True, skills_root=multi_root)
        check("file-vs-dir replaced with --force", rc_fv_force == 0 and (fv_dest / "naab-alpha").is_dir())

        # 19. Failure during staging leaves existing destination untouched & cleans temp dirs.
        stage_fail_dest = tmp_path / "stage-fail"
        (stage_fail_dest / "naab-alpha").mkdir(parents=True)
        (stage_fail_dest / "naab-alpha" / "SKILL.md").write_text("original", encoding="utf-8")
        real_copy2 = shutil.copy2
        calls = {"n": 0}

        def failing_copy(src, dst, *a, **kw):
            calls["n"] += 1
            if calls["n"] >= 2:
                raise OSError("simulated disk full during staging")
            return real_copy2(src, dst, *a, **kw)

        with unittest.mock.patch.object(tool.shutil, "copy2", side_effect=failing_copy), \
                contextlib.redirect_stdout(io.StringIO()):
            rc_stage = tool.export_copy(multi_infos, stage_fail_dest, force=True, skills_root=multi_root)
        check("staging failure returns 1", rc_stage == 1)
        check(
            "staging failure preserves original",
            (stage_fail_dest / "naab-alpha" / "SKILL.md").read_text(encoding="utf-8") == "original",
        )
        check("staging failure cleans temp stage dir", not any(p.name.startswith(".naab-stage-") for p in stage_fail_dest.iterdir()))

        # 20. Failure during final swap rolls back previously swapped destinations.
        swap_fail_dest = tmp_path / "swap-fail"
        (swap_fail_dest / "naab-alpha").mkdir(parents=True)
        (swap_fail_dest / "naab-alpha" / "SKILL.md").write_text("alpha-old", encoding="utf-8")
        (swap_fail_dest / "naab-beta").mkdir(parents=True)
        (swap_fail_dest / "naab-beta" / "SKILL.md").write_text("beta-old", encoding="utf-8")
        real_replace = os.replace
        rep_calls = {"n": 0}

        def failing_replace(src, dst):
            rep_calls["n"] += 1
            # 1: alpha->backup, 2: stage/alpha->alpha, 3: beta->backup, 4: FAIL stage/beta->beta
            if rep_calls["n"] == 4:
                raise OSError("simulated swap failure")
            return real_replace(src, dst)

        with unittest.mock.patch.object(tool.os, "replace", side_effect=failing_replace), \
                contextlib.redirect_stdout(io.StringIO()):
            rc_swap = tool.export_copy(multi_infos, swap_fail_dest, force=True, skills_root=multi_root)
        check("swap failure returns 1", rc_swap == 1)
        check(
            "swap failure rolled back naab-alpha",
            (swap_fail_dest / "naab-alpha" / "SKILL.md").read_text(encoding="utf-8") == "alpha-old",
        )
        check(
            "swap failure preserved naab-beta",
            (swap_fail_dest / "naab-beta" / "SKILL.md").read_text(encoding="utf-8") == "beta-old",
        )
        check("swap failure cleans temp stage dir", not any(p.name.startswith(".naab-stage-") for p in swap_fail_dest.iterdir()))

        # 21. Unwritable target (via os.access mock for cross-platform reliability).
        ro_dest = tmp_path / "readonly-dest"
        ro_dest.mkdir()
        with unittest.mock.patch.object(tool.os, "access", return_value=False), \
                contextlib.redirect_stdout(io.StringIO()):
            rc_ro = tool.export_copy(multi_infos, ro_dest, force=True, skills_root=multi_root)
        check("unwritable target rejected in preflight", rc_ro == 1)

        # 22. Rollback failure preserves backup directory instead of deleting it.
        rb_fail_dest = tmp_path / "rollback-fail"
        (rb_fail_dest / "naab-alpha").mkdir(parents=True)
        (rb_fail_dest / "naab-alpha" / "SKILL.md").write_text("alpha-precious", encoding="utf-8")
        rb_calls = {"n": 0}

        def double_fail_replace(src, dst):
            rb_calls["n"] += 1
            # 1: alpha->backup succeeds; 2: stage->alpha fails; 3: backup->alpha restore fails!
            if rb_calls["n"] in (2, 3):
                raise OSError("simulated double replace failure")
            return real_replace(src, dst)

        with unittest.mock.patch.object(tool.os, "replace", side_effect=double_fail_replace), \
                contextlib.redirect_stdout(io.StringIO()):
            rc_rb = tool.export_copy(multi_infos[:1], rb_fail_dest, force=True, skills_root=multi_root)
        check("rollback failure returns 1", rc_rb == 1)
        preserved = [p for p in rb_fail_dest.iterdir() if p.name.startswith(".naab-stage-")]
        check("rollback failure preserves staging backup dir", len(preserved) == 1)
        if preserved:
            check(
                "preserved backup holds original file",
                (preserved[0] / "backup" / "naab-alpha" / "SKILL.md").read_text(encoding="utf-8") == "alpha-precious",
            )

        # 23. VERSION file reading rejects invalid versions cleanly.
        bad_ver = tmp_path / "VERSION"
        bad_ver.write_text("not-semver\n", encoding="utf-8")
        try:
            tool.read_version(bad_ver)
            check("invalid VERSION rejected", False)
        except tool.ValidationError:
            check("invalid VERSION rejected", True)
        check("authoritative VERSION matches tool.VERSION", tool.read_version() == tool.VERSION)

        # 24. Invalid-YAML frontmatter must not pass (platform parser would fail).
        for label, desc_line in (
            ("colon in plain scalar", "description: Provides: demo guidance. Use when testing."),
            ("comment truncates plain scalar", "description: Provides demo guidance # note. Use when testing."),
            ("no space after colon", "description:Provides demo guidance. Use when testing."),
            ("unclosed quote", 'description: "Provides demo guidance. Use when testing.'),
            ("unknown escape", 'description: "Provides demo \\q guidance. Use when testing."'),
        ):
            try:
                tool.parse_frontmatter(f"---\nname: naab-demo\n{desc_line}\n---\n")
                check(f"frontmatter rejects {label}", False)
            except tool.ValidationError:
                check(f"frontmatter rejects {label}", True)
        # \u003c must decode to '<' so the description ban can see it.
        fm_esc, _ = tool.parse_frontmatter(
            '---\nname: naab-demo\ndescription: "a \\u003cb\\u003e. Use when testing."\n---\n'
        )
        check("unicode escape decoded", "<b>" in fm_esc["description"], fm_esc["description"])
        # BOM + block-scalar variants accepted.
        fm_bom, _ = tool.parse_frontmatter(
            "\ufeff--- # comment\nname: naab-demo\ndescription: >+\n  Provides demo. Use when testing.\n---\n"
        )
        check("BOM and >+ accepted", "Use when" in fm_bom["description"])

        # 25. Reference contents are validated (external URL / bad UTF-8 / escape link).
        ref_root = tmp_path / "refbad"
        ref_skill = write_valid_skill(ref_root)
        (ref_skill / "references" / "guide.md").write_text(
            "# Guide\n\nRead this. See [x](" + "HT" + "TPS://example.invalid) and [y](../../outside.md).\n",
            encoding="utf-8",
        )
        _, errs = tool.validate_all(ref_root)
        check("reference external URL caught", any("reference" in e and "external" in e for e in errs), str(errs))
        check("reference escape link caught", any("escapes" in e for e in errs), str(errs))
        (ref_skill / "references" / "guide.md").write_bytes(b"# Guide\n\xff\xfe binary")
        _, errs = tool.validate_all(ref_root)
        check("reference invalid UTF-8 caught", any("UTF-8" in e for e in errs), str(errs))

        # 26. Headings inside fenced code do not satisfy required sections; empty sections fail.
        fence_root = tmp_path / "fence"
        fence_skill = write_valid_skill(fence_root)
        md = fence_skill / "SKILL.md"
        text = md.read_text(encoding="utf-8").replace("## Verification\n\nContent for Verification.\n", "")
        text += "\n```markdown\n## Verification\n\nFake.\n```\n"
        md.write_text(text, encoding="utf-8")
        _, errs = tool.validate_all(fence_root)
        check("fenced heading does not count", any("missing required section: '## Verification'" in e for e in errs), str(errs))

        # 27. Package overwrite requires force; strict SemVer.
        pkg_out = tmp_path / "pkg"
        zp = tool.build_zip(good_skill, pkg_out, skills_root=good_root)
        zp.write_bytes(b"user-modified")
        try:
            tool.build_zip(good_skill, pkg_out, skills_root=good_root)
            check("package overwrite without force refused", False)
        except tool.ValidationError:
            check("package overwrite without force refused", True)
        tool.build_zip(good_skill, pkg_out, skills_root=good_root, force=True)
        check("package overwrite with force works", zp.read_bytes() != b"user-modified")
        for bad in ("01.02.03", "1.0.0-alpha..1", "1.0.0+meta..x"):
            bad_ver.write_text(bad + "\n", encoding="utf-8")
            try:
                tool.read_version(bad_ver)
                check(f"non-SemVer {bad} rejected", False)
            except tool.ValidationError:
                check(f"non-SemVer {bad} rejected", True)

        # 28. H2: an indented '---' inside a block scalar is content, not
        # the frontmatter delimiter; checks see the full description.
        h2_root = tmp_path / "h2"
        h2_skill = write_valid_skill(h2_root)
        h2_md = h2_skill / "SKILL.md"
        h2_md.write_text(
            h2_md.read_text(encoding="utf-8").replace(
                "  Provides demo guidance for testing validation. Use when running tool tests.\n",
                "  Provides demo guidance. Use when running tool tests.\n"
                "  ---\n"
                "  See www.example.com/x for details.\n",
            ),
            encoding="utf-8",
        )
        _, errs = tool.validate_all(h2_root)
        check(
            "indented --- does not truncate frontmatter",
            any("external URL" in e and "description" in e for e in errs),
            str(errs),
        )
        try:
            tool.parse_frontmatter(
                "---\nname: naab-demo\ndescription: Provides demo guidance. Use when testing.\n  ---\n"
            )
            check("indented closing delimiter rejected", False)
        except tool.ValidationError:
            check("indented closing delimiter rejected", True)

        # 29. M4: proper fence tracking and HTML-comment stripping.
        fence4_root = tmp_path / "fence4"
        fence4_skill = write_valid_skill(fence4_root)
        f4_md = fence4_skill / "SKILL.md"
        f4_text = f4_md.read_text(encoding="utf-8").replace(
            "## Verification\n\nContent for Verification.\n", ""
        )
        f4_text += "\n````markdown\n```\n## Verification\n\nFake.\n```\n````\n"
        f4_md.write_text(f4_text, encoding="utf-8")
        _, errs = tool.validate_all(fence4_root)
        check(
            "heading inside longer fence does not count",
            any("missing required section: '## Verification'" in e for e in errs),
            str(errs),
        )
        comment_root = tmp_path / "comment"
        comment_skill = write_valid_skill(comment_root)
        c_md = comment_skill / "SKILL.md"
        c_md.write_text(
            c_md.read_text(encoding="utf-8")
            .replace(
                "## Verification\n\nContent for Verification.\n",
                "<!-- ## Verification\n\nContent. -->\n",
            )
            .replace(
                "- [Demo guide](references/guide.md) — Read when testing.\n",
                "<!-- - [Demo guide](references/guide.md) -->\n",
            ),
            encoding="utf-8",
        )
        _, errs = tool.validate_all(comment_root)
        check(
            "heading in HTML comment does not count",
            any("missing required section: '## Verification'" in e for e in errs),
            str(errs),
        )
        check(
            "reference linked only in HTML comment does not count",
            any("not linked" in e for e in errs),
            str(errs),
        )

        # 30. M7: package-mode export preflights every destination; a
        # differing existing ZIP without --force means zero writes.
        pkg_dest = tmp_path / "pkg-preflight"
        pkg_dest.mkdir()
        beta_zip = pkg_dest / f"naab-beta-{tool.VERSION}.zip"
        beta_zip.write_bytes(b"user-modified")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc_pkg = tool.export_package(multi_infos, pkg_dest, force=False, skills_root=multi_root)
        check("package preflight refuses differing ZIP", rc_pkg == 1)
        check(
            "package preflight wrote nothing",
            not (pkg_dest / f"naab-alpha-{tool.VERSION}.zip").exists()
            and beta_zip.read_bytes() == b"user-modified",
        )
        with contextlib.redirect_stdout(io.StringIO()):
            rc_pkg_force = tool.export_package(multi_infos, pkg_dest, force=True, skills_root=multi_root)
        check(
            "package --force writes all ZIPs",
            rc_pkg_force == 0 and (pkg_dest / f"naab-alpha-{tool.VERSION}.zip").is_file(),
        )

        # 31. H1: build_release refuses to replace a non-empty directory
        # without a prior manifest.json marker; empty and prior-release
        # directories are fine; <file>/release is a clean error.
        release = load_release()
        precious = tmp_path / "precious"
        precious.mkdir()
        (precious / "keep.txt").write_text("keep-me", encoding="utf-8")
        _manifest, problems = release.build_release(precious)
        check(
            "release refuses non-empty dir without marker",
            bool(problems) and (precious / "keep.txt").read_text(encoding="utf-8") == "keep-me",
            str(problems),
        )
        blocker = tmp_path / "blocker-file"
        blocker.write_text("x", encoding="utf-8")
        _manifest, problems = release.build_release(blocker / "release")
        check("release output under a file is a clean error", bool(problems), str(problems))
        rel_out = tmp_path / "release-out"
        rel_out.mkdir()
        manifest, problems = release.build_release(rel_out)
        check(
            "release into empty dir succeeds",
            not problems and manifest.get("artifact_count") == 13,
            str(problems),
        )
        manifest, problems = release.build_release(rel_out)
        check(
            "release into prior release dir succeeds",
            not problems and manifest.get("artifact_count") == 13,
            str(problems),
        )
        combo_out = io.StringIO()
        with contextlib.redirect_stdout(combo_out), contextlib.redirect_stderr(combo_out):
            rc_combo = release.main(["--check-only", "--output", str(tmp_path / "never-created")])
        check(
            "release --check-only --output combo rejected without writing",
            rc_combo == 2 and not (tmp_path / "never-created").exists(),
            combo_out.getvalue(),
        )

        # 32. Assorted final-round checks: out-of-range YAML escape is a
        # clean error, www./protocol-relative URLs and empty references
        # are rejected, reserved name words and negated activation fail.
        try:
            tool.parse_frontmatter(
                '---\nname: naab-demo\ndescription: "Provides demo \\U00110000 guidance. Use when testing."\n---\n'
            )
            check("out-of-range YAML escape rejected cleanly", False)
        except tool.ValidationError:
            check("out-of-range YAML escape rejected cleanly", True)
        for label, extra in (
            ("www URL rejected", "\nSee www.example.com/x now.\n"),
            ("protocol-relative URL rejected", "\nSee //example.com:8080/x now.\n"),
            ("URL inside fence rejected", "\n```\n" + "https" + "://example.invalid/x\n```\n"),
        ):
            url2_root = tmp_path / ("url2-" + label.split()[0])
            write_valid_skill(url2_root, extra_body=extra)
            _, errs = tool.validate_all(url2_root)
            check(label, any("external URL" in e for e in errs), str(errs))
        empty_ref_root = tmp_path / "empty-ref"
        empty_ref_skill = write_valid_skill(empty_ref_root)
        (empty_ref_skill / "references" / "guide.md").write_text("  \n\n", encoding="utf-8")
        _, errs = tool.validate_all(empty_ref_root)
        check("empty reference rejected", any("empty" in e for e in errs), str(errs))
        reserved_root = tmp_path / "reserved"
        write_valid_skill(reserved_root, name="naab-claude-demo")
        _, errs = tool.validate_all(reserved_root)
        check("reserved name word rejected", any("reserved" in e for e in errs), str(errs))
        never_root = tmp_path / "never"
        never_skill = write_valid_skill(never_root)
        never_md = never_skill / "SKILL.md"
        never_md.write_text(
            never_md.read_text(encoding="utf-8").replace(
                "Provides demo guidance for testing validation. Use when running tool tests.",
                "Provides demo guidance for testing validation. Never use when running tool tests.",
            ),
            encoding="utf-8",
        )
        _, errs = tool.validate_all(never_root)
        check("negated activation phrase rejected", any("Use when" in e for e in errs), str(errs))
        # Directional isolate controls and Unicode line/paragraph separators
        # are rejected as hidden characters (matches documented policy).
        for label, hidden_char in (
            ("bidi isolate rejected", chr(0x2066)),
            ("line separator rejected", chr(0x2028)),
        ):
            hidden_root = tmp_path / ("hidden-" + label.split()[0])
            write_valid_skill(hidden_root, extra_body=f"\nHidden {hidden_char}character here.\n")
            _, errs = tool.validate_all(hidden_root)
            check(label, any("hidden" in e for e in errs), str(errs))

        # 33. install command copies canonical skills to a user-level target.
        install_dest = tmp_path / "home-agents" / "skills"
        orig_validate_install = tool.validate_all
        try:
            tool.validate_all = lambda root=good_root: orig_validate_install(root)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc_install = tool.main(["install", "--target", str(install_dest)])
                rc_install_again = tool.main(["install", "--target", str(install_dest)])
                rc_install_overlap = tool.main(["install", "--target", str(tool.SKILLS_ROOT)])
        finally:
            tool.validate_all = orig_validate_install
        check(
            "install copies skills",
            rc_install == 0 and (install_dest / "naab-demo" / "SKILL.md").is_file(),
        )
        check("install repeat is idempotent", rc_install_again == 0)
        check("install refuses canonical root overlap", rc_install_overlap == 1)

        # 34. doctor reports canonical health and custom install targets.
        orig_validate_doctor = tool.validate_all
        doctor_out = io.StringIO()
        try:
            tool.validate_all = lambda root=good_root: orig_validate_doctor(root)
            with contextlib.redirect_stdout(doctor_out), contextlib.redirect_stderr(io.StringIO()):
                rc_doctor_missing = tool.main(["doctor", "--target", str(tmp_path / "no-such-dir")])
                rc_doctor_installed = tool.main(["doctor", "--target", str(install_dest)])
        finally:
            tool.validate_all = orig_validate_doctor
        doctor_text = doctor_out.getvalue()
        check(
            "doctor returns 0 with valid canonical skills",
            rc_doctor_missing == 0 and rc_doctor_installed == 0,
            doctor_text,
        )
        check("doctor reports missing install target", "MISSING" in doctor_text, doctor_text)
        check(
            "doctor reports complete install target",
            f"OK         install target: {install_dest}" in doctor_text,
            doctor_text,
        )
        bad_out = io.StringIO()
        try:
            tool.validate_all = lambda root=good_root: orig_validate_doctor(dup_root)
            with contextlib.redirect_stdout(bad_out), contextlib.redirect_stderr(io.StringIO()):
                rc_doctor_bad = tool.main(["doctor", "--target", str(install_dest)])
        finally:
            tool.validate_all = orig_validate_doctor
        check("doctor returns 1 on invalid canonical skills", rc_doctor_bad == 1, bad_out.getvalue())

        # 34b. doctor detects content drift in an installed copy, not just presence.
        drift_skill_md = install_dest / "naab-demo" / "SKILL.md"
        drift_original = drift_skill_md.read_text(encoding="utf-8")
        drift_skill_md.write_text(drift_original + "\nTampered after install.\n", encoding="utf-8")
        drift_out = io.StringIO()
        try:
            tool.validate_all = lambda root=good_root: orig_validate_doctor(root)
            with contextlib.redirect_stdout(drift_out), contextlib.redirect_stderr(io.StringIO()):
                rc_doctor_drift = tool.main(["doctor", "--target", str(install_dest)])
        finally:
            tool.validate_all = orig_validate_doctor
            drift_skill_md.write_text(drift_original, encoding="utf-8")
        check(
            "doctor reports drifted install copy and returns 1",
            rc_doctor_drift == 1 and "DRIFT" in drift_out.getvalue() and "naab-demo" in drift_out.getvalue(),
            drift_out.getvalue(),
        )

        # 34c. doctor returns 1 for a present-but-incomplete copy (only a
        # wholly missing optional folder may exit 0).
        incomplete_dest = tmp_path / "incomplete-install"
        incomplete_dest.mkdir()
        incomplete_out = io.StringIO()
        try:
            tool.validate_all = lambda root=good_root: orig_validate_doctor(root)
            with contextlib.redirect_stdout(incomplete_out), contextlib.redirect_stderr(io.StringIO()):
                rc_doctor_incomplete = tool.main(
                    ["doctor", "--target", str(incomplete_dest)]
                )
        finally:
            tool.validate_all = orig_validate_doctor
        check(
            "doctor reports incomplete install copy and returns 1",
            rc_doctor_incomplete == 1 and "INCOMPLETE" in incomplete_out.getvalue(),
            incomplete_out.getvalue(),
        )

        # 35. Python 3.9 syntax guard for all shipped Python files.
        syntax_failures = []
        shipped_py = sorted((REPO_ROOT / "tools").rglob("*.py")) + sorted(
            (REPO_ROOT / "tests").rglob("*.py")
        )
        for py_file in shipped_py:
            if "__pycache__" in py_file.parts:
                continue
            try:
                ast.parse(
                    py_file.read_text(encoding="utf-8"),
                    filename=str(py_file),
                    feature_version=(3, 9),
                )
            except SyntaxError as exc:
                syntax_failures.append(f"{py_file.relative_to(REPO_ROOT).as_posix()}: {exc}")
        check(
            "all Python files parse as Python 3.9 syntax",
            not syntax_failures,
            "; ".join(syntax_failures),
        )

        # 36. _has_control_char parity and cmd_doctor file/link target handling.
        check("control char rejects NUL/BEL/US/DEL/C1", all(
            tool._has_control_char(ch, allow_tab=True) for ch in ("\x00", "\x07", "\x1f", "\x7f", "\x9f")
        ))
        check("control char respects allow_tab", not tool._has_control_char("a\tb\n\rc", allow_tab=True) and tool._has_control_char("a\tb", allow_tab=False))
        file_target = tmp_path / "not-a-dir"
        file_target.write_text("file", encoding="utf-8")
        doc_buf = io.StringIO()
        with contextlib.redirect_stdout(doc_buf):
            rc_file_doc = tool.cmd_doctor(argparse.Namespace(target=str(file_target)))
        check("doctor flags regular file target as ERROR", rc_file_doc == 1 and "ERROR" in doc_buf.getvalue(), doc_buf.getvalue())
        j_real = tmp_path / "doc-real"
        j_real.mkdir()
        j_link = tmp_path / "doc-link"
        created_doc_link = False
        try:
            j_link.symlink_to(j_real)
            created_doc_link = True
        except OSError:
            if sys.platform == "win32":
                import _winapi

                _winapi.CreateJunction(str(j_real), str(j_link))
                created_doc_link = True
        if created_doc_link:
            j_buf = io.StringIO()
            with contextlib.redirect_stdout(j_buf):
                rc_j_doc = tool.cmd_doctor(argparse.Namespace(target=str(j_link)))
            check("doctor flags symlink/junction target as DRIFT", rc_j_doc == 1 and "DRIFT" in j_buf.getvalue(), j_buf.getvalue())

        # 37. macOS OS-level /var -> /private/var ancestor allow-list stays narrow.
        with unittest.mock.patch.object(tool.sys, "platform", "darwin"):
            with unittest.mock.patch.object(Path, "resolve", return_value=Path("/private/var")):
                check("macOS /var -> /private/var allowed", tool._is_macos_system_symlink(Path("/var")))
            with unittest.mock.patch.object(Path, "resolve", return_value=Path("/attacker/var")):
                check("macOS /var -> /attacker/var rejected", not tool._is_macos_system_symlink(Path("/var")))
            check("macOS child symlink /var/tmp rejected", not tool._is_macos_system_symlink(Path("/var/tmp")))
        with unittest.mock.patch.object(tool.sys, "platform", "linux"):
            check("linux /var is not exempted", not tool._is_macos_system_symlink(Path("/var")))

        # Keep unused references clear.
        _ = (s1, s2)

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
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
