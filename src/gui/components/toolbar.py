"""Top studio action toolbar for file ingestion, presets, execution, and undo."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable


class StudioToolbar(ttk.Frame):
    """Dark-slate top action bar housing Files, Presets, and Execute/Safety controls."""

    def __init__(
        self,
        parent: tk.Misc,
        on_add_files: Callable[[], None],
        on_add_folder: Callable[[], None],
        on_load_demo: Callable[[], None],
        on_clear_files: Callable[[], None],
        on_select_preset: Callable[[str], None],
        on_save_preset: Callable[[], None],
        on_undo_last: Callable[[], None],
        on_execute_rename: Callable[[], None],
    ) -> None:
        super().__init__(parent, style="Header.TFrame", padding=(12, 8))
        self._on_select_preset = on_select_preset

        # Brand Header Row
        brand_row = ttk.Frame(self, style="Header.TFrame")
        brand_row.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(
            brand_row,
            text="⚡ Cross-Platform File Renaming & Regex Studio",
            style="HeaderTitle.TLabel",
        ).pack(side=tk.LEFT)

        ttk.Label(
            brand_row,
            text="Two-Phase Atomic Renames • Live Regex Preview • Persistent Undo Stack",
            style="HeaderSub.TLabel",
        ).pack(side=tk.RIGHT)

        # Action Controls Row
        controls_row = ttk.Frame(self, style="Header.TFrame")
        controls_row.pack(fill=tk.X)

        # Group 1: Files
        files_group = ttk.Frame(controls_row, style="Header.TFrame")
        files_group.pack(side=tk.LEFT, padx=(0, 14))

        ttk.Button(
            files_group, text="+ Add Files...", command=on_add_files
        ).pack(side=tk.LEFT, padx=(0, 4))

        ttk.Button(
            files_group, text="+ Add Folder...", command=on_add_folder
        ).pack(side=tk.LEFT, padx=(0, 4))

        self.recursive_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            files_group,
            text="Recursive",
            variable=self.recursive_var,
            style="Header.TCheckbutton",
        ).pack(side=tk.LEFT, padx=(4, 8))

        ttk.Button(
            files_group, text="+ Load Demo Files", command=on_load_demo
        ).pack(side=tk.LEFT, padx=(0, 4))

        ttk.Button(
            files_group, text="Clear List", command=on_clear_files
        ).pack(side=tk.LEFT)

        # Group 2: Presets
        presets_group = ttk.Frame(controls_row, style="Header.TFrame")
        presets_group.pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(
            presets_group, text="Preset:", style="HeaderSub.TLabel"
        ).pack(side=tk.LEFT, padx=(0, 4))

        self.preset_var = tk.StringVar(value="")
        self.preset_combo = ttk.Combobox(
            presets_group,
            textvariable=self.preset_var,
            state="readonly",
            width=26,
        )
        self.preset_combo.pack(side=tk.LEFT, padx=(0, 4))
        self.preset_combo.bind("<<ComboboxSelected>>", self._handle_preset_selected)

        ttk.Button(
            presets_group, text="Save Preset...", command=on_save_preset
        ).pack(side=tk.LEFT)

        # Group 3: Execute & Safety (right-aligned)
        exec_group = ttk.Frame(controls_row, style="Header.TFrame")
        exec_group.pack(side=tk.RIGHT)

        self.undo_button = ttk.Button(
            exec_group,
            text="↩ Undo Last Batch",
            command=on_undo_last,
            state="disabled",
        )
        self.undo_button.pack(side=tk.LEFT, padx=(0, 6))

        self.execute_button = ttk.Button(
            exec_group,
            text="⚡ Execute Safe Rename",
            style="Primary.TButton",
            command=on_execute_rename,
            state="disabled",
        )
        self.execute_button.pack(side=tk.LEFT)

    def _handle_preset_selected(self, _event: tk.Event[tk.Misc]) -> None:
        name = self.preset_var.get().strip()
        if name:
            self._on_select_preset(name)

    def set_presets(self, preset_names: list[str], selected: str | None = None) -> None:
        """Populate the preset combobox options."""
        self.preset_combo["values"] = preset_names
        if selected and selected in preset_names:
            self.preset_var.set(selected)
        elif not preset_names:
            self.preset_var.set("")

    def set_execute_enabled(self, enabled: bool) -> None:
        """Enable or disable the primary Execute Safe Rename button."""
        self.execute_button.configure(state="normal" if enabled else "disabled")

    def set_undo_enabled(self, enabled: bool) -> None:
        """Enable or disable the Undo Last Batch button."""
        self.undo_button.configure(state="normal" if enabled else "disabled")
