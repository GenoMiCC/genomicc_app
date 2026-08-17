"""Minimal file-schema validation; optional biological columns remain optional."""

REQUIRED_SAMPLE_COLUMNS = {"sample_id", "project_id"}


def validate_sample_metadata(columns: list[str]) -> None:
    missing = REQUIRED_SAMPLE_COLUMNS.difference(columns)
    if missing:
        raise ValueError(
            f"Sample metadata is missing required columns: {sorted(missing)}"
        )


def validate_wide_abundance(columns: list[str]) -> None:
    if "sample_id" not in columns:
        raise ValueError("Abundance table requires a sample_id column")
    if len(columns) < 2:
        raise ValueError("Abundance table requires at least one feature column")
