# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""NaaB Skills modular evaluation, routing, and benchmarking engine.

Uses only the Python standard library (Python 3.9+).
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERSION_FILE = REPO_ROOT / "VERSION"

_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


def read_version(version_file: Path = VERSION_FILE) -> str:
    """Return the single authoritative repository version string."""
    ver = version_file.read_text(encoding="utf-8").strip()
    if not _SEMVER_RE.match(ver):
        raise ValueError(f"invalid version string in {version_file}: {ver!r}")
    return ver


__all__ = ["REPO_ROOT", "VERSION_FILE", "read_version"]
