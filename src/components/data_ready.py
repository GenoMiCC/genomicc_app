"""Shared rendering helpers for analysis-ready data summaries."""

from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import streamlit as st

from src.components.dataset_structure import role_category, role_label

DISPLAY_COLUMNS = [
    "Data layer",
    "File role",
    "Samples available",
    "Features / attributes",
    "File",
]

ROLE_PRIORITY = {
    "sample_metadata": 0,
    "microbiome": 10,
    "amplicon": 11,
    "wgs": 12,
    "metabolomics": 20,
    "transcriptomics": 25,
    "rnaseq": 26,
    "riboseq": 27,
    "single_cell_transcriptomics": 28,
    "proteomics": 29,
    "clinical_metadata": 30,
    "taxonomy": 40,
    "metabolite_annotations": 50,
    "drug_metadata": 60,
    "drug_response": 70,
    "drug_screen": 71,
    "treatment_response": 72,
    "candidate_genes": 80,
    "validation_evidence": 81,
    "species_assays": 82,
    "enzyme_assays": 83,
    "animals": 84,
    "animal_measurements": 85,
}


def feature_or_attribute_count(role: str, table: pd.DataFrame) -> int:
    if "sample_id" in table.columns:
        return max(table.shape[1] - 1, 0)
    if "feature_id" in table.columns:
        return max(table.shape[1] - 1, 0)
    return table.shape[1]


def sample_ids(table: pd.DataFrame) -> set[str]:
    if "sample_id" not in table.columns:
        return set()
    return set(table["sample_id"].dropna().astype(str))


def build_data_ready_rows(
    *,
    records: list[dict],
    selected_sample_ids: set[str],
    table_loader: Callable[[str], pd.DataFrame | None],
) -> pd.DataFrame:
    selected_count = len(selected_sample_ids)
    rows = []
    for record in records:
        role = record["role"]
        table = table_loader(role)
        if table is None:
            continue

        ids = sample_ids(table)
        if ids:
            available = ids & selected_sample_ids
            coverage_status = "full" if len(available) == selected_count else "partial"
            samples_available = f"{len(available):,} / {selected_count:,}"
        else:
            coverage_status = "reference"
            samples_available = "-"

        rows.append(
            {
                "Data layer": record.get("category", role_category(role)),
                "File role": record.get("label", role_label(role)),
                "Samples available": samples_available,
                "Features / attributes": feature_or_attribute_count(role, table),
                "File": record.get("filename", role),
                "_coverage_status": coverage_status,
                "_sort": ROLE_PRIORITY.get(role, 999),
                "_role": role,
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=[*DISPLAY_COLUMNS, "_coverage_status", "_sort", "_role"]
        )
    return pd.DataFrame(rows).sort_values(["_sort", "Data layer", "File role"])


def style_data_ready_rows(rows: pd.DataFrame):
    display = rows[DISPLAY_COLUMNS].copy()
    statuses = rows["_coverage_status"].tolist()

    def row_style(row):
        position = display.index.get_loc(row.name)
        status = statuses[position]
        if status == "full":
            color = "background-color: #A7C7E7"
        elif status == "partial":
            color = "background-color: #D6E4F0"
        else:
            color = "background-color: #F3F4F6"
        return [color for _ in row]

    return display.style.apply(row_style, axis=1)


def render_data_ready_table(rows: pd.DataFrame) -> None:
    if rows.empty:
        st.info("No analysis-ready tables are available for the selected cohort.")
        return
    st.dataframe(
        style_data_ready_rows(rows),
        use_container_width=True,
        hide_index=True,
    )


def selected_layer_ids(
    tables: dict[str, pd.DataFrame],
    roles: list[str],
    selected_sample_ids: set[str],
) -> set[str]:
    ids = set()
    for role in roles:
        table = tables.get(role)
        if table is not None:
            ids |= sample_ids(table)
    return ids & selected_sample_ids


def analysis_intersection_messages(
    tables: dict[str, pd.DataFrame],
    selected_sample_ids: set[str],
) -> list[str]:
    messages = []
    microbiome_ids = selected_layer_ids(
        tables, ["microbiome", "amplicon", "wgs"], selected_sample_ids
    )
    metabolomics_ids = selected_layer_ids(tables, ["metabolomics"], selected_sample_ids)
    clinical_ids = selected_layer_ids(
        tables, ["clinical_metadata"], selected_sample_ids
    )

    if microbiome_ids and metabolomics_ids:
        shared = microbiome_ids & metabolomics_ids
        messages.append(
            f"Microbiome × Metabolomics: {len(shared):,} shared samples will be used "
            "for multi-omics analysis."
        )
    if clinical_ids:
        messages.append(
            f"Clinical-linked analyses: {len(clinical_ids):,} selected samples have "
            "clinical metadata."
        )
    return messages
