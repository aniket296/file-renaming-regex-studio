"""Unit tests for the composable rule engine, case transforms, and metadata/EXIF tokens."""

from __future__ import annotations

from pathlib import Path

from src.core.metadata_reader import FileMetadata, read_file_metadata
from src.core.rule_engine import apply_case_mode, evaluate_pipeline, expand_tokens
from src.models.rename_rule import CaseMode, RenameRule, RuleType
from src.models.rename_transaction import ConflictType


def test_regex_capture_group_replacement_dollar_and_backslash(tmp_path: Path) -> None:
    f1 = tmp_path / "2025-08-14_Invoice_99.pdf"
    f1.write_text("pdf", encoding="utf-8")

    rule_dollar = RenameRule(
        rule_type=RuleType.REGEX_REPLACE,
        pattern=r"^(\d{4}-\d{2}-\d{2})_(\w+)_(\d+)$",
        replacement=r"$2_$3_$1",
    )
    items, err = evaluate_pipeline([str(f1)], [rule_dollar])
    assert err is None
    assert items[0].proposed_name == "Invoice_99_2025-08-14.pdf"

    rule_backslash = RenameRule(
        rule_type=RuleType.REGEX_REPLACE,
        pattern=r"^(\d{4}-\d{2}-\d{2})_(\w+)_(\d+)$",
        replacement=r"\2-\1",
    )
    items2, err2 = evaluate_pipeline([str(f1)], [rule_backslash])
    assert err2 is None
    assert items2[0].proposed_name == "Invoice-2025-08-14.pdf"


def test_case_transforms() -> None:
    raw = "MyVacationPhoto_2025-01"
    assert apply_case_mode(raw, CaseMode.SNAKE_CASE) == "my_vacation_photo_2025_01"
    assert apply_case_mode(raw, CaseMode.KEBAB_CASE) == "my-vacation-photo-2025-01"
    assert apply_case_mode(raw, CaseMode.CAMEL_CASE) == "myVacationPhoto202501"
    assert apply_case_mode(raw, CaseMode.UPPER) == "MYVACATIONPHOTO_2025-01"
    assert apply_case_mode(raw, CaseMode.LOWER) == "myvacationphoto_2025-01"
    assert apply_case_mode("hello_world-test", CaseMode.TITLE) == "Hello World Test"


def test_rule_chaining_order_and_auto_numbering(tmp_path: Path) -> None:
    files = []
    for name in ["Photo [RAW] A.jpg", "Photo [RAW] B.jpg", "Photo [RAW] C.jpg"]:
        p = tmp_path / name
        p.write_text("data", encoding="utf-8")
        files.append(str(p))

    rules = [
        RenameRule(
            rule_type=RuleType.REGEX_REPLACE,
            pattern=r"\[RAW\]",
            replacement="",
        ),
        RenameRule(
            rule_type=RuleType.CASE_TRANSFORM,
            case_mode=CaseMode.SNAKE_CASE,
        ),
        RenameRule(
            rule_type=RuleType.AUTO_NUMBER,
            start_number=10,
            step=5,
            zero_pad=3,
        ),
        RenameRule(
            rule_type=RuleType.CHANGE_EXT,
            new_extension="webp",
        ),
    ]

    items, err = evaluate_pipeline(files, rules)
    assert err is None
    assert [i.proposed_name for i in items] == [
        "photo_a_010.webp",
        "photo_b_015.webp",
        "photo_c_020.webp",
    ]


def test_exif_date_and_parent_token_injection(exif_jpeg_file: Path) -> None:
    meta = read_file_metadata(str(exif_jpeg_file))
    assert meta.exif_date == "2025-08-14"
    assert meta.parent_folder == "TokyoPhotos"

    rules = [
        RenameRule(
            rule_type=RuleType.REGEX_REPLACE,
            pattern=r"\s*\[RAW\]",
            replacement="",
        ),
        RenameRule(
            rule_type=RuleType.CASE_TRANSFORM,
            case_mode=CaseMode.SNAKE_CASE,
        ),
        RenameRule(
            rule_type=RuleType.PREFIX_SUFFIX,
            prefix="{EXIF_Date}_{Parent}_",
            suffix="_{Ext}",
        ),
    ]

    items, err = evaluate_pipeline([str(exif_jpeg_file)], rules)
    assert err is None
    assert items[0].proposed_name == "2025-08-14_TokyoPhotos_img_4821_jpg.jpg"


def test_expand_tokens_all_placeholders() -> None:
    meta = FileMetadata(
        parent_folder="Invoices",
        modified_date="2026-03-10",
        modified_time="14-22-05",
        exif_date="2025-08-14",
        extension=".pdf",
    )
    rendered = expand_tokens(
        "{Date}_{Time}_{EXIF_Date}_{Parent}_{Counter}_{Ext}",
        metadata=meta,
        counter_val=7,
        zero_pad=4,
    )
    assert rendered == "2026-03-10_14-22-05_2025-08-14_Invoices_0007_pdf"


def test_disabled_rule_is_skipped(tmp_path: Path) -> None:
    p = tmp_path / "SampleFile.txt"
    p.write_text("x", encoding="utf-8")

    rules = [
        RenameRule(
            rule_type=RuleType.CASE_TRANSFORM,
            case_mode=CaseMode.UPPER,
            enabled=False,
        ),
        RenameRule(
            rule_type=RuleType.PREFIX_SUFFIX,
            prefix="ok_",
            enabled=True,
        ),
    ]
    items, err = evaluate_pipeline([str(p)], rules)
    assert err is None
    assert items[0].proposed_name == "ok_SampleFile.txt"


def test_invalid_regex_reports_error_gracefully(tmp_path: Path) -> None:
    p = tmp_path / "hello.txt"
    p.write_text("x", encoding="utf-8")

    bad_rule = RenameRule(
        rule_type=RuleType.REGEX_REPLACE,
        pattern=r"(unclosed_group",
        replacement="fixed",
    )
    items, err = evaluate_pipeline([str(p)], [bad_rule])
    assert err is not None
    assert "invalid regex" in err.lower()
    assert len(items) == 1
    assert items[0].conflict == ConflictType.REGEX_ERROR
    assert items[0].is_blocking is True
