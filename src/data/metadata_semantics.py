"""Shared, framework-independent helpers for interpreting metadata columns."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

MISSING_LABEL = "Missing"

ACRONYM_LABELS = {
    "auc": "AUC",
    "bmi": "BMI",
    "crc": "CRC",
    "id": "ID",
    "na": "NA",
}

SAMPLE_ID_ALIASES = (
    "sample_id",
    "specimen_id",
    "biospecimen_id",
    "stool_sample_id",
    "aliquot_id",
    "sample_identifier",
    "sample_name",
    "sample",
)
PATIENT_ID_ALIASES = (
    "patient_id",
    "participant_id",
    "subject_id",
    "person_id",
    "individual_id",
    "pat_id",
    "donor_id",
    "host_id",
)
TREATMENT_ALIASES = (
    "treatment_id",
    "treatment",
    "treatment_group",
    "therapy_regimen",
    "treatment_status",
    "drug_id",
    "drug",
    "regimen",
    "therapy",
)
TIME_ALIASES = (
    "collection_date",
    "sample_collection_date",
    "sampling_date",
    "sample_date",
    "specimen_date",
    "date_stool_sample",
    "time_point",
    "visit",
    "day",
    "days_from_treatment_start",
)
SAMPLE_TYPE_ALIASES = (
    "sample_type",
    "specimen_type",
    "biospecimen_type",
    "material",
    "matrix",
)
CONTROL_ALIASES = (
    "control_type",
    "control_group",
    "reference_group",
    "baseline_group",
)

TECHNICAL_COLUMNS = {
    "sample_id",
    "specimen_id",
    "biospecimen_id",
    "stool_sample_id",
    "aliquot_id",
    "pat_id",
    "patient_id",
    "participant_id",
    "subject_id",
    "person_id",
    "individual_id",
    "donor_id",
    "host_id",
}


def normalize_column_name(name: str) -> str:
    return (
        str(name).strip().lower().replace("-", "_").replace(" ", "_").replace(".", "_")
    )


def find_first_column(columns: Iterable[str], candidates: Iterable[str]) -> str | None:
    by_normalized = {normalize_column_name(column): column for column in columns}
    for candidate in candidates:
        found = by_normalized.get(normalize_column_name(candidate))
        if found is not None:
            return found
    return None


def find_keyword_column(columns: Iterable[str], keywords: Iterable[str]) -> str | None:
    for column in columns:
        normalized = normalize_column_name(column)
        if any(keyword in normalized for keyword in keywords):
            return column
    return None


def find_sample_id_column(metadata: pd.DataFrame) -> str | None:
    return find_first_column(metadata.columns, SAMPLE_ID_ALIASES)


def find_patient_id_column(metadata: pd.DataFrame) -> str | None:
    return find_first_column(metadata.columns, PATIENT_ID_ALIASES) or find_keyword_column(
        metadata.columns, ("patient", "subject", "participant", "donor")
    )


def find_treatment_column(metadata: pd.DataFrame) -> str | None:
    return find_first_column(metadata.columns, TREATMENT_ALIASES) or find_keyword_column(
        metadata.columns, ("treatment", "therapy", "regimen")
    )


def find_time_column(metadata: pd.DataFrame) -> str | None:
    return find_first_column(metadata.columns, TIME_ALIASES) or find_keyword_column(
        metadata.columns, ("date", "time", "visit", "day")
    )


def find_sample_type_column(metadata: pd.DataFrame) -> str | None:
    return find_first_column(metadata.columns, SAMPLE_TYPE_ALIASES)


def find_control_column(metadata: pd.DataFrame) -> str | None:
    return find_first_column(metadata.columns, CONTROL_ALIASES)


def display_label(value: str) -> str:
    source_labels = {
        "_clinical_md": "Clinical metadata",
        "_sample_md": "Sample metadata",
    }
    source_label = None
    label_value = str(value)
    for suffix, label in source_labels.items():
        if label_value.endswith(suffix):
            label_value = label_value[: -len(suffix)]
            source_label = label
            break

    words = label_value.replace("_", " ").split()
    label = " ".join(ACRONYM_LABELS.get(word.lower(), word.title()) for word in words)
    if source_label:
        return f"{label} ({source_label})"
    return label


def classify_metadata_column(
    metadata: pd.DataFrame,
    column: str,
    *,
    max_unique: int = 30,
) -> str:
    """Classify a metadata field for generic plotting/filter controls."""
    if column not in metadata:
        return "missing"
    values = metadata[column].dropna()
    if values.empty:
        return "empty"
    unique = values.nunique()
    if "date" in normalize_column_name(column) and pd.to_datetime(
        values, errors="coerce"
    ).notna().any():
        return "date"
    if pd.api.types.is_numeric_dtype(values):
        numeric = pd.to_numeric(values, errors="coerce").dropna()
        is_binary = numeric.nunique() <= 2 and set(numeric.unique()).issubset({0, 1})
        if is_binary:
            return "binary"
        if numeric.nunique() > 1 or pd.api.types.is_float_dtype(numeric):
            return "numeric"
    if unique <= max_unique:
        return "categorical"
    return "high_cardinality"


def categorical_metadata_columns(
    metadata: pd.DataFrame,
    excluded: set[str] | None = None,
    max_unique: int = 30,
) -> list[str]:
    excluded = excluded or set()
    return [
        column
        for column in metadata.columns
        if column not in excluded
        and classify_metadata_column(metadata, column, max_unique=max_unique)
        == "categorical"
    ]


def numeric_metadata_columns(
    metadata: pd.DataFrame,
    excluded: set[str] | None = None,
) -> list[str]:
    excluded = excluded or set()
    return [
        column
        for column in metadata.columns
        if column not in excluded and classify_metadata_column(metadata, column) == "numeric"
    ]


def get_usable_metadata_columns(
    metadata: pd.DataFrame,
    *,
    excluded: set[str] | None = None,
    include_technical: bool = False,
    max_unique: int = 30,
) -> list[str]:
    excluded = set(excluded or set())
    if not include_technical:
        excluded |= {
            column
            for column in metadata.columns
            if normalize_column_name(column) in TECHNICAL_COLUMNS
        }
    return [
        column
        for column in metadata.columns
        if column not in excluded
        and classify_metadata_column(metadata, column, max_unique=max_unique)
        in {"categorical", "numeric", "date", "binary"}
    ]
