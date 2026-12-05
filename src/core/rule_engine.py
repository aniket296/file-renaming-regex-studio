"""Composable multi-step renaming rule engine with regex and metadata token support."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Optional

from src.core.metadata_reader import FileMetadata, read_file_metadata
from src.models.rename_rule import CaseMode, RenameRule, RuleType
from src.models.rename_transaction import ConflictType, FilePreviewItem

_DOLLAR_GROUP_RE = re.compile(r"\$(\d+)")
_WORD_SPLIT_RE = re.compile(r"[_\-\s.]+")
_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def expand_tokens(
    template: str,
    metadata: FileMetadata,
    counter_val: int,
    zero_pad: int = 3,
) -> str:
    """Replace dynamic metadata and counter tokens in a template string."""
    if "{" not in template:
        return template

    pad = max(1, zero_pad)
    replacements = {
        "{Date}": metadata.modified_date,
        "{Time}": metadata.modified_time,
        "{Parent}": metadata.parent_folder,
        "{Ext}": metadata.extension.lstrip("."),
        "{EXIF_Date}": metadata.exif_date or metadata.modified_date,
        "{Counter}": str(counter_val).zfill(pad),
    }
    result = template
    for token, value in replacements.items():
        if token in result:
            result = result.replace(token, value)
    return result


def _split_words(text: str) -> list[str]:
    """Split an arbitrary filename fragment into normalized word tokens."""
    if not text:
        return []
    separated = _CAMEL_BOUNDARY_RE.sub(" ", text)
    return [part for part in _WORD_SPLIT_RE.split(separated) if part]


def apply_case_mode(text: str, mode: CaseMode) -> str:
    """Transform a string according to the specified CaseMode."""
    if not text:
        return text

    if mode == CaseMode.LOWER:
        return text.lower()
    if mode == CaseMode.UPPER:
        return text.upper()
    if mode == CaseMode.TITLE:
        words = _split_words(text)
        return " ".join(w.capitalize() for w in words) if words else text.title()
    if mode == CaseMode.SNAKE_CASE:
        words = _split_words(text)
        return "_".join(w.lower() for w in words) if words else text.lower()
    if mode == CaseMode.KEBAB_CASE:
        words = _split_words(text)
        return "-".join(w.lower() for w in words) if words else text.lower()
    if mode == CaseMode.CAMEL_CASE:
        words = _split_words(text)
        if not words:
            return text.lower()
        return words[0].lower() + "".join(w.capitalize() for w in words[1:])
    return text


def _normalize_regex_replacement(replacement: str) -> str:
    """Convert JS/PCRE-style $1 backreferences into Python re.sub \\g<1> syntax."""
    return _DOLLAR_GROUP_RE.sub(r"\\g<\1>", replacement)


def validate_regex_rules(
    rules: list[RenameRule],
) -> tuple[dict[str, re.Pattern[str]], Optional[str]]:
    """Pre-compile all enabled REGEX_REPLACE rules and return any syntax error."""
    compiled: dict[str, re.Pattern[str]] = {}
    for idx, rule in enumerate(rules, start=1):
        if not rule.enabled or rule.rule_type != RuleType.REGEX_REPLACE:
            continue
        if not rule.pattern:
            continue
        flags = 0 if rule.case_sensitive else re.IGNORECASE
        try:
            compiled[rule.rule_id] = re.compile(rule.pattern, flags)
        except re.error as exc:
            return compiled, f"Rule #{idx} invalid regex '{rule.pattern}': {exc}"
    return compiled, None


def _apply_single_rule(
    stem: str,
    ext: str,
    rule: RenameRule,
    metadata: FileMetadata,
    file_index: int,
    compiled_regex: dict[str, re.Pattern[str]],
) -> tuple[str, str]:
    """Apply one enabled RenameRule to (stem, ext) and return updated (stem, ext)."""
    if rule.rule_type == RuleType.CHANGE_EXT:
        cleaned = rule.new_extension.strip().lstrip(".")
        return stem, f".{cleaned}" if cleaned else ""

    counter_val = rule.start_number + (file_index * rule.step)
    target = f"{stem}{ext}" if rule.apply_to_extension else stem

    if rule.rule_type == RuleType.REGEX_REPLACE:
        regex = compiled_regex.get(rule.rule_id)
        if regex is not None:
            expanded_rep = expand_tokens(
                rule.replacement, metadata, counter_val, rule.zero_pad
            )
            py_rep = _normalize_regex_replacement(expanded_rep)
            target = regex.sub(py_rep, target)

    elif rule.rule_type == RuleType.FIND_REPLACE:
        if rule.pattern:
            expanded_rep = expand_tokens(
                rule.replacement, metadata, counter_val, rule.zero_pad
            )
            if rule.case_sensitive:
                target = target.replace(rule.pattern, expanded_rep)
            else:
                target = re.sub(
                    re.escape(rule.pattern),
                    lambda _: expanded_rep,
                    target,
                    flags=re.IGNORECASE,
                )

    elif rule.rule_type == RuleType.CASE_TRANSFORM:
        target = apply_case_mode(target, rule.case_mode)

    elif rule.rule_type == RuleType.PREFIX_SUFFIX:
        exp_prefix = expand_tokens(rule.prefix, metadata, counter_val, rule.zero_pad)
        exp_suffix = expand_tokens(rule.suffix, metadata, counter_val, rule.zero_pad)
        target = f"{exp_prefix}{target}{exp_suffix}"

    elif rule.rule_type == RuleType.AUTO_NUMBER:
        padded = str(counter_val).zfill(max(1, rule.zero_pad))
        if rule.prefix or rule.suffix:
            exp_prefix = expand_tokens(rule.prefix, metadata, counter_val, rule.zero_pad)
            exp_suffix = expand_tokens(rule.suffix, metadata, counter_val, rule.zero_pad)
            if "{Counter}" in rule.prefix or "{Counter}" in rule.suffix:
                target = f"{exp_prefix}{target}{exp_suffix}"
            else:
                target = f"{exp_prefix}{target}{exp_suffix}_{padded}"
        else:
            target = f"{target}_{padded}"

    if rule.apply_to_extension:
        # Preserve split between stem and extension for downstream rules.
        if "." in target and not target.startswith("."):
            new_stem, new_ext = target.rsplit(".", 1)
            return new_stem, f".{new_ext}"
        return target, ""

    return target, ext


def evaluate_pipeline(
    file_paths: list[str],
    rules: list[RenameRule],
) -> tuple[list[FilePreviewItem], Optional[str]]:
    """Evaluate an ordered list of RenameRules across file_paths without touching disk."""
    compiled_regex, regex_error = validate_regex_rules(rules)
    items: list[FilePreviewItem] = []

    if regex_error is not None:
        for raw_path in file_paths:
            path = Path(raw_path)
            items.append(
                FilePreviewItem(
                    source_path=str(path),
                    parent_dir=str(path.parent),
                    original_name=path.name,
                    proposed_name=path.name,
                    target_path=str(path),
                    conflict=ConflictType.REGEX_ERROR,
                    conflict_message=regex_error,
                    is_changed=False,
                )
            )
        return items, regex_error

    enabled_rules = [r for r in rules if r.enabled]

    for idx, raw_path in enumerate(file_paths):
        path = Path(raw_path)
        metadata = read_file_metadata(str(path))
        stem = path.stem
        ext = path.suffix

        for rule in enabled_rules:
            stem, ext = _apply_single_rule(
                stem=stem,
                ext=ext,
                rule=rule,
                metadata=metadata,
                file_index=idx,
                compiled_regex=compiled_regex,
            )

        proposed_name = f"{stem}{ext}"
        target_path = str(path.parent / proposed_name)
        is_changed = proposed_name != path.name

        items.append(
            FilePreviewItem(
                source_path=str(path),
                parent_dir=str(path.parent),
                original_name=path.name,
                proposed_name=proposed_name,
                target_path=target_path,
                conflict=ConflictType.NONE if is_changed else ConflictType.UNCHANGED,
                conflict_message="",
                is_changed=is_changed,
            )
        )

    return items, None
