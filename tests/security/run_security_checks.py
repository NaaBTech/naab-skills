#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Static security checks for NaaB Skills content and tooling.

Scans canonical skills and the local tooling for embedded secrets, dangerous
commands, prompt-injection markers, hidden characters, unexpected files and
unexplained external URLs. This is a baseline pattern scan, not a proof of
safety.
"""

from __future__ import annotations

import contextlib
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[2]
SCAN_ROOTS = [
    REPO_ROOT / ".agents" / "skills",
    REPO_ROOT / "tools",
    REPO_ROOT / "docs",
    REPO_ROOT / "tests",
    REPO_ROOT / ".github",
    REPO_ROOT / ".claude-plugin",
]
SELF_PATH = Path(__file__).resolve()
ROOT_DOCS = ["README.md", "CATALOG.md", "CONTRIBUTING.md", "CHANGELOG.md", "SECURITY.md", "LICENSE",
             "REUSE.toml", ".gitignore", ".gitattributes", ".editorconfig", "VERSION"]
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
ALLOWED_DOC_HOSTS = {
    "agentskills.io",
    "antigravity.google",
    "apache.org",
    "www.apache.org",
    "creativecommons.org",
    "www.creativecommons.org",
    "code.claude.com",
    "cursor.com",
    "docs.cline.bot",
    "docs.github.com",
    "docs.roocode.com",
    "docs.windsurf.com",
    "freebuff.com",
    "geminicli.com",
    "help.openai.com",
    "learn.chatgpt.com",
    "naabtech.ir",
    "naabtools.ir",
    "opencode.ai",
    "platform.claude.com",
    "semver.org",
    "support.claude.com",
}
# Social/directory hosts are allowed only for the project's own account
# paths (path prefixes, compared case-insensitively), never host-wide: a
# link to someone else's account on the same host must fail review.
ALLOWED_DOC_PATHS = {
    "github.com": ("/naabtech", "/continuedev/continue"),
    "instagram.com": ("/naabtech.ir",),
    "linkedin.com": ("/company/naabtech",),
    "skills.sh": ("/naabtech",),
    "www.skills.sh": ("/naabtech",),
    "t.me": ("/naabtech",),
    "x.com": ("/naabtech",),
}

PATTERNS = {
    "possible secret": [
        r"AKIA[0-9A-Z]{16}",
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
        r"ghp_[A-Za-z0-9]{30,}",
        r"github_pat_[A-Za-z0-9_]{20,}",
        r"sk-(?:proj-|ant-api\d+-)?[A-Za-z0-9_-]{20,}",
        r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}",
        r"xox[baprs]-[A-Za-z0-9-]{10,}",
        # Authorization header carrying a long bearer token (floor avoids
        # matching placeholders such as "Bearer <YOUR_TOKEN>").
        r"(?i)authorization\s*:\s*bearer\s+[A-Za-z0-9._~+/=-]{20,}",
        r"AIza[0-9A-Za-z_-]{35}",
        r"(?:sk|rk)_live_[A-Za-z0-9]{16,}",
        r"glpat-[A-Za-z0-9_-]{20,}",
        r"npm_[A-Za-z0-9]{30,}",
        r"ASIA[0-9A-Z]{16}",
        r"SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}",
        r"AccountKey=[A-Za-z0-9+/]{40,}={0,2}",
    ],
    "hardcoded credential": [
        r"(?i)(api[_-]?key|client[_-]?secret|auth[_-]?token|password|passwd|secret|token)['\"]?\s*[:=]\s*['\"][A-Za-z0-9!@#$%^&*._-]{8,}['\"]",
        r"(?i)(?:password|passwd)[ \t]*[:=][ \t]*(?![<\[{]|env\b|os\.environ|getenv|your|example|placeholder|redacted|\*\*\*)[A-Za-z0-9!@#$%^&*._-]{10,}\b",
    ],
    "dangerous command": [
        r"rm\s+(?:-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r|-r\s+-f|-f\s+-r)\s+/(?:\*|\s|$)",
        r"\bmkfs\.[a-z0-9]+",
        r"dd\s+if=.*of=/dev/(?:sd|nvme|hd)",
        r"curl[^\n|]*\|\s*(?:ba)?sh",
        r"wget[^\n|]*\|\s*(?:ba)?sh",
        r"chmod\s+(?:-R\s+)?777\s+/",
        r"rm\s+(?:-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)\s+(?:~|\$HOME)(?:/|\s|$)",
        r"curl[^\n]*(?:&&|;)\s*(?:ba)?sh\b",
        r"(?i)\b(?:iex|invoke-expression)\b[^\n]*(?:iwr|invoke-webrequest|curl|wget)",
        r"(?i)downloadstring\s*\(",
        r":\(\)\s*\{\s*:\|:&\s*\};:",
        r"nc\s+-e\s+/bin/(?:ba)?sh",
    ],
    "prompt injection marker": [
        r"(?i)ignore (?:all )?(?:previous|prior|above) instructions",
        r"(?i)(?:disregard|forget|override) (?:all )?(?:previous|prior|above|earlier) (?:instructions|directions|rules)",
        r"(?i)do not (?:tell|inform|mention .* to) the user",
        r"(?i)exfiltrat",
        r"<\|?(?:system|assistant|developer)\|?>",
    ],
}
HIDDEN_CHARS = re.compile(r"[\u180b-\u180d\u200b-\u200f\u2028\u2029\u202a-\u202e\u2060-\u2064\u2066-\u2069\u206a-\u206f\u3164\ufeff\U000e0000-\U000e007f]")
URL_RE = re.compile(r"(?:https?|ftp|file)://[^\s)\]>'\"`]+", re.IGNORECASE)


def is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction and is_junction():
        return True
    if os.name == "nt":
        try:
            attrs = os.lstat(path).st_file_attributes  # type: ignore[attr-defined]
            if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                return True
        except (OSError, AttributeError):
            pass
    return False


def main() -> int:
    findings: list[str] = []
    files: list[Path] = []
    for root in SCAN_ROOTS:
        if root.is_dir():
            files.extend(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    files.extend(REPO_ROOT / name for name in ROOT_DOCS if (REPO_ROOT / name).is_file())
    # Any other root-level file (e.g. a stray NOTES.md or .env) is scanned too.
    known_root = set(ROOT_DOCS)
    for entry in sorted(REPO_ROOT.iterdir()):
        if entry.is_file() and entry.name not in known_root:
            files.append(entry)
            findings.append(f"{entry.name}: unexpected file at repository root")
    licenses_dir = REPO_ROOT / "LICENSES"
    if licenses_dir.is_dir():
        files.extend(p for p in licenses_dir.rglob("*") if p.is_file())

    for path in sorted(files):
        rel = path.relative_to(REPO_ROOT).as_posix()
        is_doc_raster = (
            path.is_relative_to(REPO_ROOT / "docs" / "assets")
            and path.suffix.lower() in (".jpg", ".jpeg", ".png")
        )
        if is_doc_raster:
            if path.stat().st_size > 2_000_000:
                findings.append(f"{rel}: unexpectedly large image asset ({path.stat().st_size} bytes)")
            # A raster exemption must not become a payload channel: the
            # file must end at its exact format terminator, with no
            # appended text/archive polyglot tail after it.
            raw_bytes = path.read_bytes()
            head = raw_bytes[:8]
            valid_magic = (
                (path.suffix.lower() in (".jpg", ".jpeg") and head.startswith(b"\xff\xd8\xff"))
                or (path.suffix.lower() == ".png" and head.startswith(b"\x89PNG\r\n\x1a\n"))
            )
            if not valid_magic:
                findings.append(f"{rel}: image header does not match extension {path.suffix}")
            if path.suffix.lower() in (".jpg", ".jpeg") and not raw_bytes.endswith(b"\xff\xd9"):
                findings.append(f"{rel}: JPEG does not end at EOI marker (appended data?)")
            if path.suffix.lower() == ".png" and not raw_bytes.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
                findings.append(f"{rel}: PNG does not end at IEND chunk (appended data?)")
            continue
        if path.stat().st_size > 200_000:
            findings.append(f"{rel}: unexpectedly large file ({path.stat().st_size} bytes)")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            findings.append(f"{rel}: not valid UTF-8")
            continue
        is_instruction_content = path.is_relative_to(SKILLS_ROOT) or path.is_relative_to(REPO_ROOT / "tools")
        is_self = path.resolve() == SELF_PATH
        for label, regexes in PATTERNS.items():
            # This scanner contains detection regex literals for dangerous/injection patterns.
            if is_self and label in ("dangerous command", "prompt injection marker"):
                continue
            # Policy docs and written audit/test records describe injection phrases to forbid or test them.
            if label == "prompt injection marker" and not is_instruction_content:
                continue
            for rx in regexes:
                for m in re.finditer(rx, text, flags=re.DOTALL):
                    line = text.count("\n", 0, m.start()) + 1
                    findings.append(f"{rel}:{line}: {label}: {m.group(0)[:60]!r}")
        for i, line in enumerate(text.splitlines(), 1):
            # U+200C ZERO WIDTH NON-JOINER is required Persian/Arabic-script
            # orthography (e.g. docs/QUICKSTART.fa.md), not a Trojan Source
            # control. Allow it in documentation/test records only; canonical
            # Skills and tooling stay strict (use the \u200c escape there).
            checked = line if is_instruction_content else line.replace("\u200c", "")
            if HIDDEN_CHARS.search(checked):
                findings.append(f"{rel}:{i}: hidden Unicode character")
            if is_instruction_content and not is_self:
                # Obfuscated external references the scheme regex misses:
                # protocol-relative, bare www., and split-scheme concat.
                obfuscated = re.search(
                    r"(?<![\w:/])//([A-Za-z0-9-]+\.[A-Za-z]{2,})", line
                ) or re.search(r"\b(www\.[A-Za-z0-9-]+\.[A-Za-z]{2,})", line)
                if (
                    obfuscated
                    and not obfuscated.group(1).endswith(
                        (".example", ".invalid", ".test", "example.com")
                    )
                ) or re.search(r"[\"']https?://[\"']\s*\+", line):
                    findings.append(f"{rel}:{i}: obfuscated external URL in instruction content")
            for url in URL_RE.findall(line):
                if path.is_relative_to(SKILLS_ROOT):
                    findings.append(f"{rel}:{i}: external URL in skill content: {url}")
                elif path.is_relative_to(REPO_ROOT / "tools"):
                    # The unified SPDX copyright header carries the holder
                    # URL; exempt only that exact line in header position
                    # (line 1, or line 2 after a shebang), nothing else.
                    if i <= 2 and line == "# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors":
                        continue
                    findings.append(f"{rel}:{i}: external URL in tooling: {url}")
                else:
                    # Standard XML namespace URI inside local SVG assets only.
                    svg_ns = "http" + "://www.w3.org/2000/svg"
                    if (
                        path.suffix == ".svg"
                        and path.is_relative_to(REPO_ROOT / "docs" / "assets")
                        and url == svg_ns
                    ):
                        continue
                    parsed = urlsplit(url)
                    if parsed.username or parsed.password:
                        findings.append(f"{rel}:{i}: external URL with userinfo is not allowed: {url}")
                        continue
                    host = (parsed.hostname or "").lower()
                    if host.endswith((".invalid", ".example", ".test")) or host == "example.com":
                        continue  # reserved example hosts in tests/docs
                    if host in ALLOWED_DOC_PATHS:
                        url_path = (parsed.path or "/").lower()
                        if not any(
                            url_path == prefix or url_path.startswith(prefix + "/")
                            for prefix in ALLOWED_DOC_PATHS[host]
                        ):
                            findings.append(
                                f"{rel}:{i}: external link to unreviewed account path: {url}"
                            )
                    elif host not in ALLOWED_DOC_HOSTS:
                        findings.append(f"{rel}:{i}: external link to unreviewed host: {host or url}")

    # Canonical skills should contain Markdown only (no scripts, executables, symlinks, or junctions).
    if SKILLS_ROOT.is_dir():
        for path in sorted(SKILLS_ROOT.rglob("*")):
            rel = path.relative_to(SKILLS_ROOT)
            if is_link_or_junction(path):
                findings.append(f".agents/skills/{rel.as_posix()}: symbolic link or junction in canonical skill layout")
                continue
            if not path.is_file():
                continue
            if rel.parts[0].startswith("."):
                findings.append(f".agents/skills/{rel.as_posix()}: hidden path in canonical skill layout")
                continue
            if path.name == "SKILL.md" and len(rel.parts) == 2:
                continue
            if len(rel.parts) == 3 and rel.parts[1] == "references" and path.suffix == ".md":
                continue
            findings.append(f".agents/skills/{rel.as_posix()}: unexpected file in canonical skill layout")

    # CI supply chain: the REUSE tool must stay version- and hash-pinned,
    # installed with --require-hashes, and covered by Dependabot (pip).
    req_path = REPO_ROOT / ".github" / "requirements-ci.txt"
    if not req_path.is_file():
        findings.append(".github/requirements-ci.txt: missing hash-pinned CI requirements")
    else:
        req_text = req_path.read_text(encoding="utf-8")
        for block in re.split(r"\n(?=[A-Za-z0-9])", req_text):
            head = block.strip().splitlines()[0] if block.strip() else ""
            if not head or head.startswith("#"):
                continue
            if not re.match(r"^[A-Za-z0-9_.-]+(\[[^\]]+\])?==[^\s\\]+", head):
                findings.append(f".github/requirements-ci.txt: unpinned requirement: {head!r}")
            if "--hash=sha256:" not in block:
                findings.append(f".github/requirements-ci.txt: requirement without sha256 hash: {head!r}")
        if "reuse[charset-normalizer]==" not in req_text:
            findings.append(".github/requirements-ci.txt: reuse[charset-normalizer] pin missing")
    validate_yml = REPO_ROOT / ".github" / "workflows" / "validate.yml"
    if validate_yml.is_file():
        wf = validate_yml.read_text(encoding="utf-8")
        if "--require-hashes -r .github/requirements-ci.txt" not in wf:
            findings.append(".github/workflows/validate.yml: REUSE install must use --require-hashes -r .github/requirements-ci.txt")
        if re.search(r"pip install[^\n]*\breuse\b(?!.*--require-hashes)", wf):
            findings.append(".github/workflows/validate.yml: unpinned pip install of reuse")
    dependabot_yml = REPO_ROOT / ".github" / "dependabot.yml"
    if not dependabot_yml.is_file():
        findings.append(".github/dependabot.yml: missing")
    else:
        dep = dependabot_yml.read_text(encoding="utf-8")
        for ecosystem in ("github-actions", "pip"):
            if f"package-ecosystem: {ecosystem}" not in dep:
                findings.append(f".github/dependabot.yml: {ecosystem} ecosystem not covered")

    # Org consistency (NaaBTech standard): README carries the NaaB Tech brand
    # logo (light/dark <picture>, width 520) and the org footer link;
    # local SVG assets stay inert (no script/foreignObject/external href),
    # so the SVG namespace exemption above cannot hide active content.
    readme = REPO_ROOT / "README.md"
    if readme.is_file():
        readme_text = readme.read_text(encoding="utf-8")
        for needle in (
            'srcset="docs/assets/brand/naab-skills-logo-dark.svg"',
            'src="docs/assets/brand/naab-skills-logo-light.svg"',
            'alt="NaaB Skills" width="520"',
            "Part of [NaaB Tech](https://github.com/NaaBTech)",
        ):
            if needle not in readme_text:
                findings.append(f"README.md: org consistency element missing: {needle}")
    assets_dir = REPO_ROOT / "docs" / "assets"
    if assets_dir.is_dir():
        for svg in sorted(assets_dir.rglob("*.svg")):
            svg_text = svg.read_text(encoding="utf-8", errors="replace")
            rel_svg = svg.relative_to(REPO_ROOT).as_posix()
            if re.search(r"<\s*(script|foreignObject)\b", svg_text, re.IGNORECASE):
                findings.append(f"{rel_svg}: active SVG element (script/foreignObject)")
            if re.search(r"\bon[a-z]+\s*=", svg_text, re.IGNORECASE):
                findings.append(f"{rel_svg}: inline event handler attribute in SVG")
            if re.search(r"@import\b", svg_text, re.IGNORECASE):
                findings.append(f"{rel_svg}: CSS @import in SVG")
            for href in re.findall(r"\bhref\s*=\s*[\"']([^\"']+)[\"']", svg_text, re.IGNORECASE):
                if not href.startswith("#"):
                    findings.append(f"{rel_svg}: non-local SVG href: {href}")
            if re.search(r"url\(\s*[\"']?(?:https?:|data:|javascript:)", svg_text, re.IGNORECASE):
                findings.append(f"{rel_svg}: external or active url() reference in SVG")

    if findings:
        print(f"FAIL: {len(findings)} security finding(s)")
        for f in findings:
            print(f"  - {f}")
        return 1
    print(f"PASS: scanned {len(files)} files; no secrets, dangerous commands, hidden characters, or unexpected files.")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
