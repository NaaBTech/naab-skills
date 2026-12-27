#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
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
    "github.com",
    "help.openai.com",
    "instagram.com",
    "learn.chatgpt.com",
    "linkedin.com",
    "naabtech.ir",
    "opencode.ai",
    "platform.claude.com",
    "semver.org",
    "support.claude.com",
    "t.me",
    "x.com",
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
HIDDEN_CHARS = re.compile(r"[\u200b-\u200f\u2028\u2029\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0000-\U000e007f]")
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
            if HIDDEN_CHARS.search(line):
                findings.append(f"{rel}:{i}: hidden Unicode character")
            for url in URL_RE.findall(line):
                if path.is_relative_to(SKILLS_ROOT):
                    findings.append(f"{rel}:{i}: external URL in skill content: {url}")
                elif path.is_relative_to(REPO_ROOT / "tools"):
                    findings.append(f"{rel}:{i}: external URL in tooling: {url}")
                else:
                    parsed = urlsplit(url)
                    if parsed.username or parsed.password:
                        findings.append(f"{rel}:{i}: external URL with userinfo is not allowed: {url}")
                        continue
                    host = (parsed.hostname or "").lower()
                    if host not in ALLOWED_DOC_HOSTS:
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
