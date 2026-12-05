"""Filesystem and EXIF metadata extraction for dynamic rename token injection."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import re
from typing import Optional

from PIL import Image

IMAGE_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".tiff", ".tif", ".png"})
EXIF_DATETIME_ORIGINAL_TAG = 36867
EXIF_DATETIME_TAG = 306
EXIF_IFD_POINTER_TAG = 0x8769

_EXIF_DATE_RE = re.compile(r"(\d{4})[:\-](\d{2})[:\-](\d{2})")


@dataclass(frozen=True)
class FileMetadata:
    """Extracted metadata for a single file used by token expansion."""

    parent_folder: str
    modified_date: str
    modified_time: str
    exif_date: Optional[str]
    extension: str


def _normalize_exif_date(raw_value: object) -> Optional[str]:
    """Normalize an EXIF timestamp string ('YYYY:MM:DD HH:MM:SS') to 'YYYY-MM-DD'."""
    if not raw_value:
        return None
    text = raw_value.decode("utf-8", errors="ignore") if isinstance(raw_value, bytes) else str(raw_value)
    match = _EXIF_DATE_RE.search(text.strip())
    if not match:
        return None
    return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"


def _extract_exif_date(path: Path) -> Optional[str]:
    """Attempt to read EXIF DateTimeOriginal or DateTime from an image file."""
    if path.suffix.lower() not in IMAGE_EXTENSIONS:
        return None
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                return None

            # Check Exif SubIFD first (standard location for DateTimeOriginal tag 36867).
            try:
                sub_ifd = exif.get_ifd(EXIF_IFD_POINTER_TAG)
                if sub_ifd and EXIF_DATETIME_ORIGINAL_TAG in sub_ifd:
                    normalized = _normalize_exif_date(sub_ifd[EXIF_DATETIME_ORIGINAL_TAG])
                    if normalized:
                        return normalized
            except Exception:
                sub_ifd = None

            # Fallback to top-level EXIF tags (36867 or 306).
            for tag_id in (EXIF_DATETIME_ORIGINAL_TAG, EXIF_DATETIME_TAG):
                if tag_id in exif:
                    normalized = _normalize_exif_date(exif[tag_id])
                    if normalized:
                        return normalized
    except Exception:
        return None
    return None


def read_file_metadata(file_path: str) -> FileMetadata:
    """Read filesystem timestamps and optional EXIF capture date for a file."""
    path = Path(file_path)
    parent_folder = path.parent.name or "root"
    extension = path.suffix

    try:
        mtime = os.stat(path).st_mtime
        dt = datetime.fromtimestamp(mtime)
    except OSError:
        dt = datetime.now()

    modified_date = dt.strftime("%Y-%m-%d")
    modified_time = dt.strftime("%H-%M-%S")
    exif_date = _extract_exif_date(path) or modified_date

    return FileMetadata(
        parent_folder=parent_folder,
        modified_date=modified_date,
        modified_time=modified_time,
        exif_date=exif_date,
        extension=extension,
    )
