"""Shared helpers for reading and describing processed table files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.discovery import dataset_file
from src.data.metadata_semantics import normalize_column_name
from src.data.roles import role_category, role_label, role_sort_key, table_dimension_text


def read_dataset_table(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".tsv":
        return pd.read_csv(path, sep="\t", float_precision="round_trip")
    return pd.read_csv(path)


def read_dataset_role(dataset: dict | pd.Series, role: str) -> pd.DataFrame | None:
    """Read a repository table or return a copy of a session's uploaded table."""
    tables = dataset.get("tables")
    if isinstance(tables, dict):
        table = tables.get(role)
        return table.copy() if table is not None else None
    path = dataset_file(dataset, role)
    return read_dataset_table(path) if path is not None and path.is_file() else None


def summarize_metadata_attributes(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in df.columns:
        series = df[col].dropna()
        if series.empty:
            rows.append(
                {
                    "Attribute": col,
                    "Type": "empty",
                    "Levels / range": "No non-missing values",
                    "Counts / summary": "0 non-missing",
                }
            )
            continue

        unique_count = series.nunique()
        non_missing = len(series)
        numeric = pd.api.types.is_numeric_dtype(series)
        parsed_dates = (
            pd.to_datetime(series, errors="coerce")
            if not numeric and "date" in col.lower()
            else None
        )

        if parsed_dates is not None and parsed_dates.notna().any():
            values = parsed_dates.dropna()
            rows.append(
                {
                    "Attribute": col,
                    "Type": "date",
                    "Levels / range": (
                        f"{values.min().date().isoformat()} -> "
                        f"{values.max().date().isoformat()}"
                    ),
                    "Counts / summary": f"{non_missing:,} non-missing values",
                }
            )
        elif numeric and unique_count > 12:
            rows.append(
                {
                    "Attribute": col,
                    "Type": "numeric",
                    "Levels / range": f"{series.min():.3g} -> {series.max():.3g}",
                    "Counts / summary": (
                        f"median {series.median():.3g}; "
                        f"{non_missing:,} non-missing values"
                    ),
                }
            )
        elif unique_count <= 12:
            counts = series.astype(str).value_counts()
            rows.append(
                {
                    "Attribute": col,
                    "Type": "categorical",
                    "Levels / range": ", ".join(counts.index),
                    "Counts / summary": " / ".join(str(x) for x in counts.values),
                }
            )
        else:
            rows.append(
                {
                    "Attribute": col,
                    "Type": "high-cardinality",
                    "Levels / range": f"{unique_count:,} unique values",
                    "Counts / summary": f"{non_missing:,} non-missing values",
                }
            )
    return pd.DataFrame(rows)


def detect_table_structure(role: str, data: pd.DataFrame) -> dict:
    """Infer preview-level table shape and identifiers without reading semantics deeply."""
    normalized_columns = {normalize_column_name(col): col for col in data.columns}
    sample_col = normalized_columns.get("sample_id")
    feature_col = (
        normalized_columns.get("feature_id")
        or normalized_columns.get("taxon_id")
        or normalized_columns.get("metabolite_id")
        or normalized_columns.get("compound_id")
    )

    if role in {"sample_metadata", "clinical_metadata"}:
        detected = "Sample-level metadata table" if sample_col else "Metadata table"
    elif role in {"taxonomy", "metabolite_annotations"}:
        detected = "Feature annotation table" if feature_col else "Annotation table"
    elif sample_col and data.shape[1] > 2:
        detected = "Wide sample-by-feature matrix"
    elif {"sample_id", "feature_id", "value"}.issubset(normalized_columns):
        detected = "Tidy long measurement table"
    elif sample_col:
        detected = "Sample-level processed table"
    else:
        detected = "General processed table"

    identifiers = []
    if sample_col:
        identifiers.append(f"sample: `{sample_col}`")
    if feature_col:
        identifiers.append(f"feature: `{feature_col}`")

    return {
        "detected": detected,
        "identifier": (
            " · ".join(identifiers) if identifiers else "identifier not detected"
        ),
    }


def dataset_file_record(row: pd.Series | dict, role: str, filename: str) -> dict:
    return {
        "role": role,
        "label": role_label(role),
        "category": role_category(role),
        "filename": filename,
    }
