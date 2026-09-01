"""Framework-independent helpers for cross-dataset feature overview pages."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import re

import numpy as np
import pandas as pd

from src.data.dataset_catalog import safe_analysis_metadata
from src.data.discovery import dataset_file
from src.data.metadata_semantics import (
    SAMPLE_ID_ALIASES,
    categorical_metadata_columns,
    display_label,
    find_first_column,
    find_sample_id_column,
    normalize_column_name,
)
from src.data.roles import role_label
from src.data.table_schema import read_dataset_table


FEATURE_TYPE_ROLES: dict[str, tuple[str, ...]] = {
    "Metabolite": ("metabolomics", "microbe_metabolite"),
    "Species": ("microbiome", "amplicon", "wgs"),
    "Gene": ("transcriptomics", "rnaseq", "riboseq", "single_cell_transcriptomics"),
    "Protein": ("proteomics",),
    "Other": (
        "epigenomics",
        "spatial",
        "imaging",
        "immune_phenotype",
        "phenotype",
        "drug_response",
        "drug_screen",
        "treatment_response",
        "metabolic_assay",
    ),
}

ROLE_MEASUREMENT_LABELS = {
    "microbiome": "Abundance",
    "amplicon": "Abundance",
    "wgs": "Abundance",
    "metabolomics": "Intensity",
    "microbe_metabolite": "Measurement value",
    "transcriptomics": "Expression",
    "rnaseq": "Expression",
    "riboseq": "Expression",
    "single_cell_transcriptomics": "Expression",
    "proteomics": "Abundance / intensity",
}

ROLE_UNITS = {
    "microbiome": "relative_abundance",
    "amplicon": "relative_abundance",
    "wgs": "relative_abundance",
    "metabolomics": "intensity",
    "transcriptomics": "expression",
    "rnaseq": "expression",
    "riboseq": "expression",
    "single_cell_transcriptomics": "expression",
    "proteomics": "intensity",
}

CONDITION_PRIORITY_HINTS = (
    "treatment",
    "therapy",
    "regimen",
    "group",
    "condition",
    "disease",
    "diagnosis",
    "sample_type",
    "response",
    "timepoint",
    "time_point",
    "visit",
)


def normalize_feature_name(value: object) -> str:
    """Normalize only capitalization and whitespace-like separators."""
    normalized = re.sub(r"\s+", " ", str(value).strip().lower())
    return normalized


def feature_type_role_map() -> dict[str, tuple[str, ...]]:
    """Return the supported generic feature types and compatible dataset roles."""
    return {feature_type: roles for feature_type, roles in FEATURE_TYPE_ROLES.items()}


def available_feature_types(records: Iterable[dict | pd.Series]) -> list[str]:
    """Return feature types represented by at least one supplied dataset record."""
    present_roles = {
        role
        for record in records
        for role in (record.get("files", {}) or {})
    }
    return [
        feature_type
        for feature_type, roles in FEATURE_TYPE_ROLES.items()
        if present_roles.intersection(roles)
    ]


def compatible_roles_for_feature_type(feature_type: str) -> tuple[str, ...]:
    return FEATURE_TYPE_ROLES.get(feature_type, ())


def collect_available_features(
    records: Iterable[dict | pd.Series], feature_type: str
) -> pd.DataFrame:
    """Collect selectable features for a generic feature type."""
    rows = []
    for record in records:
        for role in compatible_roles_for_feature_type(feature_type):
            table = _read_role(record, role)
            if table.empty:
                continue
            if role == "microbe_metabolite":
                rows.extend(_microbe_metabolite_feature_rows(record, table))
            else:
                aliases = _feature_aliases(record, role, feature_type)
                rows.extend(_wide_feature_rows(record, role, table, aliases))

    if not rows:
        return pd.DataFrame(
            columns=[
                "feature_type",
                "feature_id",
                "feature_name",
                "feature_label",
                "normalized_feature",
                "roles",
                "datasets",
            ]
        )

    features = pd.DataFrame(rows)
    features["normalized_feature"] = features.apply(_feature_identity_key, axis=1)
    features = (
        features.groupby(["feature_type", "normalized_feature"], as_index=False)
        .agg(
            feature_id=("feature_id", _join_unique),
            feature_name=("feature_name", _join_unique),
            feature_label=("feature_label", _common_feature_label),
            roles=("role", lambda values: _join_unique(role_label(value) for value in values)),
            datasets=("dataset_id", "nunique"),
        )
        .sort_values(["feature_label", "feature_id"])
        .reset_index(drop=True)
    )
    return features


def find_feature_occurrences(
    records: Iterable[dict | pd.Series], feature_type: str, feature_query: str
) -> pd.DataFrame:
    """Return long-form measurements for datasets containing the selected feature."""
    normalized_query = normalize_feature_name(feature_query)
    rows = []
    for record in records:
        for role in compatible_roles_for_feature_type(feature_type):
            table = _read_role(record, role)
            if table.empty:
                continue
            if role == "microbe_metabolite":
                rows.extend(
                    _microbe_metabolite_measurements(record, role, table, normalized_query)
                )
            else:
                aliases = _feature_aliases(record, role, feature_type)
                rows.extend(
                    _wide_measurements(record, role, table, aliases, normalized_query)
                )
    if not rows:
        return _empty_measurements()
    result = pd.DataFrame(rows)
    result["value"] = pd.to_numeric(result["value"], errors="coerce")
    return result


def prepare_cross_dataset_measurements(
    records: Iterable[dict | pd.Series], feature_type: str, feature_query: str
) -> pd.DataFrame:
    """Alias for the page workflow: feature query to long-form measurements."""
    return find_feature_occurrences(records, feature_type, feature_query)


def summarize_occurrences(measurements: pd.DataFrame) -> dict[str, int]:
    if measurements.empty:
        return {"projects": 0, "datasets": 0, "samples": 0}
    present = measurements[measurements["value"].notna()]
    if present.empty:
        return {"projects": 0, "datasets": 0, "samples": 0}
    return {
        "projects": present["project_id"].nunique(),
        "datasets": present["dataset_id"].nunique(),
        "samples": present["sample_id"].nunique(),
    }


def extract_feature_metadata(measurements: pd.DataFrame) -> pd.DataFrame:
    """Summarize dataset-level feature metadata for display/download."""
    if measurements.empty:
        return pd.DataFrame()
    fields = [
        "project_id",
        "dataset_id",
        "dataset_name",
        "role",
        "feature_id",
        "feature_name",
        "measurement_label",
        "unit",
    ]
    return measurements[fields].drop_duplicates().sort_values(fields[:4])


def condition_summary(measurements: pd.DataFrame) -> pd.DataFrame:
    """Prepare Project -> Dataset -> Condition sample-count rows."""
    present = measurements[measurements["value"].notna()] if not measurements.empty else measurements
    if present.empty:
        return pd.DataFrame(
            columns=[
                "project_id",
                "dataset_id",
                "dataset_name",
                "condition_field",
                "condition",
                "samples",
            ]
        )
    rows = []
    for keys, group in present.groupby(
        ["project_id", "dataset_id", "dataset_name"], dropna=False
    ):
        project_id, dataset_id, dataset_name = keys
        condition_col = preferred_condition_column(group)
        if condition_col is None:
            rows.append(
                {
                    "project_id": project_id,
                    "dataset_id": dataset_id,
                    "dataset_name": dataset_name,
                    "condition_field": "Samples",
                    "condition": "Samples",
                    "samples": group["sample_id"].nunique(),
                }
            )
            continue
        for condition, condition_group in group.groupby(condition_col, dropna=False):
            label = "Missing" if pd.isna(condition) else str(condition)
            rows.append(
                {
                    "project_id": project_id,
                    "dataset_id": dataset_id,
                    "dataset_name": dataset_name,
                    "condition_field": condition_col,
                    "condition": label,
                    "samples": condition_group["sample_id"].nunique(),
                }
            )
    return pd.DataFrame(rows)


def preferred_condition_column(measurements: pd.DataFrame) -> str | None:
    excluded = _base_measurement_columns()
    candidates = categorical_metadata_columns(measurements, excluded=excluded)
    if not candidates:
        return None
    normalized = {column: normalize_column_name(column) for column in candidates}
    for hint in CONDITION_PRIORITY_HINTS:
        for column, normalized_column in normalized.items():
            if hint in normalized_column:
                return column
    return candidates[0]


def measurement_units_are_comparable(measurements: pd.DataFrame) -> bool:
    """Return true only when role labels and units are clearly the same."""
    if measurements.empty:
        return False
    units = set(measurements["unit"].dropna().astype(str))
    labels = set(measurements["measurement_label"].dropna().astype(str))
    roles = set(measurements["role"].dropna().astype(str))
    return len(units) <= 1 and len(labels) <= 1 and len(roles) <= 1


def add_within_project_scaled_value(measurements: pd.DataFrame) -> pd.DataFrame:
    """Add within-project z-scores for conservative combined comparisons."""
    data = measurements.copy()
    grouped = data.groupby(["project_id", "dataset_id", "role"])["value"]
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    data["within_project_scaled_value"] = ((data["value"] - mean) / std).fillna(0.0)
    return data


def _read_role(record: dict | pd.Series, role: str) -> pd.DataFrame:
    path = dataset_file(record, role)
    if path is None or not Path(path).exists():
        return pd.DataFrame()
    try:
        return read_dataset_table(path)
    except Exception:
        return pd.DataFrame()


def _wide_feature_rows(
    record: dict | pd.Series,
    role: str,
    table: pd.DataFrame,
    aliases: dict[str, dict[str, object]],
) -> list[dict[str, object]]:
    sample_col = find_first_column(table.columns, SAMPLE_ID_ALIASES)
    feature_cols = [column for column in table.columns if column != sample_col]
    rows = []
    for feature_id in feature_cols:
        alias = aliases.get(str(feature_id), {})
        label = str(alias.get("label") or feature_id)
        rows.append(
            {
                "feature_type": _feature_type_for_role(role),
                "feature_id": str(feature_id),
                "feature_name": str(alias.get("name") or ""),
                "feature_label": label,
                "role": role,
                "dataset_id": record.get("dataset_id", ""),
            }
        )
    return rows


def _microbe_metabolite_feature_rows(
    record: dict | pd.Series, table: pd.DataFrame
) -> list[dict[str, object]]:
    if "metabolite" not in table:
        return []
    return [
        {
            "feature_type": "Metabolite",
            "feature_id": str(value),
            "feature_name": str(value),
            "feature_label": str(value),
            "role": "microbe_metabolite",
            "dataset_id": record.get("dataset_id", ""),
        }
        for value in sorted(table["metabolite"].dropna().astype(str).unique())
    ]


def _wide_measurements(
    record: dict | pd.Series,
    role: str,
    table: pd.DataFrame,
    aliases: dict[str, dict[str, object]],
    normalized_query: str,
) -> list[dict[str, object]]:
    sample_col = find_first_column(table.columns, SAMPLE_ID_ALIASES)
    if sample_col is None:
        return []
    matching_features = [
        column
        for column in table.columns
        if column != sample_col
        and normalized_query in _normalized_aliases(column, aliases.get(str(column), {}))
    ]
    if not matching_features:
        return []

    metadata = safe_analysis_metadata(record)
    metadata_sample_col = find_sample_id_column(metadata)
    base = table[[sample_col, *matching_features]].copy()
    base[sample_col] = base[sample_col].astype(str)
    long = base.melt(
        id_vars=sample_col, var_name="feature_id", value_name="value"
    ).rename(columns={sample_col: "sample_id"})
    if metadata_sample_col is not None:
        metadata = metadata.copy()
        metadata[metadata_sample_col] = metadata[metadata_sample_col].astype(str)
        add_cols = [column for column in metadata.columns if column != metadata_sample_col]
        long = long.merge(
            metadata[[metadata_sample_col, *add_cols]].drop_duplicates(metadata_sample_col),
            left_on="sample_id",
            right_on=metadata_sample_col,
            how="left",
        )
        if metadata_sample_col != "sample_id" and metadata_sample_col in long:
            long = long.drop(columns=[metadata_sample_col])

    rows = []
    for _, row in long.iterrows():
        feature_id = str(row["feature_id"])
        alias = aliases.get(feature_id, {})
        rows.append(
            {
                **row.drop(labels=["feature_id"]).to_dict(),
                **_dataset_fields(record, role),
                "feature_id": feature_id,
                "feature_name": str(alias.get("name") or ""),
                "feature_label": str(alias.get("label") or feature_id),
                "measurement_label": ROLE_MEASUREMENT_LABELS.get(
                    role, "Measurement value"
                ),
                "unit": str(alias.get("unit") or _table_unit(table, role)),
            }
        )
    return rows


def _microbe_metabolite_measurements(
    record: dict | pd.Series, role: str, table: pd.DataFrame, normalized_query: str
) -> list[dict[str, object]]:
    if "metabolite" not in table:
        return []
    value_col = _value_column(table)
    if value_col is None:
        return []
    data = table[table["metabolite"].map(normalize_feature_name) == normalized_query].copy()
    if data.empty:
        return []
    metadata = _read_role(record, "strain_metadata")
    if not metadata.empty and "connection_id" in data and "connection_id" in metadata:
        data["connection_id"] = data["connection_id"].astype(str)
        metadata = metadata.copy()
        metadata["connection_id"] = metadata["connection_id"].astype(str)
        data = data.merge(
            metadata.drop_duplicates("connection_id"), on="connection_id", how="left"
        )
    sample_col = find_sample_id_column(data) or (
        "connection_id" if "connection_id" in data else None
    )
    if sample_col is None:
        return []
    data[sample_col] = data[sample_col].astype(str)
    rows = []
    for _, row in data.iterrows():
        rows.append(
            {
                **row.to_dict(),
                **_dataset_fields(record, role),
                "sample_id": row[sample_col],
                "feature_id": str(row["metabolite"]),
                "feature_name": str(row["metabolite"]),
                "feature_label": str(row["metabolite"]),
                "value": row[value_col],
                "measurement_label": "Measurement value",
                "unit": _table_unit(table, role),
            }
        )
    return rows


def _feature_aliases(
    record: dict | pd.Series, role: str, feature_type: str
) -> dict[str, dict[str, object]]:
    if feature_type == "Metabolite":
        return _annotation_aliases(record, "metabolite_annotations", ("metabolite_name", "name"))
    if feature_type == "Species":
        return _annotation_aliases(
            record, "taxonomy", ("species", "species_name", "taxon", "organism")
        )
    return {}


def _annotation_aliases(
    record: dict | pd.Series, role: str, name_candidates: tuple[str, ...]
) -> dict[str, dict[str, object]]:
    annotations = _read_role(record, role)
    if annotations.empty:
        return {}
    feature_col = find_first_column(
        annotations.columns,
        ("feature_id", "taxon_id", "metabolite_id", "compound_id"),
    )
    if feature_col is None:
        return {}
    name_col = find_first_column(annotations.columns, name_candidates)
    aliases = {}
    for _, row in annotations.iterrows():
        feature_id = str(row[feature_col])
        name = ""
        if name_col is not None and pd.notna(row.get(name_col)):
            name = str(row[name_col])
        label = name or feature_id
        unit = _row_unit(row)
        aliases[feature_id] = {"name": name, "label": label, "unit": unit}
    return aliases


def _row_unit(row: pd.Series) -> str | None:
    for column in ("unit", "measurement_unit", "value_unit"):
        if column in row and pd.notna(row[column]) and str(row[column]).strip():
            return str(row[column])
    return None


def _normalized_aliases(feature_id: object, alias: dict[str, object]) -> set[str]:
    values = {feature_id, alias.get("name"), alias.get("label")}
    return {normalize_feature_name(value) for value in values if value not in {None, ""}}


def _dataset_fields(record: dict | pd.Series, role: str) -> dict[str, object]:
    return {
        "project_id": record.get("project_id", ""),
        "dataset_id": record.get("dataset_id", ""),
        "dataset_name": record.get("dataset_name", record.get("dataset_id", "")),
        "role": role,
        "role_label": role_label(role),
    }


def _table_unit(table: pd.DataFrame, role: str) -> str:
    for column in ("unit", "measurement_unit", "value_unit"):
        if column in table:
            values = table[column].dropna().astype(str).unique()
            if len(values) == 1:
                return values[0]
    return ROLE_UNITS.get(role, "dataset-specific")


def _value_column(table: pd.DataFrame) -> str | None:
    for column in ("measurement_value", "value", "abundance", "intensity", "expression"):
        if column in table:
            return column
    numeric = [column for column in table.columns if pd.api.types.is_numeric_dtype(table[column])]
    return numeric[0] if numeric else None


def _feature_type_for_role(role: str) -> str:
    for feature_type, roles in FEATURE_TYPE_ROLES.items():
        if role in roles:
            return feature_type
    return "Other"


def _join_unique(values: Iterable[object]) -> str:
    unique = [str(value) for value in dict.fromkeys(values) if pd.notna(value) and str(value)]
    return ", ".join(unique)


def _common_feature_label(values: Iterable[object]) -> str:
    labels = [str(value) for value in values if pd.notna(value) and str(value)]
    if not labels:
        return ""
    return min(labels, key=len)


def _feature_identity_key(row: pd.Series) -> str:
    name = row.get("feature_name")
    if pd.notna(name) and str(name).strip():
        return normalize_feature_name(name)
    return normalize_feature_name(row.get("feature_id", ""))


def _base_measurement_columns() -> set[str]:
    return {
        "project_id",
        "dataset_id",
        "dataset_name",
        "role",
        "role_label",
        "feature_id",
        "feature_name",
        "feature_label",
        "measurement_label",
        "unit",
        "sample_id",
        "value",
        "processing_version",
    }


def _empty_measurements() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "project_id",
            "dataset_id",
            "dataset_name",
            "role",
            "role_label",
            "sample_id",
            "feature_id",
            "feature_name",
            "feature_label",
            "value",
            "measurement_label",
            "unit",
        ]
    )
