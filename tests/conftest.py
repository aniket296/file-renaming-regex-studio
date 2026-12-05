"""Shared pytest fixtures for File Renaming & Regex Studio tests."""

from __future__ import annotations

from pathlib import Path
from PIL import Image
import pytest

from src.core.preset_store import PresetStore
from src.core.transaction_manager import TransactionManager


@pytest.fixture
def sample_files_dir(tmp_path: Path) -> Path:
    """Create a temporary nested directory tree populated with messy sample files."""
    root = tmp_path / "ArchiveBatch"
    sub = root / "SummerTrip"
    sub.mkdir(parents=True)

    (root / "Report Final [DRAFT] 01.txt").write_text("report-1", encoding="utf-8")
    (root / "Meeting Notes (2025).md").write_text("notes-2", encoding="utf-8")
    (sub / "MyPhoto_001.png").write_bytes(b"fake-png-bytes")
    return root


@pytest.fixture
def exif_jpeg_file(tmp_path: Path) -> Path:
    """Create a synthetic JPEG image with embedded EXIF DateTimeOriginal (2025:08:14 09:30:00)."""
    photo_dir = tmp_path / "TokyoPhotos"
    photo_dir.mkdir(parents=True)
    img_path = photo_dir / "IMG_4821 [RAW].jpg"

    img = Image.new("RGB", (32, 32), color=(15, 23, 42))
    exif = img.getexif()
    exif[36867] = "2025:08:14 09:30:00"
    img.save(img_path, format="JPEG", exif=exif)
    return img_path


@pytest.fixture
def isolated_tx_manager(tmp_path: Path) -> TransactionManager:
    """Provide a TransactionManager backed by an isolated temporary journal file."""
    return TransactionManager(journal_path=tmp_path / "transactions.json", max_history=50)


@pytest.fixture
def isolated_preset_store(tmp_path: Path) -> PresetStore:
    """Provide a PresetStore backed by an isolated temporary presets file."""
    return PresetStore(presets_path=tmp_path / "presets.json")
