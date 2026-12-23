# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""NaaB Skills modular evaluation, routing, and benchmarking engine.

Uses only the Python standard library (Python 3.9+).
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERSION_FILE = REPO_ROOT / "VERSION"


def read_version(version_file: Path = VERSION_FILE) -> str:
    """Return the single authoritative repository version string."""
    return version_file.read_text(encoding="utf-8").strip()


__all__ = ["REPO_ROOT", "VERSION_FILE", "read_version"]
