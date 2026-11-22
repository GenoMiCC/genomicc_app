"""Non-UI helpers for upload table mapping, summaries, and status text."""

from __future__ import annotations

import pandas as pd

from src.data.ingestion import normalize_abundance
from src.data.metadata_semantics import (
    PATIENT_ID_ALIASES,
    SAMPLE_ID_ALIASES,
    normalize_column_name,
)
from src.data.roles import role_label

IDENTIFIER_CANDIDATES = {
    "sample_id": {*SAMPLE_ID_ALIASES, "sampleid"},
    "feature_id": {
        "feature_id",
        "featureid",
        "feature",
        "taxon_id",
        "otu_id",
        "asv_id",
        "metabolite_id",
        "compound_id",
    },
    "pat_id": {*PATIENT_ID_ALIASES, "patient"},
}


def invalid_report(message: str) -> dict:
    return {
        "valid": False,
        "errors": [message],
        "warnings": [],
        "information": [],
        "overlap": {},
        "capabilities": {},
        "tables": {},
    }


def detect_identifier_column(df: pd.DataFrame, canonical: str) -> str | None:
    normalized = {normalize_column_name(col): col for col in df.columns}
    for candidate in IDENTIFIER_CANDIDATES[canonical]:
        if candidate in normalized:
            return normalized[candidate]
    if canonical == "sample_id":
        for col in df.columns:
            lowered = normalize_column_name(col)
            if "sample" in lowered and df[col].nunique(dropna=True) >= 1:
                return col
    if canonical == "feature_id":
        for col in df.columns:
            lowered = normalize_column_name(col)
            if "feature" in lowered or "taxon" in lowered or "metabolite" in lowered:
                return col
    return None


def detect_upload_table_structure(role: str, df: pd.DataFrame) -> dict:
    """Return upload-specific table diagnostics used by mapping controls."""
    sample_col = detect_identifier_column(df, "sample_id")
    feature_col = detect_identifier_column(df, "feature_id")
    numeric_cols = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]
    tidy = (
        sample_col is not None
        and feature_col is not None
        and "value" in {normalize_column_name(col) for col in df.columns}
    )
    wide = sample_col is not None and len(numeric_cols) >= 1 and not tidy
    if role in {"taxonomy", "metabolite_annotations", "drug_metadata"}:
        interpretation = "Annotation / lookup table"
    elif tidy:
        interpretation = "Tidy sample-feature-value table"
    elif wide:
        interpretation = "Wide abundance / feature matrix"
    elif sample_col:
        interpretation = "Sample-level metadata table"
    else:
        interpretation = "General processed table"
    return {
        "rows": df.shape[0],
        "columns": df.shape[1],
        "sample_col": sample_col,
        "feature_col": feature_col,
        "numeric_features": len([col for col in numeric_cols if col != sample_col]),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_columns": int(pd.Index(df.columns).duplicated().sum()),
        "interpretation": interpretation,
    }


def rename_identifier(df: pd.DataFrame, source_col: str | None, canonical: str):
    if source_col is None or source_col == canonical:
        return df.copy()
    if source_col not in df.columns:
        return df.copy()
    if canonical in df.columns and source_col != canonical:
        return df.copy()
    return df.rename(columns={source_col: canonical}).copy()


def value_column(df: pd.DataFrame) -> str | None:
    for col in df.columns:
        if normalize_column_name(col) == "value":
            return col
    return None


def normalize_sample_table(df: pd.DataFrame, sample_col: str | None) -> pd.DataFrame:
    return rename_identifier(df, sample_col, "sample_id")


def normalize_feature_table(
    df: pd.DataFrame,
    sample_col: str | None,
    role: str,
) -> pd.DataFrame:
    table = rename_identifier(df, sample_col, "sample_id")
    feature_col = detect_identifier_column(table, "feature_id")
    detected_value_col = value_column(table)
    if feature_col and detected_value_col and "sample_id" in table.columns:
        table = table.rename(
            columns={feature_col: "feature_id", detected_value_col: "value"}
        )
        table = normalize_abundance(table)
    if role in {"taxonomy", "metabolite_annotations"}:
        feature_col = detect_identifier_column(table, "feature_id")
        table = rename_identifier(table, feature_col, "feature_id")
    return table


def safe_analysis_metadata_from_tables(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    metadata = tables.get("sample_metadata", pd.DataFrame()).copy()
    if metadata.empty or "sample_id" not in metadata:
        return pd.DataFrame()
    metadata["sample_id"] = metadata["sample_id"].astype(str)
    metadata = metadata.drop_duplicates("sample_id")

    clinical = tables.get("clinical_metadata")
    if clinical is None or clinical.empty:
        return metadata
    clinical = clinical.copy()
    if "sample_id" in clinical:
        clinical["sample_id"] = clinical["sample_id"].astype(str)
        if not clinical["sample_id"].duplicated().any():
            add_cols = [
                col
                for col in clinical.columns
                if col not in metadata.columns and col != "sample_id"
            ]
            if add_cols:
                metadata = metadata.merge(
                    clinical[["sample_id", *add_cols]], on="sample_id", how="left"
                )
    if "pat_id" in metadata and "pat_id" in clinical:
        patient_cols = []
        for col in clinical.columns:
            if col in metadata.columns or col in {"sample_id", "pat_id"}:
                continue
            values_per_patient = clinical.groupby("pat_id")[col].nunique(dropna=True)
            if values_per_patient.le(1).all():
                patient_cols.append(col)
        if patient_cols:
            patient_table = clinical[["pat_id", *patient_cols]].drop_duplicates("pat_id")
            metadata = metadata.merge(patient_table, on="pat_id", how="left")
    return metadata


def eligible_filter_columns(metadata: pd.DataFrame) -> list[str]:
    eligible = []
    for col in metadata.columns:
        if col == "sample_id":
            continue
        series = metadata[col].dropna()
        if series.empty:
            continue
        unique_count = series.nunique()
        if "id" in col.lower() and unique_count > 20:
            continue
        if pd.api.types.is_numeric_dtype(series):
            eligible.append(col)
        elif "date" in col.lower():
            eligible.append(col)
        elif unique_count <= 30:
            eligible.append(col)
    return eligible


def selected_data_summary_from_tables(
    tables: dict[str, pd.DataFrame], selected_sample_ids: set[str]
) -> pd.DataFrame:
    rows = []
    selected_count = len(selected_sample_ids)
    for role, table in tables.items():
        if "sample_id" in table.columns:
            available = set(table["sample_id"].astype(str)) & selected_sample_ids
            rows.append(
                {
                    "Data layer": role_label(role),
                    "Samples available": f"{len(available):,} / {selected_count:,}",
                    "Features / attributes": max(table.shape[1] - 1, 0),
                }
            )
        else:
            rows.append(
                {
                    "Data layer": role_label(role),
                    "Samples available": "Reference table",
                    "Features / attributes": table.shape[1],
                }
            )
    return pd.DataFrame(rows)


def feature_mapping_summary(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    microbiome_features = set()
    for role in ["microbiome", "amplicon", "wgs"]:
        table = tables.get(role)
        if table is not None and "sample_id" in table.columns:
            microbiome_features |= {str(col) for col in table.columns if col != "sample_id"}
    taxonomy = tables.get("taxonomy")
    if microbiome_features and taxonomy is not None and "feature_id" in taxonomy:
        annotated = set(taxonomy["feature_id"].astype(str))
        rows.append(
            {
                "Connection": "Microbiome features → taxonomy",
                "Matched": len(microbiome_features & annotated),
                "Expected": len(microbiome_features),
                "Unmatched": len(microbiome_features - annotated),
                "Severity": "Warning" if microbiome_features - annotated else "Valid",
            }
        )

    metabolomics = tables.get("metabolomics")
    annotations = tables.get("metabolite_annotations")
    if (
        metabolomics is not None
        and "sample_id" in metabolomics.columns
        and annotations is not None
        and "feature_id" in annotations
    ):
        metabolite_features = {str(col) for col in metabolomics.columns if col != "sample_id"}
        annotated = set(annotations["feature_id"].astype(str))
        rows.append(
            {
                "Connection": "Metabolomics features → metabolite annotations",
                "Matched": len(metabolite_features & annotated),
                "Expected": len(metabolite_features),
                "Unmatched": len(metabolite_features - annotated),
                "Severity": "Warning" if metabolite_features - annotated else "Valid",
            }
        )
    return pd.DataFrame(rows)


def omics_feature_summary(tables: dict[str, pd.DataFrame]) -> str:
    parts = []
    for role in ["microbiome", "amplicon", "wgs", "metabolomics", "proteomics"]:
        table = tables.get(role)
        if table is not None and "sample_id" in table.columns:
            parts.append(
                f"{max(table.shape[1] - 1, 0):,} {role_label(role).lower()} features"
            )
    return ", ".join(parts)


def validation_status_message(report: dict) -> str:
    overlap = report.get("overlap") or {}
    connected = overlap.get("connected_samples", 0)
    tables = report.get("tables", {})
    feature_text = omics_feature_summary(tables)
    limitations = len(report.get("warnings", []))
    if limitations:
        return (
            f"✓ Dataset valid for analysis with {limitations} limitation"
            f"{'s' if limitations != 1 else ''}: {connected:,} connected samples"
            + (f" and {feature_text}." if feature_text else ".")
        )
    return f"✓ Dataset valid for analysis: {connected:,} connected samples" + (
        f" and {feature_text}." if feature_text else "."
    )
