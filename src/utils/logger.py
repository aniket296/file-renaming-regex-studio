"""Rotating file logger and thread-safe GUI status queue handler."""

from __future__ import annotations

from contextlib import suppress
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import queue

from src.utils.config import DEFAULT_LOG_LEVEL, load_config

LOGGER_NAME = "file_renaming_studio"
MAX_LOG_BYTES = 2 * 1024 * 1024  # 2 MiB
BACKUP_COUNT = 3


class QueueLogHandler(logging.Handler):
    """Thread-safe logging handler that pushes formatted messages into a Queue for the GUI."""

    def __init__(self, log_queue: queue.Queue[str]) -> None:
        super().__init__()
        self._queue = log_queue

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            try:
                self._queue.put_nowait(msg)
            except queue.Full:
                # Drop oldest entry to keep queue bounded and non-blocking.
                with suppress(queue.Empty):
                    self._queue.get_nowait()
                self._queue.put_nowait(msg)
        except Exception:
            self.handleError(record)


def setup_logger(
    log_path: Path | None = None,
    log_level: str | None = None,
    status_queue: queue.Queue[str] | None = None,
) -> tuple[logging.Logger, queue.Queue[str]]:
    """Configure and return the application logger and its thread-safe GUI status queue."""
    if log_path is not None:
        target_path = log_path
        level_name = (log_level or os.getenv("APP_LOG_LEVEL") or DEFAULT_LOG_LEVEL).upper()
    else:
        config = load_config()
        target_path = config.log_path
        level_name = (log_level or config.log_level).upper()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    numeric_level = getattr(logging, level_name, logging.INFO)

    gui_queue: queue.Queue[str] = (
        status_queue if status_queue is not None else queue.Queue(maxsize=256)
    )

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(numeric_level)
    logger.propagate = False

    # Avoid duplicating handlers if setup_logger is called multiple times.
    for existing in list(logger.handlers):
        logger.removeHandler(existing)
        with suppress(Exception):
            existing.close()

    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        filename=str(target_path),
        maxBytes=MAX_LOG_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    queue_formatter = logging.Formatter("%(levelname)s: %(message)s")
    queue_handler = QueueLogHandler(gui_queue)
    queue_handler.setLevel(logging.INFO)
    queue_handler.setFormatter(queue_formatter)
    logger.addHandler(queue_handler)

    return logger, gui_queue


def get_logger() -> logging.Logger:
    """Return the shared studio logger, initializing defaults if needed."""
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        setup_logger()
    return logger
