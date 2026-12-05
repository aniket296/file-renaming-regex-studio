"""Application entry point for Cross-Platform File Renaming & Regex Studio."""

from __future__ import annotations

import ctypes
import sys

from src.gui.app import FileRenamingStudioApp


def enable_windows_high_dpi() -> None:
    """Enable per-monitor / system DPI awareness on Windows 10/11."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            return


def main() -> None:
    """Launch the File Renaming & Regex Studio desktop application."""
    enable_windows_high_dpi()
    app = FileRenamingStudioApp()
    app.mainloop()


if __name__ == "__main__":
    main()
