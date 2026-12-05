"""Real-time Before/After diff preview tree with KPI strip and conflict highlighting."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import ttk
from typing import Callable

from src.gui.styles import (
    COLOR_EMERALD_BG,
    COLOR_EMERALD_TEXT,
    COLOR_RED_BG,
    COLOR_RED_TEXT,
    COLOR_UNCHANGED_BG,
    COLOR_UNCHANGED_TEXT,
)
from src.models.rename_transaction import ConflictType, FilePreviewItem


class PreviewTreePanel(ttk.Frame):
    """Live Before/After Treeview with KPI counts, changed-only filter, and conflict tags."""

    def __init__(
        self,
        parent: tk.Misc,
        on_remove_files: Callable[[list[str]], None],
    ) -> None:
        super().__init__(parent, padding=(6, 6))
        self._on_remove_files = on_remove_files
        self._items: list[FilePreviewItem] = []
        self._iid_to_path: dict[str, str] = {}

        self._build_kpi_bar()
        self._build_treeview()

    def _build_kpi_bar(self) -> None:
        bar = ttk.Frame(self, style="Card.TFrame", padding=(8, 6))
        bar.pack(fill=tk.X, pady=(0, 6))

        self._kpi_var = tk.StringVar(value="Total: 0  |  Changed: 0  |  Conflicts: 0")
        ttk.Label(bar, textvariable=self._kpi_var, style="Kpi.TLabel").pack(side=tk.LEFT)

        right = ttk.Frame(bar, style="Card.TFrame")
        right.pack(side=tk.RIGHT)

        self.show_changed_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            right,
            text="Show Changed Only",
            variable=self.show_changed_only_var,
            style="Card.TCheckbutton",
            command=self._render_rows,
        ).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(
            right,
            text="Remove Selected (Del)",
            command=self._handle_delete_selected,
        ).pack(side=tk.LEFT)

    def _build_treeview(self) -> None:
        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=tk.BOTH, expand=True)

        columns = ("status", "original", "proposed", "parent", "details")
        self.tree = ttk.Treeview(
            container,
            columns=columns,
            show="headings",
            selectmode="extended",
        )
        self.tree.heading("status", text="Status", anchor=tk.W)
        self.tree.heading("original", text="Original Filename", anchor=tk.W)
        self.tree.heading("proposed", text="Proposed New Filename", anchor=tk.W)
        self.tree.heading("parent", text="Parent Folder", anchor=tk.W)
        self.tree.heading("details", text="Details", anchor=tk.W)

        self.tree.column("status", width=135, minwidth=110, stretch=False)
        self.tree.column("original", width=240, minwidth=140, stretch=True)
        self.tree.column("proposed", width=260, minwidth=150, stretch=True)
        self.tree.column("parent", width=140, minwidth=100, stretch=False)
        self.tree.column("details", width=260, minwidth=120, stretch=True)

        self.tree.tag_configure(
            "CHANGED", background=COLOR_EMERALD_BG, foreground=COLOR_EMERALD_TEXT
        )
        self.tree.tag_configure(
            "UNCHANGED", background=COLOR_UNCHANGED_BG, foreground=COLOR_UNCHANGED_TEXT
        )
        self.tree.tag_configure(
            "CONFLICT", background=COLOR_RED_BG, foreground=COLOR_RED_TEXT
        )

        y_scroll = ttk.Scrollbar(container, orient=tk.VERTICAL, command=self.tree.yview)
        x_scroll = ttk.Scrollbar(container, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.tree.bind("<Delete>", lambda _e: self._handle_delete_selected())

    def set_items(self, items: list[FilePreviewItem]) -> None:
        """Update the preview items, refresh KPI counters, and re-render rows."""
        self._items = list(items)
        total = len(self._items)
        changed = sum(
            1
            for item in self._items
            if item.is_changed and item.conflict == ConflictType.NONE
        )
        conflicts = sum(1 for item in self._items if item.is_blocking)
        self._kpi_var.set(
            f"Total: {total}  |  Changed: {changed}  |  Conflicts: {conflicts}"
        )
        self._render_rows()

    def _render_rows(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self._iid_to_path.clear()
        only_changed = self.show_changed_only_var.get()

        for idx, item in enumerate(self._items):
            if only_changed and item.conflict == ConflictType.UNCHANGED:
                continue

            if item.is_blocking:
                tag = "CONFLICT"
                status_text = f"❌ {item.conflict.value}"
            elif item.is_changed and item.conflict == ConflictType.NONE:
                tag = "CHANGED"
                status_text = "✅ READY"
            else:
                tag = "UNCHANGED"
                status_text = "— UNCHANGED"

            parent_name = Path(item.parent_dir).name or item.parent_dir
            iid = f"row_{idx}"
            self.tree.insert(
                "",
                tk.END,
                iid=iid,
                values=(
                    status_text,
                    item.original_name,
                    item.proposed_name,
                    parent_name,
                    item.conflict_message or ("Ready to rename" if tag == "CHANGED" else ""),
                ),
                tags=(tag,),
            )
            self._iid_to_path[iid] = item.source_path

    def _handle_delete_selected(self) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        paths = [
            self._iid_to_path[iid]
            for iid in selected
            if iid in self._iid_to_path
        ]
        if paths:
            self._on_remove_files(paths)
