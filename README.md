<div align="center">

# ⚡ Cross-Platform File Renaming & Regex Studio

**Industry-grade bulk file renaming & regex transformation studio for Windows 10/11 — engineered with live diff previews, EXIF/metadata token injection, pre-flight conflict blocking, two-phase atomic execution, and a persistent transactional undo stack.**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0F172A?style=for-the-badge&logo=windows)](https://github.com/aniket296/file-renaming-regex-studio)
[![Python](https://img.shields.io/badge/Python-3.11%2B-D97706?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Atomic Renames](https://img.shields.io/badge/Execution-Two--Phase%20Atomic-10B981?style=for-the-badge)](src/core/transaction_manager.py)
[![Undo Stack](https://img.shields.io/badge/Rollback-Persistent%20JSON%20Undo-0284C7?style=for-the-badge)](src/core/transaction_manager.py)
[![Packaging](https://img.shields.io/badge/Packaging-PyInstaller%20%26%20Inno%20Setup-475569?style=for-the-badge)](build_windows.spec)
[![License: MIT](https://img.shields.io/badge/License-MIT-1E293B?style=for-the-badge)](pyproject.toml)

</div>

---

## 🎯 Why This Exists (Real-World Impact)

Bulk-renaming thousands of local files with ad-hoc shell scripts is notoriously fragile: one malformed regular expression, case-insensitive Windows collision, or circular filename swap (`a.txt ↔ b.txt`) can silently clobber irreplaceable assets.

**Cross-Platform File Renaming & Regex Studio** gives developers, photographers, and digital archivists a deterministic, zero-surprise workflow:
- **See every rename before touching disk** with a real-time, color-coded Before/After preview tree and live Regex syntax diagnostics.
- **Stop mistakes before they happen** via a Pre-Flight Safety Gate that blocks execution on intra-batch collisions (case-insensitive for NTFS), illegal Windows characters, reserved device names (`CON`, `NUL`, `COM1`–`LPT9`), `MAX_PATH` overflows, or existing disk targets.
- **Execute circular and case-only swaps safely** using a **Two-Phase Atomic Rename Engine** (`source → .__ren_tmp_<uuid> → target`) with automatic mid-flight rollback on any OS error.
- **Undo any batch even after closing the app** using a local JSON transaction journal persisted in `~/.file_renaming_studio/transactions.json`.

---

## ✨ Key Features

- **Composable Multi-Step Rule Pipeline:** Chain, reorder (`▲`/`▼`), toggle (`ON`/`OFF`), and edit `Regex Replace`, `Find & Replace`, `Case Transform` (`snake_case`, `kebab-case`, `camelCase`, `Title Case`, `UPPER`, `lower`), `Prefix / Suffix`, `Auto-Numbering`, and `Change Extension`.
- **Smart Metadata & EXIF Token Injector:** Clickable token chips (`{Date}`, `{Time}`, `{EXIF_Date}`, `{Parent}`, `{Counter}`, `{Ext}`) inject filesystem timestamps and Pillow-parsed EXIF `DateTimeOriginal` metadata directly into filenames.
- **Real-Time Before/After Preview Tree:** Debounced live diff table with KPI strip (`Total | Changed | Conflicts`), `Show Changed Only` filter, `Delete`-key removal, and emerald/red/slate row highlighting.
- **Pre-Flight Collision & Path Validator:** Detects case-insensitive intra-batch collisions, illegal NTFS characters (`< > : " / \ | ? *`), trailing dots/spaces, Windows reserved names, `MAX_PATH` limits, and existing target files—while safely allowing circular swaps and case-only renames.
- **Two-Phase Atomic Execution Engine:** Stages every file to a unique sibling temporary path before committing to final targets, guaranteeing zero overwrites and automatic rollback on failure.
- **Persistent JSON Undo Journal & History Drawer:** Inspect every historical batch, view its exact `Original → New` file mappings, and roll back any active transaction with one click.
- **Reusable Rule Presets & Sandbox Demo Mode:** Ships with 3 seeded presets (`Clean Snake-Case Filenames`, `Photo EXIF Date Organizer`, `Strip Brackets & Auto-Number`) plus `+ Load Demo Files` to experiment safely in an isolated temp folder.

---

## 🏗️ Visual Architecture

```text
file-renaming-regex-studio/
├── .env.example                 # Isolated runtime defaults (log level, history cap, MAX_PATH, debounce)
├── pyproject.toml               # Package metadata, runtime & dev dependencies, pytest config
├── requirements.txt             # Core runtime dependencies (Pillow, python-dotenv)
├── run_local.bat                # One-click local launcher (auto-bootstraps .venv & icon)
├── build_windows.spec           # PyInstaller specification for standalone .exe
├── assets/
│   └── app_icon.ico             # Multi-resolution (16/32/48/256) Slate-Amber app icon
├── installer/
│   └── setup.iss                # Inno Setup 6 Windows installer definition
├── scripts/
│   ├── generate_icon.py         # Programmatic Pillow icon generator
│   ├── build_exe.bat            # pytest -> icon -> PyInstaller standalone .exe pipeline
│   └── build_installer.bat      # build_exe.bat -> Inno Setup compiler (with graceful fallback)
├── src/
│   ├── main.py                  # High-DPI Windows entry point
│   ├── models/
│   │   ├── rename_rule.py       # RuleType, CaseMode, RenameRule, RulePreset dataclasses
│   │   └── rename_transaction.py# ConflictType, FilePreviewItem, RenameOperation, RenameTransaction
│   ├── core/
│   │   ├── metadata_reader.py   # Filesystem mtime & Pillow EXIF DateTimeOriginal reader
│   │   ├── rule_engine.py       # Composable pipeline evaluator, case transforms & token expander
│   │   ├── conflict_validator.py# Pre-flight NTFS/collision/MAX_PATH/disk conflict validator
│   │   ├── transaction_manager.py# Two-phase atomic executor & persistent JSON undo journal
│   │   └── preset_store.py      # JSON preset persistence + 3 built-in starter presets
│   ├── gui/
│   │   ├── app.py               # Studio orchestration, debounced preview, safety gate & undo
│   │   ├── styles.py            # Slate-Amber TTK clam theme & Segoe UI / Consolas typography
│   │   └── components/
│   │       ├── toolbar.py       # Files, Presets, Undo & Execute Safe Rename controls
│   │       ├── rule_pipeline.py # Stackable rule list, context-sensitive editor & token chips
│   │       ├── preview_tree.py  # Color-coded Before/After Treeview & KPI strip
│   │       └── history_drawer.py# Persistent batch history & one-click transaction rollback
│   └── utils/
│       ├── config.py            # .env loader & ~/.file_renaming_studio/ data dir manager
│       ├── path_sanitizer.py    # Windows illegal-char & reserved device-name validator
│       └── logger.py            # Rotating file logger & thread-safe GUI status queue
└── tests/
    ├── conftest.py              # Nested temp fixtures & synthetic EXIF JPEG generator
    ├── test_rule_engine_and_tokens.py
    ├── test_conflict_validator.py
    └── test_transactions_and_undo.py
```

---

## 🚀 Quickstart Guide (4 Options)

### Option 1: Windows Installer (`FileRenamingRegexStudio_Setup.exe`)
Download `FileRenamingRegexStudio_Setup.exe` from **GitHub Releases**, run the wizard, and launch **File Renaming & Regex Studio** from your Start Menu or Desktop shortcut.

### Option 2: One-Click Local Source Launcher (`run_local.bat`)
Double-click `run_local.bat` in the repository root. It automatically creates `.venv`, installs `requirements.txt`, generates `assets\app_icon.ico` if absent, and launches the studio.

### Option 3: Developer Terminal Setup
```powershell
git clone https://github.com/aniket296/file-renaming-regex-studio.git
cd file-renaming-regex-studio
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m src.main
```

### Option 4: Rebuilding the Standalone `.exe` & Windows Installer
```cmd
:: Build standalone dist\FileRenamingRegexStudio.exe (runs pytest first)
scripts\build_exe.bat

:: Build both the standalone .exe and Inno Setup installer (dist_installer\FileRenamingRegexStudio_Setup.exe)
scripts\build_installer.bat
```
> **Note:** If Inno Setup 6 (`ISCC.exe`) is not installed, `scripts\build_installer.bat` exits gracefully after building `dist\FileRenamingRegexStudio.exe` and prints the link to download Inno Setup 6.

---

## 🧩 Regex & Token Cheat Sheet

### Dynamic Metadata Tokens
| Token | Resolves To | Example Output |
| :--- | :--- | :--- |
| `{Date}` | File's last-modified date (`YYYY-MM-DD`) | `2026-03-10` |
| `{Time}` | File's last-modified time (`HH-MM-SS`) | `14-22-05` |
| `{EXIF_Date}` | Image EXIF `DateTimeOriginal` (falls back to `{Date}`) | `2025-08-14` |
| `{Parent}` | Immediate parent directory name | `TokyoPhotos` |
| `{Counter}` | Zero-padded sequential counter | `001`, `002`, `003` |
| `{Ext}` | Original file extension without leading dot | `jpg`, `pdf` |

### Regex Capture-Group Examples
Both `$1` and `\1` backreference syntaxes are supported:

| Goal | Regex Pattern | Replacement | Before → After |
| :--- | :--- | :--- | :--- |
| Strip bracketed tags | `[\[\(].*?[\]\)]` | *(empty)* | `Report [DRAFT].txt` → `Report .txt` |
| Reorder `Date_Name_ID` | `^(\d{4}-\d{2}-\d{2})_(\w+)_(\d+)$` | `$2_$3_$1` | `2025-08-14_Invoice_99.pdf` → `Invoice_99_2025-08-14.pdf` |
| Prefix camera shots with EXIF date | `^IMG_(\d+)$` | `{EXIF_Date}_shot_$1` | `IMG_4821.jpg` → `2025-08-14_shot_4821.jpg` |
| Collapse repeated whitespace | `\s+` | `_` | `My   Vacation  01.mp4` → `My_Vacation_01.mp4` |

---

## 🛠️ Tech Stack & Testing

| Layer | Technology |
| :--- | :--- |
| **Language** | Python 3.11+ (`pathlib`, `dataclasses`, `re`, `ctypes`) |
| **Desktop UI** | Native Tkinter / TTK (`clam` Slate-Amber theme, Windows High-DPI) |
| **Image & EXIF** | Pillow (`PIL.Image`) for EXIF extraction & multi-res `.ico` generation |
| **Configuration** | `python-dotenv` + JSON persistence in `~/.file_renaming_studio/` |
| **Testing** | `pytest` (19 automated tests covering regex, EXIF, conflicts & atomic undo) |
| **Packaging** | PyInstaller 6 (`.exe`) + Inno Setup 6 (`_Setup.exe`) |

Run the full automated unit test suite anytime:
```powershell
pytest
```
