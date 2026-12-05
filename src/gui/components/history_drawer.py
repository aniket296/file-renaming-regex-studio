"""Transaction history & persistent rollback drawer panel."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from src.gui.styles import (
    COLOR_EMERALD_BG,
    COLOR_EMERALD_TEXT,
    COLOR_UNCHANGED_BG,
    COLOR_UNCHANGED_TEXT,
)
from src.models.rename_transaction import RenameTransaction


class HistoryDrawerPanel(ttk.Frame):
    """Displays persisted RenameTransactions, operation mappings, and rollback controls."""

    def __init__(
        self,
        parent: tk.Misc,
        on_rollback: Callable[[str], None],
    ) -> None:
        super().__init__(parent, padding=(6, 6))
        self._on_rollback = on_rollback
        self._transactions: dict[str, RenameTransaction] = {}
        self._selected_tx_id: Optional[str] = None

        self._build_header()
        self._build_split_tables()

    def _build_header(self) -> None:
        bar = ttk.Frame(self, style="Card.TFrame", padding=(8, 6))
        bar.pack(fill=tk.X, pady=(0, 6))

        self._summary_var = tk.StringVar(value="Persisted Transactions: 0")
        ttk.Label(bar, textvariable=self._summary_var, style="Kpi.TLabel").pack(side=tk.LEFT)

        self.rollback_button = ttk.Button(
            bar,
            text="↩ Rollback Selected Transaction",
            style="Danger.TButton",
            command=self._handle_rollback_click,
            state="disabled",
        )
        self.rollback_button.pack(side=tk.RIGHT)

    def _build_split_tables(self) -> None:
        pane = ttk.PanedWindow(self, orient=tk.VERTICAL)
        pane.pack(fill=tk.BOTH, expand=True)

        # Upper table: Transactions
        tx_frame = ttk.LabelFrame(pane, text="Batch History (Newest First)", padding=(6, 6))
        tx_cols = ("timestamp", "description", "count", "state")
        self.tx_tree = ttk.Treeview(
            tx_frame,
            columns=tx_cols,
            show="headings",
            selectmode="browse",
            height=9,
        )
        self.tx_tree.heading("timestamp", text="Timestamp (UTC)", anchor=tk.W)
        self.tx_tree.heading("description", text="Description", anchor=tk.W)
        self.tx_tree.heading("count", text="Files Renamed", anchor=tk.CENTER)
        self.tx_tree.heading("state", text="State", anchor=tk.CENTER)

        self.tx_tree.column("timestamp", width=180, minwidth=150, stretch=False)
        self.tx_tree.column("description", width=360, minwidth=180, stretch=True)
        self.tx_tree.column("count", width=110, minwidth=90, stretch=False, anchor=tk.CENTER)
        self.tx_tree.column("state", width=110, minwidth=90, stretch=False, anchor=tk.CENTER)

        self.tx_tree.tag_configure(
            "ACTIVE", background=COLOR_EMERALD_BG, foreground=COLOR_EMERALD_TEXT
        )
        self.tx_tree.tag_configure(
            "UNDONE", background=COLOR_UNCHANGED_BG, foreground=COLOR_UNCHANGED_TEXT
        )

        tx_scroll = ttk.Scrollbar(tx_frame, orient=tk.VERTICAL, command=self.tx_tree.yview)
        self.tx_tree.configure(yscrollcommand=tx_scroll.set)
        self.tx_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tx_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tx_tree.bind("<<TreeviewSelect>>", self._handle_select_tx)

        # Lower table: Selected Transaction Operations
        op_frame = ttk.LabelFrame(
            pane, text="Selected Transaction File Mappings (Original → New)", padding=(6, 6)
        )
        op_cols = ("original", "new", "folder")
        self.op_tree = ttk.Treeview(
            op_frame,
            columns=op_cols,
            show="headings",
            selectmode="browse",
            height=8,
        )
        self.op_tree.heading("original", text="Original Filename", anchor=tk.W)
        self.op_tree.heading("new", text="New Filename", anchor=tk.W)
        self.op_tree.heading("folder", text="Directory", anchor=tk.W)

        self.op_tree.column("original", width=260, minwidth=140, stretch=True)
        self.op_tree.column("new", width=260, minwidth=140, stretch=True)
        self.op_tree.column("folder", width=280, minwidth=140, stretch=True)

        op_scroll = ttk.Scrollbar(op_frame, orient=tk.VERTICAL, command=self.op_tree.yview)
        self.op_tree.configure(yscrollcommand=op_scroll.set)
        self.op_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        op_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        pane.add(tx_frame, weight=1)
        pane.add(op_frame, weight=1)

    def set_transactions(self, transactions: list[RenameTransaction]) -> None:
        """Populate the transaction table (newest first) and clear detail selection."""
        self.tx_tree.delete(*self.tx_tree.get_children())
        self.op_tree.delete(*self.op_tree.get_children())
        self._transactions.clear()
        self._selected_tx_id = None
        self.rollback_button.configure(state="disabled")

        active_count = sum(1 for tx in transactions if not tx.is_undone)
        self._summary_var.set(
            f"Persisted Transactions: {len(transactions)}  |  Active (Undoable): {active_count}"
        )

        for tx in reversed(transactions):
            self._transactions[tx.transaction_id] = tx
            state_label = "UNDONE" if tx.is_undone else "ACTIVE"
            self.tx_tree.insert(
                "",
                tk.END,
                iid=tx.transaction_id,
                values=(
                    tx.timestamp,
                    tx.description,
                    len(tx.operations),
                    state_label,
                ),
                tags=(state_label,),
            )

    def _handle_select_tx(self, _event: tk.Event[tk.Misc]) -> None:
        selection = self.tx_tree.selection()
        if not selection:
            self._selected_tx_id = None
            self.rollback_button.configure(state="disabled")
            return

        tx_id = selection[0]
        self._selected_tx_id = tx_id
        tx = self._transactions.get(tx_id)
        self.op_tree.delete(*self.op_tree.get_children())

        if tx is None:
            self.rollback_button.configure(state="disabled")
            return

        for op in tx.operations:
            orig_p = Path(op.original_path)
            new_p = Path(op.new_path)
            self.op_tree.insert(
                "",
                tk.END,
                values=(orig_p.name, new_p.name, str(orig_p.parent)),
            )

        self.rollback_button.configure(
            state="disabled" if tx.is_undone else "normal"
        )

    def _handle_rollback_click(self) -> None:
        if not self._selected_tx_id:
            return
        tx = self._transactions.get(self._selected_tx_id)
        if tx is not None and not tx.is_undone:
            self._on_rollback(tx.transaction_id)
