"""Windows-safe filename validation and sanitization utilities."""

from __future__ import annotations

import re
from typing import Optional

ILLEGAL_FILENAME_CHARS: str = '<>:"/\\|?*'
ILLEGAL_CHARS_PATTERN: re.Pattern[str] = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)


def is_reserved_windows_name(filename: str) -> bool:
    """Return True if the filename stem matches a Windows reserved device name."""
    stripped = filename.strip()
    if not stripped:
        return False
    # Windows treats "CON.txt" and "CON.foo.bar" as reserved based on the first stem.
    first_part = stripped.split(".", 1)[0].rstrip(" ").upper()
    return first_part in WINDOWS_RESERVED_NAMES


def validate_filename(filename: str) -> tuple[bool, Optional[str]]:
    """Validate a single filename (not a full path) against Windows NTFS rules.

    Returns:
        ``(True, None)`` when valid; otherwise ``(False, reason_message)``.
    """
    if not filename or not filename.strip():
        return False, "Filename cannot be empty or whitespace-only."

    if filename in (".", ".."):
        return False, f"Filename '{filename}' is a reserved directory reference."

    if filename[-1] in (" ", "."):
        return False, "Windows filenames cannot end with a trailing space or period."

    bad_chars = sorted(set(ILLEGAL_CHARS_PATTERN.findall(filename)))
    if bad_chars:
        rendered = ", ".join(repr(ch) for ch in bad_chars)
        return False, f"Contains illegal Windows filename character(s): {rendered}"

    if is_reserved_windows_name(filename):
        stem = filename.split(".", 1)[0].upper()
        return False, f"'{stem}' is a Windows reserved device name."

    return True, None


def sanitize_filename(filename: str, replacement: str = "_") -> str:
    """Sanitize a filename by replacing illegal characters and fixing trailing dots/spaces."""
    if not filename:
        return "untitled"

    safe_rep = ILLEGAL_CHARS_PATTERN.sub("_", replacement)
    cleaned = ILLEGAL_CHARS_PATTERN.sub(safe_rep, filename)
    cleaned = cleaned.rstrip(" .")

    if not cleaned or cleaned in (".", ".."):
        cleaned = "untitled"

    if is_reserved_windows_name(cleaned):
        cleaned = f"_{cleaned}"

    return cleaned
