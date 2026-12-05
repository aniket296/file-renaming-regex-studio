"""Domain models for composable renaming rules and reusable rule presets."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import uuid


class RuleType(str, Enum):
    """Supported composable renaming rule types."""

    REGEX_REPLACE = "REGEX_REPLACE"
    FIND_REPLACE = "FIND_REPLACE"
    CASE_TRANSFORM = "CASE_TRANSFORM"
    PREFIX_SUFFIX = "PREFIX_SUFFIX"
    AUTO_NUMBER = "AUTO_NUMBER"
    CHANGE_EXT = "CHANGE_EXT"


class CaseMode(str, Enum):
    """Supported filename casing transformations."""

    LOWER = "LOWER"
    UPPER = "UPPER"
    TITLE = "TITLE"
    SNAKE_CASE = "SNAKE_CASE"
    KEBAB_CASE = "KEBAB_CASE"
    CAMEL_CASE = "CAMEL_CASE"


RULE_TYPE_LABELS: dict[RuleType, str] = {
    RuleType.REGEX_REPLACE: "Regex Replace",
    RuleType.FIND_REPLACE: "Find & Replace",
    RuleType.CASE_TRANSFORM: "Case Transform",
    RuleType.PREFIX_SUFFIX: "Prefix / Suffix",
    RuleType.AUTO_NUMBER: "Auto-Numbering",
    RuleType.CHANGE_EXT: "Change Extension",
}

CASE_MODE_LABELS: dict[CaseMode, str] = {
    CaseMode.LOWER: "lowercase",
    CaseMode.UPPER: "UPPERCASE",
    CaseMode.TITLE: "Title Case",
    CaseMode.SNAKE_CASE: "snake_case",
    CaseMode.KEBAB_CASE: "kebab-case",
    CaseMode.CAMEL_CASE: "camelCase",
}


@dataclass
class RenameRule:
    """A single composable transformation step in a renaming pipeline."""

    rule_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    rule_type: RuleType = RuleType.REGEX_REPLACE
    enabled: bool = True
    apply_to_extension: bool = False
    pattern: str = ""
    replacement: str = ""
    case_sensitive: bool = False
    case_mode: CaseMode = CaseMode.SNAKE_CASE
    prefix: str = ""
    suffix: str = ""
    start_number: int = 1
    step: int = 1
    zero_pad: int = 3
    new_extension: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize this rule into a JSON-compatible dictionary."""
        return {
            "rule_id": self.rule_id,
            "rule_type": self.rule_type.value,
            "enabled": self.enabled,
            "apply_to_extension": self.apply_to_extension,
            "pattern": self.pattern,
            "replacement": self.replacement,
            "case_sensitive": self.case_sensitive,
            "case_mode": self.case_mode.value,
            "prefix": self.prefix,
            "suffix": self.suffix,
            "start_number": self.start_number,
            "step": self.step,
            "zero_pad": self.zero_pad,
            "new_extension": self.new_extension,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RenameRule:
        """Deserialize a RenameRule from a dictionary."""
        raw_type = data.get("rule_type", RuleType.REGEX_REPLACE.value)
        raw_case = data.get("case_mode", CaseMode.SNAKE_CASE.value)
        return cls(
            rule_id=str(data.get("rule_id") or uuid.uuid4().hex[:8]),
            rule_type=RuleType(raw_type),
            enabled=bool(data.get("enabled", True)),
            apply_to_extension=bool(data.get("apply_to_extension", False)),
            pattern=str(data.get("pattern", "")),
            replacement=str(data.get("replacement", "")),
            case_sensitive=bool(data.get("case_sensitive", False)),
            case_mode=CaseMode(raw_case),
            prefix=str(data.get("prefix", "")),
            suffix=str(data.get("suffix", "")),
            start_number=int(data.get("start_number", 1)),
            step=int(data.get("step", 1)),
            zero_pad=max(1, int(data.get("zero_pad", 3))),
            new_extension=str(data.get("new_extension", "")),
        )

    def summary(self) -> str:
        """Return a concise, human-readable summary of this rule for the UI."""
        state = "ON" if self.enabled else "OFF"
        label = RULE_TYPE_LABELS.get(self.rule_type, self.rule_type.value)
        if self.rule_type in (RuleType.REGEX_REPLACE, RuleType.FIND_REPLACE):
            detail = f"/{self.pattern}/ -> '{self.replacement}'"
        elif self.rule_type == RuleType.CASE_TRANSFORM:
            detail = CASE_MODE_LABELS.get(self.case_mode, self.case_mode.value)
        elif self.rule_type == RuleType.PREFIX_SUFFIX:
            detail = f"'{self.prefix}' + name + '{self.suffix}'"
        elif self.rule_type == RuleType.AUTO_NUMBER:
            detail = f"start={self.start_number}, step={self.step}, pad={self.zero_pad}"
        elif self.rule_type == RuleType.CHANGE_EXT:
            ext = self.new_extension.lstrip(".")
            detail = f".{ext}" if ext else "(strip ext)"
        else:
            detail = ""
        return f"[{state}] {label}: {detail}"


@dataclass
class RulePreset:
    """A named, reusable pipeline of RenameRule objects."""

    name: str
    description: str = ""
    rules: list[RenameRule] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialize this preset into a JSON-compatible dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "rules": [rule.to_dict() for rule in self.rules],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RulePreset:
        """Deserialize a RulePreset from a dictionary."""
        return cls(
            name=str(data["name"]),
            description=str(data.get("description", "")),
            rules=[RenameRule.from_dict(item) for item in data.get("rules", [])],
        )
