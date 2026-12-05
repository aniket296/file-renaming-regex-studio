"""Unit tests for two-phase atomic rename execution, persistent undo journal, and preset store."""

from __future__ import annotations

from pathlib import Path
import pytest

from src.core.conflict_validator import validate_preview_batch
from src.core.preset_store import PresetStore
from src.core.rule_engine import evaluate_pipeline
from src.core.transaction_manager import TransactionManager
from src.models.rename_rule import CaseMode, RenameRule, RulePreset, RuleType
from src.models.rename_transaction import FilePreviewItem


def test_standard_batch_rename_persist_and_undo(tmp_path: Path) -> None:
    f1 = tmp_path / "Draft File 1.txt"
    f2 = tmp_path / "Draft File 2.txt"
    f1.write_text("content-one", encoding="utf-8")
    f2.write_text("content-two", encoding="utf-8")

    journal = tmp_path / "journal.json"
    manager = TransactionManager(journal_path=journal)

    rules = [
        RenameRule(rule_type=RuleType.CASE_TRANSFORM, case_mode=CaseMode.SNAKE_CASE),
        RenameRule(rule_type=RuleType.PREFIX_SUFFIX, prefix="final_"),
    ]
    items, err = evaluate_pipeline([str(f1), str(f2)], rules)
    assert err is None
    validate_preview_batch(items)

    tx = manager.execute_batch(items, description="Snake-case & prefix")
    assert len(tx.operations) == 2

    t1 = tmp_path / "final_draft_file_1.txt"
    t2 = tmp_path / "final_draft_file_2.txt"
    assert t1.exists() and t1.read_text(encoding="utf-8") == "content-one"
    assert t2.exists() and t2.read_text(encoding="utf-8") == "content-two"
    assert not f1.exists() and not f2.exists()

    # Reload from persisted JSON journal using a brand-new manager instance
    reloaded = TransactionManager(journal_path=journal)
    latest = reloaded.get_latest_undoable()
    assert latest is not None
    assert latest.transaction_id == tx.transaction_id

    restored_count = reloaded.undo_transaction(tx.transaction_id)
    assert restored_count == 2
    assert f1.exists() and f1.read_text(encoding="utf-8") == "content-one"
    assert f2.exists() and f2.read_text(encoding="utf-8") == "content-two"
    assert not t1.exists() and not t2.exists()
    assert reloaded.get_latest_undoable() is None


def test_circular_swap_rename_and_undo(tmp_path: Path) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("FILE_A_BODY", encoding="utf-8")
    b.write_text("FILE_B_BODY", encoding="utf-8")

    journal = tmp_path / "swap_journal.json"
    manager = TransactionManager(journal_path=journal)

    items = validate_preview_batch(
        [
            FilePreviewItem(str(a), str(tmp_path), "a.txt", "b.txt", str(b)),
            FilePreviewItem(str(b), str(tmp_path), "b.txt", "a.txt", str(a)),
        ]
    )

    tx = manager.execute_batch(items, description="Circular swap")
    assert a.read_text(encoding="utf-8") == "FILE_B_BODY"
    assert b.read_text(encoding="utf-8") == "FILE_A_BODY"

    restored = manager.undo_transaction(tx.transaction_id)
    assert restored == 2
    assert a.read_text(encoding="utf-8") == "FILE_A_BODY"
    assert b.read_text(encoding="utf-8") == "FILE_B_BODY"


def test_execute_refuses_blocking_conflicts(
    tmp_path: Path, isolated_tx_manager: TransactionManager
) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("1", encoding="utf-8")
    b.write_text("2", encoding="utf-8")

    items = validate_preview_batch(
        [
            FilePreviewItem(str(a), str(tmp_path), "a.txt", "dup.txt", str(tmp_path / "dup.txt")),
            FilePreviewItem(str(b), str(tmp_path), "b.txt", "dup.txt", str(tmp_path / "dup.txt")),
        ]
    )
    with pytest.raises(ValueError, match="blocking conflicts"):
        isolated_tx_manager.execute_batch(items, description="Should fail")

    assert a.exists() and b.exists()


def test_double_undo_raises_value_error(
    tmp_path: Path, isolated_tx_manager: TransactionManager
) -> None:
    a = tmp_path / "old.txt"
    a.write_text("hello", encoding="utf-8")
    b = tmp_path / "new.txt"

    items = validate_preview_batch(
        [FilePreviewItem(str(a), str(tmp_path), "old.txt", "new.txt", str(b))]
    )
    tx = isolated_tx_manager.execute_batch(items, description="Single rename")
    assert isolated_tx_manager.undo_transaction(tx.transaction_id) == 1

    with pytest.raises(ValueError, match="already been undone"):
        isolated_tx_manager.undo_transaction(tx.transaction_id)


def test_preset_store_seeding_and_crud(isolated_preset_store: PresetStore) -> None:
    seeded = isolated_preset_store.load_presets()
    names = {p.name for p in seeded}
    assert "Clean Snake-Case Filenames" in names
    assert "Photo EXIF Date Organizer" in names
    assert "Strip Brackets & Auto-Number" in names

    custom = RulePreset(
        name="My Custom Preset",
        description="Test preset",
        rules=[RenameRule(rule_type=RuleType.AUTO_NUMBER, start_number=5)],
    )
    isolated_preset_store.save_preset(custom)
    reloaded = isolated_preset_store.load_presets()
    assert any(p.name == "My Custom Preset" for p in reloaded)

    assert isolated_preset_store.delete_preset("My Custom Preset") is True
    assert isolated_preset_store.delete_preset("NonExistent") is False
