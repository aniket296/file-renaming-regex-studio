"""JSON-backed persistence for reusable renaming rule presets."""

from __future__ import annotations

import json
from pathlib import Path

from src.models.rename_rule import CaseMode, RenameRule, RulePreset, RuleType
from src.utils.config import load_config


def build_default_presets() -> list[RulePreset]:
    """Create the 3 built-in starter presets seeded on first launch."""
    return [
        RulePreset(
            name="Clean Snake-Case Filenames",
            description="Strip extra whitespace/punctuation and convert stems to clean snake_case.",
            rules=[
                RenameRule(
                    rule_id="preset_snake_1",
                    rule_type=RuleType.REGEX_REPLACE,
                    pattern=r"[^\w\s\-]+",
                    replacement="",
                ),
                RenameRule(
                    rule_id="preset_snake_2",
                    rule_type=RuleType.CASE_TRANSFORM,
                    case_mode=CaseMode.SNAKE_CASE,
                ),
            ],
        ),
        RulePreset(
            name="Photo EXIF Date Organizer",
            description="Prefix images with EXIF capture date and parent folder name, then snake_case.",
            rules=[
                RenameRule(
                    rule_id="preset_exif_1",
                    rule_type=RuleType.CASE_TRANSFORM,
                    case_mode=CaseMode.SNAKE_CASE,
                ),
                RenameRule(
                    rule_id="preset_exif_2",
                    rule_type=RuleType.PREFIX_SUFFIX,
                    prefix="{EXIF_Date}_{Parent}_",
                ),
            ],
        ),
        RulePreset(
            name="Strip Brackets & Auto-Number",
            description="Remove bracketed tags like [RAW] or (copy), normalize case, and append 3-digit sequence.",
            rules=[
                RenameRule(
                    rule_id="preset_strip_1",
                    rule_type=RuleType.REGEX_REPLACE,
                    pattern=r"[\[\(].*?[\]\)]",
                    replacement="",
                ),
                RenameRule(
                    rule_id="preset_strip_2",
                    rule_type=RuleType.CASE_TRANSFORM,
                    case_mode=CaseMode.SNAKE_CASE,
                ),
                RenameRule(
                    rule_id="preset_strip_3",
                    rule_type=RuleType.AUTO_NUMBER,
                    start_number=1,
                    step=1,
                    zero_pad=3,
                ),
            ],
        ),
    ]


class PresetStore:
    """Manages loading, saving, and deleting RulePresets in a local JSON file."""

    def __init__(self, presets_path: str | Path | None = None) -> None:
        if presets_path is not None:
            self.presets_path = Path(presets_path)
        else:
            self.presets_path = load_config().presets_path
        self.presets_path.parent.mkdir(parents=True, exist_ok=True)

    def _write_presets(self, presets: list[RulePreset]) -> None:
        payload = {"presets": [preset.to_dict() for preset in presets]}
        self.presets_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def load_presets(self) -> list[RulePreset]:
        """Load presets from disk, seeding built-in starter presets if missing."""
        if not self.presets_path.exists():
            defaults = build_default_presets()
            self._write_presets(defaults)
            return defaults

        try:
            raw = json.loads(self.presets_path.read_text(encoding="utf-8"))
            entries = raw.get("presets", []) if isinstance(raw, dict) else []
            return [RulePreset.from_dict(entry) for entry in entries]
        except (OSError, ValueError, KeyError, TypeError):
            defaults = build_default_presets()
            self._write_presets(defaults)
            return defaults

    def save_preset(self, preset: RulePreset) -> list[RulePreset]:
        """Insert or update a preset by name and persist to disk."""
        presets = self.load_presets()
        updated = False
        for idx, existing in enumerate(presets):
            if existing.name.lower() == preset.name.lower():
                presets[idx] = preset
                updated = True
                break
        if not updated:
            presets.append(preset)
        self._write_presets(presets)
        return presets

    def delete_preset(self, name: str) -> bool:
        """Delete a preset by name (case-insensitive). Returns True if removed."""
        presets = self.load_presets()
        remaining = [p for p in presets if p.name.lower() != name.lower()]
        if len(remaining) == len(presets):
            return False
        self._write_presets(remaining)
        return True
