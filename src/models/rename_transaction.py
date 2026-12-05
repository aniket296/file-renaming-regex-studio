"""Domain models for live rename previews, conflict reporting, and undo transactions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid


class ConflictType(str, Enum):
    """Pre-flight validation status for a proposed file rename."""

    NONE = "NONE"
    UNCHANGED = "UNCHANGED"
    COLLISION = "COLLISION"
    TARGET_EXISTS = "TARGET_EXISTS"
    ILLEGAL_CHAR = "ILLEGAL_CHAR"
    RESERVED_NAME = "RESERVED_NAME"
    PATH_TOO_LONG = "PATH_TOO_LONG"
    REGEX_ERROR = "REGEX_ERROR"


BLOCKING_CONFLICTS: frozenset[ConflictType] = frozenset(
    {
        ConflictType.COLLISION,
        ConflictType.TARGET_EXISTS,
        ConflictType.ILLEGAL_CHAR,
        ConflictType.RESERVED_NAME,
        ConflictType.PATH_TOO_LONG,
        ConflictType.REGEX_ERROR,
    }
)


@dataclass
class FilePreviewItem:
    """Represents a single file's Before/After rename preview and validation state."""

    source_path: str
    parent_dir: str
    original_name: str
    proposed_name: str
    target_path: str
    conflict: ConflictType = ConflictType.NONE
    conflict_message: str = ""
    is_changed: bool = False

    @property
    def is_blocking(self) -> bool:
        """Return True if this item's conflict prevents safe batch execution."""
        return self.conflict in BLOCKING_CONFLICTS


@dataclass
class RenameOperation:
    """A single executed file rename mapping (original -> new)."""

    original_path: str
    new_path: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize this operation to a JSON-compatible dictionary."""
        return {
            "original_path": self.original_path,
            "new_path": self.new_path,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RenameOperation:
        """Deserialize a RenameOperation from a dictionary."""
        return cls(
            original_path=str(data["original_path"]),
            new_path=str(data["new_path"]),
        )


@dataclass
class RenameTransaction:
    """A persisted atomic batch of rename operations supporting full rollback."""

    transaction_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    description: str = ""
    operations: list[RenameOperation] = field(default_factory=list)
    is_undone: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize this transaction to a JSON-compatible dictionary."""
        return {
            "transaction_id": self.transaction_id,
            "timestamp": self.timestamp,
            "description": self.description,
            "operations": [op.to_dict() for op in self.operations],
            "is_undone": self.is_undone,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RenameTransaction:
        """Deserialize a RenameTransaction from a dictionary."""
        return cls(
            transaction_id=str(data["transaction_id"]),
            timestamp=str(data["timestamp"]),
            description=str(data.get("description", "")),
            operations=[
                RenameOperation.from_dict(op) for op in data.get("operations", [])
            ],
            is_undone=bool(data.get("is_undone", False)),
        )
