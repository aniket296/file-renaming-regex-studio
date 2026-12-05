"""Application configuration and local app-data directory management."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import tempfile

from dotenv import load_dotenv

DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_MAX_TRANSACTION_HISTORY = 100
DEFAULT_MAX_PATH_WARNING_LEN = 255
DEFAULT_PREVIEW_DEBOUNCE_MS = 200
APP_DATA_DIR_NAME = ".file_renaming_studio"


def _parse_int_env(name: str, default: int, minimum: int = 1) -> int:
    """Safely parse a positive integer environment variable with fallback."""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        parsed = int(raw.strip())
    except ValueError:
        return default
    return max(minimum, parsed)


def get_app_data_dir(base_home: Path | None = None) -> Path:
    """Return (and create if absent) the local studio data directory."""
    home = base_home if base_home is not None else Path.home()
    data_dir = home / APP_DATA_DIR_NAME
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir
    except PermissionError:
        fallback = Path(tempfile.gettempdir()) / APP_DATA_DIR_NAME
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


@dataclass(frozen=True)
class AppConfig:
    """Typed runtime configuration loaded from .env and environment variables."""

    app_data_dir: Path
    transactions_path: Path
    presets_path: Path
    log_path: Path
    log_level: str
    max_transaction_history: int
    max_path_warning_len: int
    preview_debounce_ms: int


def load_config(
    env_path: Path | None = None,
    app_data_dir: Path | None = None,
) -> AppConfig:
    """Load .env safely and construct a typed AppConfig instance."""
    if env_path is not None:
        load_dotenv(dotenv_path=env_path, override=False)
    else:
        load_dotenv(override=False)

    data_dir = app_data_dir if app_data_dir is not None else get_app_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)

    log_level = (os.getenv("APP_LOG_LEVEL") or DEFAULT_LOG_LEVEL).strip().upper()
    if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        log_level = DEFAULT_LOG_LEVEL

    return AppConfig(
        app_data_dir=data_dir,
        transactions_path=data_dir / "transactions.json",
        presets_path=data_dir / "presets.json",
        log_path=data_dir / "app.log",
        log_level=log_level,
        max_transaction_history=_parse_int_env(
            "MAX_TRANSACTION_HISTORY", DEFAULT_MAX_TRANSACTION_HISTORY, minimum=1
        ),
        max_path_warning_len=_parse_int_env(
            "MAX_PATH_WARNING_LEN", DEFAULT_MAX_PATH_WARNING_LEN, minimum=32
        ),
        preview_debounce_ms=_parse_int_env(
            "PREVIEW_DEBOUNCE_MS", DEFAULT_PREVIEW_DEBOUNCE_MS, minimum=25
        ),
    )


def get_max_transaction_history() -> int:
    """Return configured MAX_TRANSACTION_HISTORY integer value."""
    return load_config().max_transaction_history


def get_max_path_warning_len() -> int:
    """Return configured MAX_PATH_WARNING_LEN integer value."""
    return load_config().max_path_warning_len


def get_preview_debounce_ms() -> int:
    """Return configured PREVIEW_DEBOUNCE_MS integer value."""
    return load_config().preview_debounce_ms
