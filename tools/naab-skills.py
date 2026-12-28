#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""NaaB Skills local utility.

Single canonical source: .agents/skills/<skill-name>/SKILL.md (+ references/).

Commands:
  list                         List canonical skills with basic statistics.
  validate                     Validate every canonical skill.
  export --platform <name>     Copy canonical skills to a platform directory,
                               or build ZIP packages for claude-ai.
  install                      Copy canonical skills to ~/.agents/skills/ for all projects.
  doctor                       Check canonical skills and installed/exported copies.
  package --skill <name>       Build a ZIP package for one skill.

Uses only the Python standard library. Works on Windows, Linux and macOS.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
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

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


class ValidationError(Exception):
    pass


def _ensure_utf8_stdio() -> None:
    """Make console output UTF-8 regardless of the locale code page.

    On Windows the default console encoding (e.g. cp1252) cannot print
    non-ASCII prompts, paths, or JSON reasons and would raise
    UnicodeEncodeError. ``backslashreplace`` guarantees printing never
    crashes even for stray surrogates in paths.
    """
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def read_version(version_file: Path = VERSION_FILE) -> str:
    """Read the authoritative repository version from root `VERSION`."""
    if not version_file.is_file():
        raise ValidationError(f"missing authoritative VERSION file: {version_file}")
    ver = version_file.read_text(encoding="utf-8").strip()
    if not SEMVER_RE.match(ver):
        raise ValidationError(f"invalid version string in {version_file}: {ver!r}")
    return ver


VERSION = read_version()

NAME_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\Z")
REF_NAME_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\.md\Z")
LINK_RE = re.compile(r"\]\(([^)]+)\)")
REF_PATH_RE = re.compile(r"(?<![\w/.-])references/[A-Za-z0-9._-]+\.md")
EXTERNAL_URL_RE = re.compile(r"(?:https?|ftp|file)://", re.IGNORECASE)
# Protocol-relative URLs (//host, //host:port/path). The lookbehind keeps
# ordinary text such as "path//file", "1//2" or a "://" scheme (already
# caught above) from matching, and a space after "//" (code comment) is fine.
PROTOCOL_RELATIVE_RE = re.compile(
    r"(?<![\w/:.])//[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d+)?(?:[/?#]|\Z|[\s)\]\"'<>.,;])"
)
# Bare www. hostnames (www.example.com/x). Requires a dotted host ending in
# a letter TLD so prose like "the www. prefix" or version strings pass.
WWW_URL_RE = re.compile(
    r"(?<![\w@.-])www\.(?:[A-Za-z0-9-]+\.)*[A-Za-z]{2,}(?::\d+)?(?:/\S*)?",
    re.IGNORECASE,
)
ZIP_FIXED_DATE = (2026, 1, 1, 0, 0, 0)

MAX_NAME_LEN = 64
MAX_DESC_LEN = 1024
MAX_BODY_BYTES = 24000  # Antigravity preload body limit
MAX_BODY_LINES = 500    # Agent Skills recommendation
ALLOWED_FRONTMATTER = ("name", "description")
FORBIDDEN_DESC_CHARS = ("<", ">")
MAX_REFERENCE_BYTES = 65536
# Hard stat() gate before reading SKILL.md at all, so a huge file fails fast
# instead of being loaded into memory. A valid file (body < MAX_BODY_BYTES
# plus frontmatter) is far below this.
MAX_SKILL_MD_BYTES = 65536
RESERVED_NAME_WORDS = {"claude", "anthropic"}
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
HIDDEN_CHARS_RE = re.compile(
    "[\u00ad\u034f\u061c\u180b-\u180e\u200b-\u200f\u2028\u2029\u202a-\u202e"
    "\u2060-\u2064\u2066-\u206f\u3164\ufe0f\ufeff\U000e0000-\U000e007f]"
)
# Bare non-portable schemes and entity-obfuscated schemes in skill prose:
# mailto:/data:/javascript:/vbscript:/tel:, https:host (no //), and
# &#104;ttps:// style HTML-entity obfuscation.
BARE_SCHEME_RE = re.compile(
    r"mailto:[^\s@]+@|data:[A-Za-z]+/[A-Za-z0-9.+-]+[;,]"
    r"|(?:javascript|vbscript):[A-Za-z(]|tel:\+?[0-9]"
    r"|\bhttps?:(?!//)[A-Za-z0-9]"
    r"|&#x?[0-9a-fA-F]+;\s*(?:https?|mailto|data|javascript)",
    re.IGNORECASE,
)
# C0/C1 control characters are checked via ordinal bounds in
# _has_control_char() (avoids overly broad regex ranges flagged by CodeQL).
SURROGATE_RE = re.compile("[\ud800-\udfff]")


def _has_control_char(text: str, *, allow_tab: bool) -> bool:
    """True if text contains disallowed C0 (0x00-0x1F) or C1 (0x7F-0x9F) chars."""
    allowed = (9, 10, 13) if allow_tab else (10, 13)
    return any(
        (cp <= 0x1F or 0x7F <= cp <= 0x9F) and cp not in allowed
        for cp in map(ord, text)
    )


def has_external_url(text: str) -> bool:
    """True if text contains a scheme, protocol-relative or www. URL."""
    return bool(
        EXTERNAL_URL_RE.search(text)
        or PROTOCOL_RELATIVE_RE.search(text)
        or WWW_URL_RE.search(text)
        or BARE_SCHEME_RE.search(text)
    )


def bad_text_reasons(text: str, *, allow_tab: bool) -> list[str]:
    """Describe every hidden/control/surrogate problem in text."""
    reasons: list[str] = []
    if HIDDEN_CHARS_RE.search(text):
        reasons.append("hidden/bidi/zero-width characters")
    if SURROGATE_RE.search(text):
        reasons.append("lone surrogate characters")
    if _has_control_char(text, allow_tab=allow_tab):
        reasons.append("control characters")
    return reasons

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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_link_or_junction(path: Path) -> bool:
    """Return True if path is a symbolic link or (on Windows Python 3.12+) an NTFS junction."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction and is_junction():
        return True
    if os.name == "nt":
        try:
            attrs = os.lstat(path).st_file_attributes  # type: ignore[attr-defined]
        except (OSError, AttributeError):
            return False
        return bool(attrs & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
    return False


# macOS ships OS-level root symlinks (/var, /tmp, /etc -> /private/*).
# tempfile.TemporaryDirectory() returns /var/folders/... on macOS, so only
# those exact system symlinks pointing to their exact /private/* target may
# appear as ancestors; any other symlink or junction anywhere is rejected.
_MACOS_SYSTEM_SYMLINKS = {
    "/var": "/private/var",
    "/tmp": "/private/tmp",
    "/etc": "/private/etc",
}


def _is_macos_system_symlink(path: Path) -> bool:
    if sys.platform != "darwin":
        return False
    expected = _MACOS_SYSTEM_SYMLINKS.get(path.as_posix())
    if expected is None:
        return False
    try:
        return path.resolve().as_posix() == expected
    except OSError:
        return False


def has_link_ancestor(path: Path) -> bool:
    """True if path or any existing ancestor is a symlink/junction."""
    cur = path if path.is_absolute() else Path.cwd() / path
    while True:
        if is_link_or_junction(cur) and not _is_macos_system_symlink(cur):
            return True
        if cur == cur.parent:
            return False
        cur = cur.parent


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
    target_resolved = Path(os.path.normcase(str(target.resolve())))
    skills_resolved = Path(os.path.normcase(str(skills_root.resolve())))
    return target_resolved.is_relative_to(skills_resolved) or skills_resolved.is_relative_to(
        target_resolved
    )


_YAML_ESCAPES = {"0": "\0", "a": "\a", "b": "\b", "t": "\t", "\t": "\t", "n": "\n",
                 "v": "\v", "f": "\f", "r": "\r", "e": "\x1b", " ": " ", '"': '"',
                 "/": "/", "\\": "\\", "N": "\x85", "_": "\xa0"}


def unescape_yaml_quoted(raw: str) -> str:
    """Decode a single/double-quoted YAML scalar; reject invalid quoting.

    A trailing `` # comment`` after the closing quote is allowed (YAML).
    Unknown escapes raise ValidationError instead of passing silently, so
    e.g. ``\\u003c`` decodes to ``<`` and is caught by description checks.
    """
    if raw[:1] in ("'", '"'):
        quote = raw[0]
        i = 1
        while i < len(raw):
            ch = raw[i]
            if quote == '"' and ch == "\\":
                i += 2
                continue
            if ch == quote:
                if quote == "'" and raw[i + 1:i + 2] == "'":
                    i += 2
                    continue
                rest = raw[i + 1:].strip()
                if rest and not rest.startswith("#"):
                    raise ValidationError(f"trailing content after quoted scalar: {raw!r}")
                inner = raw[1:i]
                break
            i += 1
        else:
            raise ValidationError(f"unclosed quoted scalar: {raw!r}")
        if quote == "'":
            return inner.replace("''", "'")
        out: list[str] = []
        j = 0
        while j < len(inner):
            ch = inner[j]
            if ch != "\\":
                out.append(ch)
                j += 1
                continue
            if j + 1 >= len(inner):
                raise ValidationError("trailing backslash in double-quoted scalar")
            esc = inner[j + 1]
            if esc in _YAML_ESCAPES:
                out.append(_YAML_ESCAPES[esc])
                j += 2
            elif esc in ("x", "u", "U"):
                width = {"x": 2, "u": 4, "U": 8}[esc]
                digits = inner[j + 2:j + 2 + width]
                if len(digits) != width or not all(c in "0123456789abcdefABCDEF" for c in digits):
                    raise ValidationError(f"invalid YAML escape \\{esc}{digits}")
                codepoint = int(digits, 16)
                if codepoint > 0x10FFFF or 0xD800 <= codepoint <= 0xDFFF:
                    raise ValidationError(
                        f"YAML escape \\{esc}{digits} is not a valid Unicode scalar value"
                    )
                out.append(chr(codepoint))
                j += 2 + width
            else:
                raise ValidationError(f"unknown YAML escape \\{esc}")
        return "".join(out)
    return raw


_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_HTML_COMMENT_RE = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)


def strip_fenced_blocks(text: str) -> str:
    """Remove fenced code blocks so heading/link scans see real structure.

    CommonMark fence rules: an opening fence is up to 3 spaces of indent
    plus 3+ backticks or tildes (a backtick fence's info string may not
    contain backticks). A closing fence must use the same character, be
    at least as long as the opening fence, and carry no info string.
    An unclosed fence swallows the rest of the document.
    """
    out: list[str] = []
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        match = _FENCE_RE.match(line)
        if not fence_char:
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                continue
            out.append(line)
        else:
            if (
                match
                and match.group(1)[0] == fence_char
                and len(match.group(1)) >= fence_len
                and not match.group(2).strip()
            ):
                fence_char = ""
                fence_len = 0
            # Lines inside a fence (and the closing fence) never count
            # as headings or links.
            continue
    return "\n".join(out)


def strip_html_comments(text: str) -> str:
    """Remove HTML comments so commented-out headings/links do not count.

    An unterminated comment swallows the rest of the document, matching
    how HTML renderers treat it.
    """
    return _HTML_COMMENT_RE.sub("", text)


def scan_markdown(text: str) -> str:
    """Text used for heading/link detection: no fenced blocks, no comments."""
    return strip_html_comments(strip_fenced_blocks(text))


_FRONTMATTER_DELIM_RE = re.compile(r"^---(?:[ \t]+#.*|[ \t]*)$")
_BLOCK_SCALAR_RE = re.compile(
    r"([>|])(?:([+-])([1-9])?|([1-9])([+-])?)?(?: +#.*)?"
)
# Plain scalars a YAML parser would resolve to a non-string (null, boolean,
# integer, float, timestamp, or sexagesimal). Quoting the value keeps it a
# string on every platform.
_YAML_NONSTRING_RE = re.compile(
    r"(?:~|null|Null|NULL"
    r"|true|True|TRUE|false|False|FALSE"
    r"|yes|Yes|YES|no|No|NO|on|On|ON|off|Off|OFF"
    r"|[-+]?0b[0-1_]+|[-+]?0o[0-7_]+|[-+]?0x[0-9a-fA-F_]+"
    r"|[-+]?0[0-7_]+"
    r"|[-+]?(?:0|[1-9][0-9_]*)(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?"
    r"|[-+]?\.[0-9]+(?:[eE][-+]?[0-9]+)?"
    r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)"
    # YAML 1.1 timestamps (PyYAML resolves these to date/datetime).
    r"|[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}"
    r"(?:[Tt]|[ \t]+)[0-9]{1,2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]*)?"
    r"(?:[ \t]*(?:Z|[-+][0-9]{1,2}(?::[0-9]{1,2})?))?"
    r"|[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}"
    # Sexagesimal integers/floats (PyYAML resolves 1:30 to 90).
    r"|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+(?:\.[0-9_]*)?)\Z"
)


def _decode_block_scalar(style: str, chomping: str, lines: list[str]) -> str:
    """Decode literal (|) or folded (>) block-scalar content lines.

    ``lines`` are content lines with the block indentation already removed
    (extra indentation preserved). Chomping: ``-`` strips the final
    newline, default clips to exactly one, ``+`` keeps every trailing
    blank line. Blank lines count toward the value (and therefore toward
    the description length limit); they are never silently dropped.
    """
    trailing_blanks = 0
    for line in reversed(lines):
        if line.strip():
            break
        trailing_blanks += 1
    core = lines[: len(lines) - trailing_blanks] if trailing_blanks else list(lines)
    if not core:
        return "\n" * len(lines) if chomping == "+" else ""
    if style == "|":
        text = "\n".join(core)
    else:
        parts: list[str] = []
        for idx, line in enumerate(core):
            if idx == 0:
                # A leading blank line contributes its line break; dropping
                # it would decode one newline fewer than a YAML parser.
                parts.append("\n" if not line.strip() else line)
                continue
            prev = core[idx - 1]
            # Fold a single newline between plain lines to a space. Each
            # blank line contributes exactly one newline; more-indented
            # lines keep their newlines.
            if not line.strip():
                parts.append("\n")
            elif not prev.strip():
                parts.append(line)
            elif line.startswith(" ") or prev.startswith(" "):
                parts.append("\n" + line)
            else:
                parts.append(" " + line)
        text = "".join(parts)
    if chomping == "-":
        return text
    if chomping == "+":
        return text + "\n" * (1 + trailing_blanks)
    return text + "\n"


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse the restricted YAML frontmatter used by canonical skills.

    Supports ``key: value`` and folded/literal block scalars
    (``>``, ``>-``, ``>+``, ``|``, ``|-``, ``|+``, optional indentation
    indicator and comment). Rejects values a real YAML parser would
    reject or read differently (plain scalars containing ``: `` or
    `` #``, plain scalars that resolve to null/boolean/number, leading
    indicators, tabs around the colon or in block-scalar
    indentation, unclosed quotes, unknown escapes) so validation matches
    what agent platforms actually load. Delimiters must start at column 0,
    so an indented ``---`` inside a block scalar is content, not the end
    of the frontmatter. A UTF-8 BOM and ``--- # comment`` lines are
    accepted.
    """
    if text.startswith("\ufeff"):
        text = text[1:]
    # Split only on real line endings (LF/CRLF/CR). str.splitlines() would
    # also split on U+2028/U+2029 and C0 separators, silently hiding those
    # characters from the hidden/control-character checks.
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or not _FRONTMATTER_DELIM_RE.match(lines[0]):
        raise ValidationError("file must start with YAML frontmatter ('---')")
    try:
        end = next(
            i for i in range(1, len(lines)) if _FRONTMATTER_DELIM_RE.match(lines[i])
        )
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
        if "\t" in key:
            raise ValidationError(
                f"frontmatter line {i + 1}: tabs are not allowed before ':' in YAML"
            )
        key = key.strip()
        if not key:
            raise ValidationError(f"empty key at frontmatter line {i + 1}")
        if value and not value[0].isspace():
            raise ValidationError(
                f"frontmatter line {i + 1}: YAML requires a space after ':' in '{key}:'"
            )
        if "\t" in value[: len(value) - len(value.lstrip())]:
            raise ValidationError(
                f"frontmatter line {i + 1}: tabs are not allowed after ':' in YAML"
            )
        value = value.strip()
        if key in data:
            raise ValidationError(f"duplicate frontmatter key: {key}")
        block_match = _BLOCK_SCALAR_RE.fullmatch(value)
        if block_match:
            style = block_match.group(1)
            chomping = block_match.group(2) or block_match.group(5) or ""
            explicit_indent = block_match.group(3) or block_match.group(4)
            block_indent = int(explicit_indent) if explicit_indent else None
            block: list[str] = []
            i += 1
            while i < end:
                line = lines[i]
                if not line.strip():
                    block.append("")
                    i += 1
                    continue
                if line[0] not in (" ", "\t"):
                    break
                indent_text = line[: len(line) - len(line.lstrip())]
                if "\t" in indent_text:
                    raise ValidationError(
                        f"frontmatter line {i + 1}: tabs are not allowed in "
                        "block scalar indentation"
                    )
                indent = len(indent_text)
                if block_indent is None:
                    block_indent = indent
                if indent < block_indent:
                    raise ValidationError(
                        f"frontmatter line {i + 1}: block scalar line is "
                        "indented less than the block scalar content"
                    )
                block.append(line[block_indent:])
                i += 1
            data[key] = _decode_block_scalar(style, chomping, block)
            continue
        if value == "" or value.startswith(
            ("[", "]", "{", "}", "&", "*", "!", "-", "?", ":", "#", "|", ">", "%", "@", "`", ",")
        ):
            raise ValidationError(
                f"unsupported YAML value for '{key}': canonical frontmatter must be a plain string or block scalar"
            )
        if value[:1] in ("'", '"'):
            data[key] = unescape_yaml_quoted(value)
        else:
            if ": " in value or value.endswith(":"):
                raise ValidationError(
                    f"plain scalar for '{key}' contains ': ' (invalid YAML); quote it or use a block scalar"
                )
            if " #" in value:
                raise ValidationError(
                    f"plain scalar for '{key}' contains ' #' (YAML comment); quote it or use a block scalar"
                )
            if _YAML_NONSTRING_RE.match(value):
                raise ValidationError(
                    f"plain scalar for '{key}' ({value!r}) would be read as a "
                    "non-string YAML value (null/boolean/number); quote it to keep it a string"
                )
            data[key] = value
        i += 1

    body = "\n".join(lines[end + 1:])
    return data, body

def skill_dirs(root: Path = SKILLS_ROOT) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(
        p
        for p in root.iterdir()
        if p.is_dir() and not p.name.startswith(".") and not is_link_or_junction(p)
    )


_NEGATION_WORDS = {
    "never", "not", "no", "don't", "dont", "doesn't", "doesnt",
    "cannot", "can't", "cant", "avoid", "without",
}


def _has_activation_phrase(desc: str) -> bool:
    """True if desc states a positive 'Use when' activation condition.

    A negated occurrence ("Never use when ...", "Do not use when ...")
    does not count; at least one non-negated occurrence is required.
    """
    for match in re.finditer(r"\buse when\b", desc, re.IGNORECASE):
        prefix = desc[: match.start()]
        # Only the current sentence/clause can negate the phrase.
        clause = re.split(r"[.;:!?]", prefix)[-1]
        words = re.findall(r"[a-z']+", clause.lower())
        if not any(word in _NEGATION_WORDS for word in words):
            return True
    return False


def _link_candidates(scan_text: str, *, include_bare_ref_paths: bool) -> set[str]:
    """Collect link targets: Markdown links, HTML href/src, and
    reference-style link definitions (plus bare references/*.md mentions
    in SKILL.md, where they are written relative to the skill root)."""
    candidates = set(LINK_RE.findall(scan_text))
    candidates |= set(re.findall(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', scan_text))
    candidates |= set(re.findall(r"(?:href|src)\s*=\s*([^\s>\"\']+)", scan_text))
    candidates |= set(re.findall(r"^\[[^\]]+\]:\s*(\S+)", scan_text, flags=re.MULTILINE))
    if include_bare_ref_paths:
        candidates |= set(REF_PATH_RE.findall(scan_text))
    return candidates


def _check_link_targets(
    candidates: set[str],
    base_dir: Path,
    skill_dir: Path,
    where: str,
) -> tuple[set[str], list[str]]:
    """Validate link targets relative to base_dir, staying inside skill_dir.

    Returns (referenced skill-relative POSIX paths, error messages).
    The same rules apply to SKILL.md and to reference files: no external
    or protocol-relative targets, forward slashes only, exact-case paths.
    """
    referenced: set[str] = set()
    errors: list[str] = []
    remote_schemes = (
        "http:", "https:", "mailto:", "ftp:", "file:", "data:",
        "javascript:", "vbscript:", "tel:",
    )
    for raw_target in sorted(candidates):
        target = raw_target.strip()
        if target.startswith("<") and ">" in target:
            target = target[1 : target.index(">")].strip()
        else:
            target = re.split(r'\s+["\']', target, maxsplit=1)[0].strip()
        target = target.split("#", 1)[0].strip()
        if not target:
            continue
        if (
            target.startswith("//")
            or target.lower().startswith(remote_schemes)
            or has_external_url(target)
        ):
            errors.append(f"external or non-portable link target is not allowed in {where}: {raw_target}")
            continue
        if "\\" in target:
            errors.append(f"link in {where} must use forward slashes ('/'), not backslashes: {target}")
            continue
        if re.match(r"^[A-Za-z]:", target):
            errors.append(f"link in {where} must be a relative path, not a drive path: {target}")
            continue
        resolved = (base_dir / target).resolve()
        try:
            rel = resolved.relative_to(skill_dir.resolve())
        except ValueError:
            errors.append(f"link in {where} escapes skill directory: {target}")
            continue
        if not resolved.is_file():
            errors.append(f"linked file in {where} does not exist: {target}")
        elif not has_exact_case_path(base_dir, target):
            errors.append(f"link path case in {where} does not match filesystem: {target}")
        else:
            referenced.add(rel.as_posix())
    return referenced, errors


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
            if path.stem.lower() in WINDOWS_RESERVED:
                errors.append(f"reference name is a Windows reserved device name: {rel_posix}")
            continue
        errors.append(
            "unexpected file in canonical skill layout (only SKILL.md and references/*.md allowed): "
            + rel_posix
        )
    # Size gate via stat() before reading, so a huge SKILL.md fails fast.
    try:
        skill_md_bytes = skill_md.stat().st_size
    except OSError as exc:
        errors.append(f"cannot stat SKILL.md: {exc}")
        return info
    if skill_md_bytes > MAX_SKILL_MD_BYTES:
        errors.append(
            f"SKILL.md is {skill_md_bytes} bytes; limit is {MAX_SKILL_MD_BYTES} "
            "(move detail to references/)"
        )
        return info
    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        errors.append("SKILL.md is not valid UTF-8")
        return info
    except OSError as exc:
        errors.append(f"cannot read SKILL.md: {exc}")
        return info

    try:
        meta, body = parse_frontmatter(text)
    except ValidationError as exc:
        errors.append(str(exc))
        return info

    info["meta"] = meta
    info["body"] = body
    # splitlines() normalized CRLF away; add back one byte per CRLF ending.
    info["body_bytes"] = len(body.encode("utf-8")) + text.count("\r\n")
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
        reserved = sorted(RESERVED_NAME_WORDS.intersection(name.split("-")))
        if reserved:
            errors.append(
                "name must not contain reserved word(s): " + ", ".join(reserved)
            )

    desc = meta.get("description", "")
    if desc:
        if len(desc) > MAX_DESC_LEN:
            errors.append(f"description exceeds {MAX_DESC_LEN} characters ({len(desc)})")
        if len(desc) < 30:
            errors.append("description is too short to describe capability and activation")
        if any(ch in desc for ch in FORBIDDEN_DESC_CHARS):
            errors.append("description must not contain '<' or '>' characters")
        if not _has_activation_phrase(desc):
            errors.append("description must state activation conditions with 'Use when'")
        if has_external_url(desc):
            errors.append("external URL is not allowed in the description")
        for reason in bad_text_reasons(desc, allow_tab=False):
            errors.append(f"{reason} are not allowed in the description")

    # Required section headings, in the standard order and without duplicates.
    # Fenced code and HTML comments do not count as structure.
    scan_body = scan_markdown(body)
    heading_list = re.findall(r"^## +(.+?)\s*$", scan_body, flags=re.MULTILINE)
    _parts = re.split(r"^## +(.+?)\s*$", scan_body, flags=re.MULTILINE)
    for _idx in range(1, len(_parts) - 1, 2):
        if _parts[_idx] in REQUIRED_SECTIONS and not _parts[_idx + 1].strip():
            errors.append(f"required section is empty: '## {_parts[_idx]}'")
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

    if info["body_bytes"] >= MAX_BODY_BYTES:
        errors.append(
            f"SKILL.md body is {info['body_bytes']} bytes; limit is {MAX_BODY_BYTES} (move detail to references/)"
        )
    if info["body_lines"] > MAX_BODY_LINES:
        errors.append(
            f"SKILL.md body has {info['body_lines']} lines; limit is {MAX_BODY_LINES}"
        )

    # Canonical Skills must not contain external URLs or hidden text.
    # This scans the full body, including fenced code blocks and HTML
    # comments: shipped text is shipped text wherever it sits.
    if has_external_url(body):
        errors.append("external URL is not allowed in canonical SKILL.md content")
    for reason in bad_text_reasons(body, allow_tab=True):
        errors.append(f"{reason} are not allowed in SKILL.md")

    # Relative links and reference paths must exist, match case, and stay inside the skill.
    referenced, link_errors = _check_link_targets(
        _link_candidates(scan_body, include_bare_ref_paths=True),
        skill_dir,
        skill_dir,
        "SKILL.md",
    )
    errors.extend(link_errors)

    # References must be linked from the References section specifically.
    ref_section = ""
    for _idx in range(1, len(_parts) - 1, 2):
        if _parts[_idx] == "References":
            ref_section = _parts[_idx + 1]
    linked_in_refs = {m.lstrip("./") if m.startswith("./") else m for m in re.findall(r"(?:\./)?references/[A-Za-z0-9._-]+\.md", ref_section)}

    ref_dir = skill_dir / "references"
    if ref_dir.is_dir() and not is_link_or_junction(ref_dir):
        for path in sorted(ref_dir.glob("*.md")):
            if is_link_or_junction(path):
                continue
            rel = path.relative_to(skill_dir).as_posix()
            info["references"].append(rel)
            if rel not in referenced:
                errors.append(f"reference is not linked from SKILL.md: {rel}")
            elif rel not in linked_in_refs:
                errors.append(f"reference must be linked from the References section: {rel}")
            # Reference contents are shipped too: validate them like SKILL.md.
            # Size gate via stat() before reading the file at all.
            try:
                ref_bytes = path.stat().st_size
            except OSError as exc:
                errors.append(f"cannot stat reference {rel}: {exc}")
                continue
            if ref_bytes > MAX_REFERENCE_BYTES:
                errors.append(
                    f"reference exceeds {MAX_REFERENCE_BYTES} bytes ({ref_bytes}): {rel}"
                )
                continue
            try:
                raw = path.read_bytes()
            except OSError as exc:
                errors.append(f"cannot read reference {rel}: {exc}")
                continue
            try:
                ref_text = raw.decode("utf-8")
            except UnicodeDecodeError:
                errors.append(f"reference is not valid UTF-8: {rel}")
                continue
            if not ref_text.strip():
                errors.append(f"reference file is empty: {rel}")
                continue
            # Full-text URL/hidden scan, including fenced blocks/comments.
            if has_external_url(ref_text):
                errors.append(f"external URL is not allowed in reference: {rel}")
            for reason in bad_text_reasons(ref_text, allow_tab=True):
                errors.append(f"{reason} are not allowed in reference: {rel}")
            # Same link rules as SKILL.md (HTML href/src, reference-style
            # definitions, backslashes, exact-case paths), resolved
            # relative to the reference file's own directory.
            _ref_referenced, ref_link_errors = _check_link_targets(
                _link_candidates(scan_markdown(ref_text), include_bare_ref_paths=False),
                path.parent,
                skill_dir,
                f"reference {rel}",
            )
            errors.extend(ref_link_errors)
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
        else:
            # FIFOs, sockets, devices: never "identical" to a canonical tree.
            has_link = True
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

    if has_link_ancestor(target_root):
        errors.append(f"target directory is or is under a symbolic link or junction, refusing to export: {target_root}")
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

    # Differently-cased existing entries collide on case-insensitive
    # filesystems (and when synced to one), even though they look like
    # distinct directories on Linux. Refuse rather than create a clash;
    # --force does not delete a differently-cased entry implicitly.
    existing_by_lower: dict[str, str] = {}
    if target_root.is_dir():
        try:
            for entry in target_root.iterdir():
                existing_by_lower.setdefault(entry.name.lower(), entry.name)
        except OSError as exc:
            errors.append(f"cannot list target directory {target_root}: {exc}")
            return to_export, unchanged, errors

    for info in infos:
        src: Path = info["dir"]
        if is_link_or_junction(src) or not src.is_dir():
            errors.append(f"source skill directory is missing or unsafe: {src}")
            continue
        clash = existing_by_lower.get(src.name.lower())
        if clash is not None and clash != src.name:
            errors.append(
                f"destination '{target_root / clash}' differs only by case from "
                f"'{src.name}'; refusing to create a case-insensitive collision. "
                "Rename or remove the existing entry first."
            )
            continue
        dest = target_root / src.name
        if is_link_or_junction(dest):
            errors.append(f"destination is a symbolic link or junction, refusing to overwrite: {dest}")
            continue
        if dest.exists():
            try:
                identical = dest.is_dir() and _trees_identical(src, dest)
            except OSError as exc:
                errors.append(f"cannot read existing destination {dest}: {exc}")
                continue
            if identical:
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
            # Re-check layout at copy time (not only at validation time)
            # so a stray .env/scripts file can never be swept into an
            # export, even via direct API use or a validation/copy race.
            try:
                layout_files = _validate_zip_layout(src)
            except ValidationError as exc:
                raise OSError(str(exc)) from exc
            for src_file in layout_files:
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
            try:
                shutil.rmtree(staging_root)
            except OSError as exc:
                print(f"warning: could not remove staging directory '{staging_root}': {exc}", file=sys.stderr)
        if created_root and target_root.is_dir():
            with contextlib.suppress(OSError):
                if not any(target_root.iterdir()):
                    target_root.rmdir()


def _validate_zip_layout(skill_dir: Path) -> list[Path]:
    """Return the files to package, rejecting anything outside the
    canonical layout (only SKILL.md and direct references/*.md files).

    Packaging must never sweep up stray files such as .env or scripts/
    that happen to sit in the skill directory.
    """
    files: list[Path] = []
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        rel_posix = rel.as_posix()
        if is_link_or_junction(path):
            raise ValidationError(f"symbolic links are not allowed in a skill package: {rel_posix}")
        if path.is_dir():
            if rel_posix != "references":
                raise ValidationError(f"unexpected directory in skill package layout: {rel_posix}")
            continue
        if not path.is_file():
            raise ValidationError(f"unexpected non-file entry in skill package layout: {rel_posix}")
        if rel_posix == "SKILL.md" or (
            len(rel.parts) == 2 and rel.parts[0] == "references" and REF_NAME_RE.match(path.name)
        ):
            files.append(path)
        else:
            raise ValidationError(
                "unexpected file in skill package layout "
                f"(only SKILL.md and references/*.md allowed): {rel_posix}"
            )
    if not any(path.name == "SKILL.md" and path.parent == skill_dir for path in files):
        raise ValidationError(f"skill is missing a regular SKILL.md: {skill_dir}")
    return files


def _render_zip_bytes(skill_dir: Path, files: list[Path]) -> bytes:
    """Render the deterministic skill ZIP in memory (no writes)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in files:
            arc = f"{skill_dir.name}/{path.relative_to(skill_dir).as_posix()}"
            zi = zipfile.ZipInfo(arc, date_time=ZIP_FIXED_DATE)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3  # Unix, so bytes match across platforms
            zi.external_attr = 0o100644 << 16
            zf.writestr(zi, path.read_bytes())
    return buffer.getvalue()


def _check_zip_destination(
    skill_dir: Path,
    out_dir: Path,
    skills_root: Path,
    force: bool,
    *,
    existing_by_lower: dict[str, str] | None = None,
) -> tuple[Path, bytes]:
    """Preflight one ZIP destination without writing anything.

    Returns (zip_path, rendered_bytes). Raises ValidationError on any
    problem: unsafe output dir, layout violations, case-insensitive
    collisions, symlink/non-file destinations, or a differing existing
    ZIP without --force.
    """
    if not skill_dir.is_dir() or is_link_or_junction(skill_dir):
        raise ValidationError(f"skill directory is missing or unsafe: {skill_dir}")
    if has_link_ancestor(out_dir):
        raise ValidationError(f"output directory is a symbolic link or junction: {out_dir}")
    if overlaps_skills_root(out_dir, skills_root):
        raise ValidationError(
            f"output directory '{out_dir}' overlaps the canonical skills root '{skills_root}'"
        )
    if out_dir.exists() and not out_dir.is_dir():
        raise ValidationError(f"output path exists and is not a directory: {out_dir}")
    files = _validate_zip_layout(skill_dir)
    zip_name = f"{skill_dir.name}-{VERSION}.zip"
    zip_path = out_dir / zip_name
    if existing_by_lower is None:
        existing_by_lower = {}
        if out_dir.is_dir():
            for entry in out_dir.iterdir():
                existing_by_lower.setdefault(entry.name.lower(), entry.name)
    clash = existing_by_lower.get(zip_name.lower())
    if clash is not None and clash != zip_name:
        raise ValidationError(
            f"destination '{out_dir / clash}' differs only by case from '{zip_name}'; "
            "refusing to create a case-insensitive collision. "
            "Rename or remove the existing entry first."
        )
    if is_link_or_junction(zip_path):
        raise ValidationError(f"refusing to overwrite symbolic link ZIP path: {zip_path}")
    if zip_path.exists() and not zip_path.is_file():
        raise ValidationError(f"ZIP path exists and is not a file: {zip_path}")
    rendered = _render_zip_bytes(skill_dir, files)
    if (
        zip_path.is_file()
        and not force
        and hashlib.sha256(zip_path.read_bytes()).digest() != hashlib.sha256(rendered).digest()
    ):
        raise ValidationError(
            f"{zip_path} already exists and differs; use --force to overwrite"
        )
    return zip_path, rendered


def _write_zip_bytes(zip_path: Path, rendered: bytes) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{zip_path.stem}-", suffix=".zip.tmp", dir=zip_path.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(rendered)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, zip_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def build_zip(skill_dir: Path, out_dir: Path, skills_root: Path = SKILLS_ROOT, force: bool = False) -> Path:
    zip_path, rendered = _check_zip_destination(skill_dir, out_dir, skills_root, force)
    _write_zip_bytes(zip_path, rendered)
    return zip_path


def export_package(
    infos: list[dict],
    target_root: Path,
    force: bool,
    skills_root: Path = SKILLS_ROOT,
) -> int:
    """Package every skill as a ZIP, preflighting ALL destinations first.

    If any destination is unsafe or a differing ZIP exists without
    --force, nothing is written at all (not even the output directory).
    """
    existing_by_lower: dict[str, str] = {}
    if target_root.is_dir() and not is_link_or_junction(target_root):
        try:
            for entry in target_root.iterdir():
                existing_by_lower.setdefault(entry.name.lower(), entry.name)
        except OSError as exc:
            print(f"error: cannot list target directory {target_root}: {exc}", file=sys.stderr)
            return 1
    plan: list[tuple[dict, Path, bytes]] = []
    errors: list[str] = []
    seen_lower: dict[str, str] = {}
    for info in infos:
        zip_name = f"{info['dir'].name}-{VERSION}.zip"
        other = seen_lower.get(zip_name.lower())
        if other is not None and other != zip_name:
            errors.append(
                f"skills would produce case-insensitively colliding ZIP names: "
                f"'{other}' and '{zip_name}'"
            )
            continue
        seen_lower[zip_name.lower()] = zip_name
        try:
            zip_path, rendered = _check_zip_destination(
                info["dir"], target_root, skills_root, force,
                existing_by_lower=existing_by_lower,
            )
        except (ValidationError, OSError) as exc:
            errors.append(str(exc))
            continue
        plan.append((info, zip_path, rendered))
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    try:
        for info, zip_path, rendered in plan:
            _write_zip_bytes(zip_path, rendered)
            print(f"packaged   {info['name']} -> {zip_path}")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0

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


def _user_path(raw: str | None) -> Path | None:
    """Absolute path for a user-supplied --target/--output, or None if empty.

    Relative paths are made absolute WITHOUT resolving symlinks, so the
    symlink-ancestor refusal sees the path the user actually named
    (resolving first would silently write through a symlinked ancestor).
    """
    if raw is None or not raw.strip():
        return None
    target = Path(raw).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    return target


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
        if args.target is not None or args.force:
            print(
                f"error: --target/--force do not apply to native platform '{platform}' "
                f"(it reads {spec['target']} directly); nothing was written.",
                file=sys.stderr,
            )
            return 2
        print(
            f"Platform '{platform}' reads .agents/skills/ directly ({spec['target']}); "
            "no export is required. The canonical skills are already usable."
        )
        return 0

    if args.target is not None:
        target = _user_path(args.target)
        if target is None:
            print("error: --target must not be empty", file=sys.stderr)
            return 2
    else:
        target = REPO_ROOT / spec["target"]

    if spec["mode"] == "package":
        return export_package(infos, target, args.force)
    return export_copy(infos, target, args.force)


def cmd_install(args: argparse.Namespace) -> int:
    infos, errors = validate_all()
    if errors:
        print("error: canonical skills failed validation; fix problems before installing.")
        for err in errors:
            print(f"  - {err}")
        return 1
    if args.target is not None:
        target = _user_path(args.target)
        if target is None:
            print("error: --target must not be empty", file=sys.stderr)
            return 2
    else:
        target = Path.home() / ".agents" / "skills"
    return export_copy(infos, target, args.force)


def cmd_doctor(args: argparse.Namespace) -> int:
    """Report canonical skill health and the state of local install/export copies."""
    infos, errors = validate_all()
    if errors:
        print(f"Canonical skills: FAIL ({len(errors)} problem(s))")
        for err in errors:
            print(f"  - {err}")
    else:
        ref_count = sum(len(i["references"]) for i in infos)
        print(f"Canonical skills: OK ({len(infos)} skills, {ref_count} references)")
    expected = {i["name"] for i in infos}
    canonical_dirs = {i["name"]: i["dir"] for i in infos}
    drift_found = False
    targets: list[tuple[str, Path]] = []
    if args.target is not None:
        target = _user_path(args.target)
        if target is None:
            print("error: --target must not be empty", file=sys.stderr)
            return 2
        targets.append(("install target", target))
    else:
        targets.append(("user install", Path.home() / ".agents" / "skills"))
        for platform, spec in PLATFORMS.items():
            if spec["mode"] == "copy":
                targets.append((f"{platform} export", REPO_ROOT / spec["target"]))
    for label, path in targets:
        if has_link_ancestor(path):
            print(f"DRIFT      {label}: {path} is or is under a symbolic link or junction (replace with a real directory)")
            drift_found = True
            continue
        if path.exists() and not path.is_dir():
            print(f"ERROR      {label}: {path} exists and is not a directory")
            drift_found = True
            continue
        if not path.is_dir():
            print(f"MISSING    {label}: {path} (optional; run install or export to create it)")
            continue
        try:
            present = {
                p.name for p in path.iterdir() if p.is_dir() and not p.name.startswith(".")
            }
        except OSError as exc:
            print(f"ERROR      {label}: {path}: {exc}")
            drift_found = True
            continue
        missing = sorted(expected - present)
        extra = sorted(present - expected)
        # Presence alone is not health: a copied skill whose bytes differ
        # from the canonical source is drift and must be refreshed.
        drifted: list[str] = []
        for name in sorted(expected & present):
            src = canonical_dirs[name]
            if not src.is_dir():
                continue
            try:
                identical = _trees_identical(src, path / name)
            except OSError:
                identical = False
            if not identical:
                drifted.append(name)
        if drifted or missing:
            # A present-but-incomplete copy is not healthy: only a wholly
            # missing optional folder (MISSING above) exits 0.
            drift_found = True
        if missing:
            line = f"INCOMPLETE {label}: {path} missing: {', '.join(missing)}"
            if drifted:
                line += f"; differs from canonical: {', '.join(drifted)}"
            print(line)
        elif drifted:
            print(
                f"DRIFT      {label}: {path} differs from canonical: {', '.join(drifted)}"
                " (run install/export with --force to refresh)"
            )
        elif extra:
            print(f"PARTIAL    {label}: {path} ({len(expected)} skills; other folders: {', '.join(extra)})")
        else:
            print(f"OK         {label}: {path} ({len(expected)} skills)")
    return 1 if (errors or drift_found) else 0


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
    if args.output is not None:
        out_dir = _user_path(args.output)
        if out_dir is None:
            print("error: --output must not be empty", file=sys.stderr)
            return 2
    else:
        out_dir = DIST_DIR
    try:
        zip_path = build_zip(by_name[args.skill]["dir"], out_dir, force=args.force)
    except (ValidationError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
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

    p_install = sub.add_parser("install", help="copy canonical skills to ~/.agents/skills/ for all projects")
    p_install.add_argument("--target", help="override the destination directory (default: ~/.agents/skills)")
    p_install.add_argument("--force", action="store_true", help="overwrite existing differing skills")
    p_install.set_defaults(func=cmd_install)

    p_doctor = sub.add_parser("doctor", help="check canonical skills and local install/export copies")
    p_doctor.add_argument("--target", help="check a custom install directory instead of ~/.agents/skills")
    p_doctor.set_defaults(func=cmd_doctor)

    p_pkg = sub.add_parser("package", help="build a ZIP package for one skill")
    p_pkg.add_argument("--skill", required=True, help="skill directory name, e.g. naab-security")
    p_pkg.add_argument("--output", help="output directory (default: dist/)")
    p_pkg.add_argument("--force", action="store_true", help="overwrite an existing differing ZIP")
    p_pkg.set_defaults(func=cmd_package)
    return parser


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValidationError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
