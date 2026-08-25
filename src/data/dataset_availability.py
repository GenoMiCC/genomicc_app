"""Helpers for active dataset discovery and omics availability summaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.components.dataset_structure import role_label
from src.data.discovery import dataset_file, discover_datasets


ANALYSIS_READY_ROLES = {
    "microbiome",
    "amplicon",
    "wgs",
    "metabolomics",
    "transcriptomics",
    "rnaseq",
    "riboseq",
    "proteomics",
}

DATASET_LABELS = {
    "microbiome": "16S microbiome",
    "amplicon": "Amplicon microbiome",
    "wgs": "WGS microbiome",
    "metabolomics": "Untargeted metabolomics",
    "transcriptomics": "Transcriptomics",
    "rnaseq": "RNA-seq",
    "riboseq": "Ribo-seq",
    "proteomics": "Proteomics",
}


def read_dataset_table(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path, sep="\t" if path.suffix == ".tsv" else ",")


def active_dataset_record(session_state: dict[str, Any]) -> dict | None:
    catalogue = discover_datasets()
    records = catalogue.to_dict("records") if not catalogue.empty else []
    records.extend(session_state.get("temporary_datasets", []))

    selected_dataset_id = session_state.get("selected_dataset_id") or session_state.get(
        "active_temporary_dataset_id"
    )
    if selected_dataset_id:
        for record in records:
            if record.get("dataset_id") == selected_dataset_id:
                return record

    selected_project_id = session_state.get("selected_project_id")
    if selected_project_id:
        for record in records:
            if record.get("project_id") == selected_project_id:
                return record

    for record in records:
        if record.get("dataset_id") == "example_P1_001":
            return record

    return records[0] if records else None


def dataset_availability_rows(dataset: dict | pd.Series | None) -> list[dict[str, str]]:
    if dataset is None:
        return []

    rows = []
    files = dataset.get("files", {}) or {}
    omics = dataset.get("omics", []) or []
    roles = [role for role in omics if role in files and role in ANALYSIS_READY_ROLES]

    for role in roles:
        path = dataset_file(dataset, role)
        if not path or not path.exists():
            continue
        try:
            table = read_dataset_table(path)
        except Exception:
            continue

        if table.empty:
            continue

        samples = table["sample_id"].nunique() if "sample_id" in table else len(table)
        features = max(len(table.columns) - 1, 0) if "sample_id" in table else len(table.columns)
        rows.append(
            {
                "Dataset": DATASET_LABELS.get(role, role_label(role)),
                "Samples": f"{samples:,}",
                "Features": f"{features:,}",
                "Status": "Analysis available",
            }
        )

    return rows
