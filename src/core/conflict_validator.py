"""Pre-flight validation for rename batches (collisions, NTFS rules, MAX_PATH, disk state)."""

from __future__ import annotations

from collections import Counter
import os

from src.models.rename_transaction import (
    BLOCKING_CONFLICTS,
    ConflictType,
    FilePreviewItem,
)
from src.utils.path_sanitizer import is_reserved_windows_name, validate_filename


def _norm_key(path_str: str) -> str:
    """Normalize a path for case-insensitive Windows equality comparisons."""
    return os.path.normpath(path_str).lower()


def validate_preview_batch(
    items: list[FilePreviewItem],
    max_path_len: int = 255,
) -> list[FilePreviewItem]:
    """Validate every FilePreviewItem in a batch and annotate conflict metadata in-place."""
    # Pre-compute normalized target counts (case-insensitive) for intra-batch collision checks.
    target_counts: Counter[str] = Counter(
        _norm_key(item.target_path)
        for item in items
        if item.conflict != ConflictType.REGEX_ERROR
    )

    # Paths that are actively vacated during two-phase atomic rename (safe for swap / case-only renames).
    vacated_sources: set[str] = {
        _norm_key(item.source_path)
        for item in items
        if item.conflict != ConflictType.REGEX_ERROR
        and item.original_name != item.proposed_name
    }

    for item in items:
        if item.conflict == ConflictType.REGEX_ERROR:
            item.is_changed = False
            continue

        norm_target = _norm_key(item.target_path)

        # 1. Check for intra-batch collisions first if multiple items map to the same target.
        if target_counts[norm_target] > 1:
            item.conflict = ConflictType.COLLISION
            item.conflict_message = (
                f"Intra-batch collision: multiple files resolve to '{item.proposed_name}'."
            )
            item.is_changed = item.original_name != item.proposed_name
            continue

        # 2. Unchanged filename.
        if item.original_name == item.proposed_name:
            item.conflict = ConflictType.UNCHANGED
            item.conflict_message = ""
            item.is_changed = False
            continue

        # 3. Windows filename legality & reserved device names.
        is_valid, reason = validate_filename(item.proposed_name)
        if not is_valid:
            if is_reserved_windows_name(item.proposed_name):
                item.conflict = ConflictType.RESERVED_NAME
            else:
                item.conflict = ConflictType.ILLEGAL_CHAR
            item.conflict_message = reason or "Invalid filename."
            item.is_changed = True
            continue

        # 4. Windows MAX_PATH threshold check.
        if len(item.target_path) > max_path_len:
            item.conflict = ConflictType.PATH_TOO_LONG
            item.conflict_message = (
                f"Target path length ({len(item.target_path)}) exceeds limit ({max_path_len})."
            )
            item.is_changed = True
            continue

        # 5. Existing file on disk (outside of files being vacated in this same atomic batch).
        if os.path.exists(item.target_path) and norm_target not in vacated_sources:
            item.conflict = ConflictType.TARGET_EXISTS
            item.conflict_message = (
                f"Target file already exists on disk: '{item.proposed_name}'."
            )
            item.is_changed = True
            continue

        # 6. Clear for safe two-phase atomic rename.
        item.conflict = ConflictType.NONE
        item.conflict_message = ""
        item.is_changed = True

    return items


def has_blocking_conflicts(items: list[FilePreviewItem]) -> bool:
    """Return True if any preview item has a blocking conflict."""
    return any(item.conflict in BLOCKING_CONFLICTS for item in items)
