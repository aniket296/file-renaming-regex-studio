"""Main Tkinter application shell for Cross-Platform File Renaming & Regex Studio."""

from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

from src.core.preset_store import PresetStore
from src.core.transaction_manager import TransactionManager
from src.gui.components.toolbar import StudioToolbar
from src.gui.styles import configure_studio_theme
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
    """High-DPI native Windows desktop studio shell."""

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

        self.title("Cross-Platform File Renaming & Regex Studio")
        self.geometry("1320x820")
        self.minsize(1040, 660)

        self._apply_window_icon()
        configure_studio_theme(self)

        self.status_var = tk.StringVar(
            value="Ready — add files or click '+ Load Demo Files' to begin."
        )
        self._build_shell()

    def _apply_window_icon(self) -> None:
        icon_path = resolve_asset_path("assets/app_icon.ico")
        if icon_path.exists():
            try:
                self.iconbitmap(default=str(icon_path))
            except tk.TclError:
                self.logger.debug("Unable to set window icon from %s", icon_path)

    def _build_shell(self) -> None:
        self.toolbar = StudioToolbar(
            self,
            on_add_files=lambda: self._set_status("Add Files ready."),
            on_add_folder=lambda: self._set_status("Add Folder ready."),
            on_load_demo=lambda: self._set_status("Load Demo Files ready."),
            on_clear_files=lambda: self._set_status("Clear List ready."),
            on_select_preset=lambda name: self._set_status(f"Selected preset: {name}"),
            on_save_preset=lambda: self._set_status("Save Preset ready."),
            on_undo_last=lambda: self._set_status("Undo Last Batch ready."),
            on_execute_rename=lambda: self._set_status("Execute Safe Rename ready."),
        )
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        presets = self.preset_store.load_presets()
        self.toolbar.set_presets([p.name for p in presets])
        self.toolbar.set_undo_enabled(self.tx_manager.get_latest_undoable() is not None)

        self.workspace_frame = ttk.Frame(self, padding=8)
        self.workspace_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        status_bar = ttk.Frame(self, style="StatusBar.TFrame")
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Label(
            status_bar, textvariable=self.status_var, style="StatusBar.TLabel"
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        self.logger.info(message)
