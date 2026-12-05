"""Unit tests for pre-flight collision, NTFS legality, MAX_PATH, and disk conflict validation."""

from __future__ import annotations

from pathlib import Path

from src.core.conflict_validator import has_blocking_conflicts, validate_preview_batch
from src.models.rename_transaction import ConflictType, FilePreviewItem


def _make_item(directory: Path, orig: str, proposed: str) -> FilePreviewItem:
    return FilePreviewItem(
        source_path=str(directory / orig),
        parent_dir=str(directory),
        original_name=orig,
        proposed_name=proposed,
        target_path=str(directory / proposed),
    )


def test_case_insensitive_intra_batch_collision(tmp_path: Path) -> None:
    (tmp_path / "file1.txt").write_text("1", encoding="utf-8")
    (tmp_path / "file2.txt").write_text("2", encoding="utf-8")

    items = [
        _make_item(tmp_path, "file1.txt", "report.txt"),
        _make_item(tmp_path, "file2.txt", "REPORT.TXT"),
    ]
    validate_preview_batch(items)

    assert has_blocking_conflicts(items) is True
    assert all(item.conflict == ConflictType.COLLISION for item in items)


def test_illegal_characters_and_trailing_dot(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("1", encoding="utf-8")
    (tmp_path / "b.txt").write_text("2", encoding="utf-8")

    items = [
        _make_item(tmp_path, "a.txt", "bad:name?.txt"),
        _make_item(tmp_path, "b.txt", "trailing_dot."),
    ]
    validate_preview_batch(items)

    assert has_blocking_conflicts(items) is True
    assert items[0].conflict == ConflictType.ILLEGAL_CHAR
    assert items[1].conflict == ConflictType.ILLEGAL_CHAR


def test_windows_reserved_device_names(tmp_path: Path) -> None:
    (tmp_path / "doc.txt").write_text("1", encoding="utf-8")
    (tmp_path / "log.txt").write_text("2", encoding="utf-8")

    items = [
        _make_item(tmp_path, "doc.txt", "CON.txt"),
        _make_item(tmp_path, "log.txt", "LPT1.log"),
    ]
    validate_preview_batch(items)

    assert has_blocking_conflicts(items) is True
    assert items[0].conflict == ConflictType.RESERVED_NAME
    assert items[1].conflict == ConflictType.RESERVED_NAME


def test_max_path_length_threshold(tmp_path: Path) -> None:
    (tmp_path / "short.txt").write_text("1", encoding="utf-8")
    long_name = "x" * 240 + ".txt"

    items = [_make_item(tmp_path, "short.txt", long_name)]
    validate_preview_batch(items, max_path_len=255)

    assert has_blocking_conflicts(items) is True
    assert items[0].conflict == ConflictType.PATH_TOO_LONG


def test_existing_disk_file_blocks_overwrite(tmp_path: Path) -> None:
    (tmp_path / "src.txt").write_text("src", encoding="utf-8")
    (tmp_path / "existing.txt").write_text("keep-me", encoding="utf-8")

    items = [_make_item(tmp_path, "src.txt", "existing.txt")]
    validate_preview_batch(items)

    assert has_blocking_conflicts(items) is True
    assert items[0].conflict == ConflictType.TARGET_EXISTS


def test_circular_swap_and_case_only_rename_are_valid(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("A", encoding="utf-8")
    (tmp_path / "b.txt").write_text("B", encoding="utf-8")
    (tmp_path / "c.txt").write_text("C", encoding="utf-8")

    items = [
        _make_item(tmp_path, "a.txt", "b.txt"),
        _make_item(tmp_path, "b.txt", "a.txt"),
        _make_item(tmp_path, "c.txt", "C.txt"),
    ]
    validate_preview_batch(items)

    assert has_blocking_conflicts(items) is False
    assert all(item.conflict == ConflictType.NONE for item in items)
    assert all(item.is_changed is True for item in items)


def test_unchanged_item_is_not_blocking(tmp_path: Path) -> None:
    (tmp_path / "same.txt").write_text("S", encoding="utf-8")

    items = [_make_item(tmp_path, "same.txt", "same.txt")]
    validate_preview_batch(items)

    assert has_blocking_conflicts(items) is False
    assert items[0].conflict == ConflictType.UNCHANGED
    assert items[0].is_changed is False
