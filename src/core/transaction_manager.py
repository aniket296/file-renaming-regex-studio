"""Two-phase atomic file rename executor and persistent JSON undo journal."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Optional
import uuid

from src.core.conflict_validator import has_blocking_conflicts
from src.models.rename_transaction import (
    ConflictType,
    FilePreviewItem,
    RenameOperation,
    RenameTransaction,
)
from src.utils.config import load_config


class TransactionManager:
    """Executes safe two-phase atomic rename batches and persists rollback history."""

    def __init__(
        self,
        journal_path: str | Path | None = None,
        max_history: int = 100,
    ) -> None:
        if journal_path is not None:
            self.journal_path = Path(journal_path)
        else:
            self.journal_path = load_config().transactions_path
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_history = max(1, int(max_history))

    def _load_journal(self) -> list[RenameTransaction]:
        if not self.journal_path.exists():
            return []
        try:
            raw = json.loads(self.journal_path.read_text(encoding="utf-8"))
            entries = raw.get("transactions", []) if isinstance(raw, dict) else []
            return [RenameTransaction.from_dict(item) for item in entries]
        except (OSError, ValueError, KeyError, TypeError):
            return []

    def _save_journal(self, transactions: list[RenameTransaction]) -> None:
        trimmed = transactions[-self.max_history :]
        payload = {"transactions": [tx.to_dict() for tx in trimmed]}
        tmp_journal = self.journal_path.with_suffix(".json.tmp")
        tmp_journal.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(tmp_journal, self.journal_path)

    @staticmethod
    def _two_phase_rename(pairs: list[tuple[str, str]]) -> None:
        """Execute a two-phase atomic rename across ``(source, target)`` pairs.

        Phase 1 stages every source to a unique sibling temp filename so circular
        or case-only swaps (e.g., ``a.txt <-> b.txt``) never collide.
        Phase 2 commits every staged temp file to its final target path.
        Any OS error mid-flight rolls back all prior moves immediately.
        """
        staged: list[tuple[str, str, str]] = []  # (orig_src, tmp_path, final_dst)

        # Phase 1: Stage to sibling temp files
        try:
            for src, dst in pairs:
                src_path = Path(src)
                if not src_path.exists():
                    raise FileNotFoundError(f"Source file not found: {src}")
                tmp_path = str(src_path.parent / f".__ren_tmp_{uuid.uuid4().hex}")
                os.rename(src, tmp_path)
                staged.append((src, tmp_path, dst))
        except OSError:
            # Roll back Phase 1 in reverse order
            for orig_src, tmp_path, _ in reversed(staged):
                if os.path.exists(tmp_path):
                    os.rename(tmp_path, orig_src)
            raise

        # Phase 2: Commit staged temp files to final targets
        committed: list[tuple[str, str]] = []  # (orig_src, final_dst)
        try:
            for idx, (orig_src, tmp_path, final_dst) in enumerate(staged):
                os.rename(tmp_path, final_dst)
                committed.append((orig_src, final_dst))
        except OSError:
            # Roll back already-committed files to temp, then restore all staged to orig_src
            rollback_temps: list[tuple[str, str]] = []
            for orig_src, final_dst in reversed(committed):
                if os.path.exists(final_dst):
                    rb_tmp = str(Path(final_dst).parent / f".__ren_rb_{uuid.uuid4().hex}")
                    os.rename(final_dst, rb_tmp)
                    rollback_temps.append((orig_src, rb_tmp))
            for orig_src, tmp_path, _ in reversed(staged[len(committed) :]):
                if os.path.exists(tmp_path):
                    os.rename(tmp_path, orig_src)
            for orig_src, rb_tmp in rollback_temps:
                if os.path.exists(rb_tmp):
                    os.rename(rb_tmp, orig_src)
            raise

    def execute_batch(
        self,
        items: list[FilePreviewItem],
        description: str = "Batch Rename",
    ) -> RenameTransaction:
        """Validate and atomically execute all eligible renames in a preview batch."""
        if has_blocking_conflicts(items):
            raise ValueError(
                "Cannot execute batch: one or more blocking conflicts exist."
            )

        eligible = [
            item
            for item in items
            if item.is_changed and item.conflict == ConflictType.NONE
        ]
        if not eligible:
            raise ValueError("No changed files to rename in this batch.")

        pairs = [(item.source_path, item.target_path) for item in eligible]
        self._two_phase_rename(pairs)

        transaction = RenameTransaction(
            transaction_id=uuid.uuid4().hex[:12],
            timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            description=description,
            operations=[
                RenameOperation(original_path=src, new_path=dst)
                for src, dst in pairs
            ],
            is_undone=False,
        )

        transactions = self._load_journal()
        transactions.append(transaction)
        self._save_journal(transactions)
        return transaction

    def undo_transaction(self, transaction_id: str) -> int:
        """Roll back an active transaction using a reverse two-phase atomic rename."""
        transactions = self._load_journal()
        target_tx: Optional[RenameTransaction] = None
        for tx in transactions:
            if tx.transaction_id == transaction_id:
                target_tx = tx
                break

        if target_tx is None:
            raise ValueError(f"Transaction '{transaction_id}' not found in journal.")
        if target_tx.is_undone:
            raise ValueError(f"Transaction '{transaction_id}' has already been undone.")

        reverse_pairs = [
            (op.new_path, op.original_path) for op in reversed(target_tx.operations)
        ]
        self._two_phase_rename(reverse_pairs)

        target_tx.is_undone = True
        self._save_journal(transactions)
        return len(reverse_pairs)

    def get_transactions(self) -> list[RenameTransaction]:
        """Return all persisted transactions ordered oldest to newest."""
        return self._load_journal()

    def get_latest_undoable(self) -> Optional[RenameTransaction]:
        """Return the most recent active (non-undone) transaction, or None."""
        for tx in reversed(self._load_journal()):
            if not tx.is_undone:
                return tx
        return None
