"""Main Tkinter application wiring live preview, safety gate, presets, and atomic undo."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Optional

from PIL import Image

from src.core.conflict_validator import has_blocking_conflicts, validate_preview_batch
from src.core.preset_store import PresetStore
from src.core.rule_engine import evaluate_pipeline
from src.core.transaction_manager import TransactionManager
from src.gui.components.history_drawer import HistoryDrawerPanel
from src.gui.components.preview_tree import PreviewTreePanel
from src.gui.components.rule_pipeline import RulePipelinePanel
from src.gui.components.toolbar import StudioToolbar
from src.gui.styles import configure_studio_theme
from src.models.rename_rule import RulePreset
from src.models.rename_transaction import ConflictType, FilePreviewItem
from src.utils.config import AppConfig, load_config
from src.utils.logger import setup_logger


def resolve_asset_path(relative_path: str) -> Path:
    """Resolve an asset path in both development source and PyInstaller frozen builds."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass) / relative_path
    project_root = Path(__file__).resolve().parent.parent.parent
    return project_root / relative_path


class FileRenamingStudioApp(tk.Tk):
    """High-DPI native Windows desktop studio with atomic rename and undo orchestration."""

    def __init__(self, config: AppConfig | None = None) -> None:
        super().__init__()
        self.config_data = config or load_config()
        self.logger, self.status_queue = setup_logger(
            log_path=self.config_data.log_path,
            log_level=self.config_data.log_level,
        )
        self.preset_store = PresetStore(self.config_data.presets_path)
        self.tx_manager = TransactionManager(
            journal_path=self.config_data.transactions_path,
            max_history=self.config_data.max_transaction_history,
        )

        self.file_paths: list[str] = []
        self.preview_items: list[FilePreviewItem] = []
        self._presets_by_name: dict[str, RulePreset] = {}
        self._debounce_after_id: Optional[str] = None

        self.title("Cross-Platform File Renaming & Regex Studio")
        self.geometry("1360x840")
        self.minsize(1060, 680)

        self._apply_window_icon()
        configure_studio_theme(self)

        self.status_var = tk.StringVar(
            value="Ready — add files or click '+ Load Demo Files' to begin."
        )
        self._build_ui()
        self._reload_presets(select_first=True)
        self._refresh_history()

    def _apply_window_icon(self) -> None:
        icon_path = resolve_asset_path("assets/app_icon.ico")
        if icon_path.exists():
            try:
                self.iconbitmap(default=str(icon_path))
            except tk.TclError:
                self.logger.debug("Unable to set window icon from %s", icon_path)

    def _build_ui(self) -> None:
        # 1. Top Action Toolbar
        self.toolbar = StudioToolbar(
            self,
            on_add_files=self._handle_add_files,
            on_add_folder=self._handle_add_folder,
            on_load_demo=self._handle_load_demo_files,
            on_clear_files=self._handle_clear_files,
            on_select_preset=self._handle_select_preset,
            on_save_preset=self._handle_save_preset,
            on_undo_last=self._handle_undo_last,
            on_execute_rename=self._handle_execute_rename,
        )
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        # 2. Main Split Workspace
        self.paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=8)

        # Left Pane: Stackable Rule Pipeline Builder
        self.rule_pipeline = RulePipelinePanel(
            self.paned,
            on_rules_changed=self._schedule_preview_refresh,
        )
        self.paned.add(self.rule_pipeline, weight=1)

        # Right Pane: Notebook (Live Preview Tree + Transaction History & Undo)
        self.notebook = ttk.Notebook(self.paned)
        self.preview_panel = PreviewTreePanel(
            self.notebook,
            on_remove_files=self._handle_remove_files,
        )
        self.history_panel = HistoryDrawerPanel(
            self.notebook,
            on_rollback=self._handle_rollback_transaction,
        )
        self.notebook.add(self.preview_panel, text="🔍 Live Preview Tree")
        self.notebook.add(self.history_panel, text="📜 Transaction History & Undo")
        self.paned.add(self.notebook, weight=3)

        # 3. Bottom Status Bar
        status_bar = ttk.Frame(self, style="StatusBar.TFrame")
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Label(
            status_bar, textvariable=self.status_var, style="StatusBar.TLabel"
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

    # ------------------------------------------------------------------
    # File Ingestion & Demo Sandbox
    # ------------------------------------------------------------------
    def _merge_files(self, new_paths: list[str]) -> int:
        existing_norm = {os.path.normpath(p).lower() for p in self.file_paths}
        added = 0
        for raw in new_paths:
            path = Path(raw)
            if not path.is_file():
                continue
            norm = os.path.normpath(str(path)).lower()
            if norm not in existing_norm:
                self.file_paths.append(str(path))
                existing_norm.add(norm)
                added += 1
        return added

    def _handle_add_files(self) -> None:
        selected = filedialog.askopenfilenames(title="Select Files to Rename")
        if not selected:
            return
        added = self._merge_files(list(selected))
        self._set_status(f"Added {added} file(s). Total loaded: {len(self.file_paths)}.")
        self.recalculate_preview()

    def _handle_add_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select Folder to Scan")
        if not folder:
            return
        root_dir = Path(folder)
        recursive = self.toolbar.recursive_var.get()
        iterator = root_dir.rglob("*") if recursive else root_dir.iterdir()
        discovered = [str(p) for p in sorted(iterator) if p.is_file()]
        added = self._merge_files(discovered)
        mode = "recursively" if recursive else "top-level"
        self._set_status(
            f"Scanned '{root_dir.name}' ({mode}): added {added} file(s). Total: {len(self.file_paths)}."
        )
        self.recalculate_preview()

    def _handle_load_demo_files(self) -> None:
        demo_dir = Path(tempfile.mkdtemp(prefix="regex_studio_demo_")) / "DemoArchive"
        demo_dir.mkdir(parents=True, exist_ok=True)

        demo_files: list[Path] = []
        text_samples = [
            ("Report Final [DRAFT] 01.txt", "Quarterly report draft 1"),
            ("Meeting Notes (2025) - Copy.md", "Sprint planning notes"),
            ("Invoice #402 [PAID].pdf", "Simulated invoice payload"),
            ("MyVacationVideo  2025!!.mp4", "Simulated video clip"),
        ]
        for filename, body in text_samples:
            fp = demo_dir / filename
            fp.write_text(body, encoding="utf-8")
            demo_files.append(fp)

        # Synthetic JPEG with EXIF DateTimeOriginal so {EXIF_Date} works out of the box
        photo_path = demo_dir / "IMG_8842 [RAW].jpg"
        img = Image.new("RGB", (64, 64), color=(15, 23, 42))
        exif = img.getexif()
        exif[36867] = "2025:08:14 09:30:00"
        img.save(photo_path, format="JPEG", exif=exif)
        demo_files.append(photo_path)

        added = self._merge_files([str(p) for p in demo_files])
        self._set_status(
            f"Loaded {added} sandbox demo files in '{demo_dir}'. Safe to experiment!"
        )
        self.notebook.select(0)
        self.recalculate_preview()

    def _handle_clear_files(self) -> None:
        self.file_paths.clear()
        self.preview_items.clear()
        self.preview_panel.set_items([])
        self.toolbar.set_execute_enabled(False)
        self._set_status("Cleared file list.")

    def _handle_remove_files(self, paths_to_remove: list[str]) -> None:
        remove_norm = {os.path.normpath(p).lower() for p in paths_to_remove}
        self.file_paths = [
            p for p in self.file_paths if os.path.normpath(p).lower() not in remove_norm
        ]
        self._set_status(f"Removed {len(paths_to_remove)} file(s) from preview list.")
        self.recalculate_preview()

    # ------------------------------------------------------------------
    # Presets
    # ------------------------------------------------------------------
    def _reload_presets(
        self, select_name: str | None = None, select_first: bool = False
    ) -> None:
        presets = self.preset_store.load_presets()
        self._presets_by_name = {p.name: p for p in presets}
        names = [p.name for p in presets]
        chosen = select_name if select_name in self._presets_by_name else None
        if chosen is None and select_first and names:
            chosen = names[0]
        self.toolbar.set_presets(names, selected=chosen)
        if chosen is not None:
            self.rule_pipeline.set_rules(self._presets_by_name[chosen].rules)

    def _handle_select_preset(self, preset_name: str) -> None:
        preset = self._presets_by_name.get(preset_name)
        if preset is None:
            return
        self.rule_pipeline.set_rules(preset.rules)
        self._set_status(f"Loaded preset '{preset.name}' ({len(preset.rules)} rules).")

    def _handle_save_preset(self) -> None:
        rules = self.rule_pipeline.get_rules()
        if not rules:
            messagebox.showinfo(
                "Save Preset",
                "Add at least one rule to the pipeline before saving a preset.",
                parent=self,
            )
            return

        name = simpledialog.askstring(
            "Save Rule Preset",
            "Enter a name for this rule pipeline preset:",
            parent=self,
        )
        if not name or not name.strip():
            return

        preset = RulePreset(
            name=name.strip(),
            description=f"Custom preset ({len(rules)} rules)",
            rules=rules,
        )
        self.preset_store.save_preset(preset)
        self._reload_presets(select_name=preset.name)
        self._set_status(f"Saved preset '{preset.name}'.")

    # ------------------------------------------------------------------
    # Debounced Live Preview & Pre-Flight Safety Gate
    # ------------------------------------------------------------------
    def _schedule_preview_refresh(self) -> None:
        if self._debounce_after_id is not None:
            try:
                self.after_cancel(self._debounce_after_id)
            except tk.TclError:
                self._debounce_after_id = None
        self._debounce_after_id = self.after(
            self.config_data.preview_debounce_ms,
            self.recalculate_preview,
        )

    def recalculate_preview(self) -> None:
        """Evaluate the rule pipeline, run conflict validation, and enforce the Safety Gate."""
        self._debounce_after_id = None
        rules = self.rule_pipeline.get_rules()

        if not self.file_paths:
            self.preview_items = []
            self.preview_panel.set_items([])
            self.toolbar.set_execute_enabled(False)
            return

        items, regex_err = evaluate_pipeline(self.file_paths, rules)
        validate_preview_batch(
            items, max_path_len=self.config_data.max_path_warning_len
        )
        self.preview_items = items
        self.preview_panel.set_items(items)

        blocked = has_blocking_conflicts(items)
        ready_count = sum(
            1
            for item in items
            if item.is_changed and item.conflict == ConflictType.NONE
        )

        if regex_err is not None:
            self.toolbar.set_execute_enabled(False)
            self._set_status(f"Safety Gate LOCKED — {regex_err}")
        elif blocked:
            conflict_count = sum(1 for item in items if item.is_blocking)
            self.toolbar.set_execute_enabled(False)
            self._set_status(
                f"Safety Gate LOCKED — {conflict_count} blocking conflict(s) detected. Resolve before executing."
            )
        elif ready_count == 0:
            self.toolbar.set_execute_enabled(False)
            self._set_status(
                f"Preview up to date — {len(items)} file(s) loaded, 0 changes pending."
            )
        else:
            self.toolbar.set_execute_enabled(True)
            self._set_status(
                f"Safety Gate CLEAR — {ready_count} of {len(items)} file(s) ready for two-phase atomic rename."
            )

    # ------------------------------------------------------------------
    # Atomic Execution & Transactional Undo
    # ------------------------------------------------------------------
    def _handle_execute_rename(self) -> None:
        self.recalculate_preview()
        if has_blocking_conflicts(self.preview_items):
            messagebox.showerror(
                "Blocking Conflicts Detected",
                "Cannot execute rename while blocking conflicts exist.",
                parent=self,
            )
            return

        ready_items = [
            item
            for item in self.preview_items
            if item.is_changed and item.conflict == ConflictType.NONE
        ]
        if not ready_items:
            return

        preset_label = self.toolbar.preset_var.get().strip() or "Custom Pipeline"
        description = f"{preset_label} ({len(ready_items)} file(s))"

        try:
            tx = self.tx_manager.execute_batch(self.preview_items, description=description)
        except (OSError, ValueError) as exc:
            self.logger.exception("Atomic batch rename failed: %s", exc)
            messagebox.showerror(
                "Rename Failed",
                f"Atomic rename failed and was rolled back:\n\n{exc}",
                parent=self,
            )
            return

        # Update loaded file paths to reflect their new locations on disk
        renamed_map = {
            os.path.normpath(op.original_path).lower(): op.new_path
            for op in tx.operations
        }
        self.file_paths = [
            renamed_map.get(os.path.normpath(p).lower(), p) for p in self.file_paths
        ]

        self._refresh_history()
        self.recalculate_preview()
        self._set_status(
            f"Executed atomic transaction {tx.transaction_id}: renamed {len(tx.operations)} file(s)."
        )

    def _handle_undo_last(self) -> None:
        latest = self.tx_manager.get_latest_undoable()
        if latest is None:
            self._set_status("No active transactions available to undo.")
            return
        self._handle_rollback_transaction(latest.transaction_id)

    def _handle_rollback_transaction(self, transaction_id: str) -> None:
        transactions = self.tx_manager.get_transactions()
        target_tx = next(
            (tx for tx in transactions if tx.transaction_id == transaction_id), None
        )
        if target_tx is None or target_tx.is_undone:
            return

        try:
            restored_count = self.tx_manager.undo_transaction(transaction_id)
        except (OSError, ValueError) as exc:
            self.logger.exception("Rollback failed for %s: %s", transaction_id, exc)
            messagebox.showerror(
                "Rollback Failed",
                f"Could not roll back transaction {transaction_id}:\n\n{exc}",
                parent=self,
            )
            return

        # Update loaded file paths back to their restored original paths
        reverse_map = {
            os.path.normpath(op.new_path).lower(): op.original_path
            for op in target_tx.operations
        }
        self.file_paths = [
            reverse_map.get(os.path.normpath(p).lower(), p) for p in self.file_paths
        ]

        self._refresh_history()
        self.recalculate_preview()
        self._set_status(
            f"Rolled back transaction {transaction_id}: restored {restored_count} file(s)."
        )

    def _refresh_history(self) -> None:
        transactions = self.tx_manager.get_transactions()
        self.history_panel.set_transactions(transactions)
        self.toolbar.set_undo_enabled(self.tx_manager.get_latest_undoable() is not None)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        self.logger.info(message)
