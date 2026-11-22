from __future__ import annotations
import pandas as pd
import streamlit as st
from src.data.loaders import load_table
from src.data.metadata_semantics import (
    CONTROL_ALIASES,
    PATIENT_ID_ALIASES,
    SAMPLE_TYPE_ALIASES,
    TIME_ALIASES,
    TREATMENT_ALIASES,
)


def global_filters(
    samples: pd.DataFrame | None = None,
    omics_options: list[str] | None = None,
) -> dict[str, list[str]]:
    samples = load_table("samples") if samples is None else samples
    projects = load_table("projects")
    experiments = load_table("experiments")
    st.sidebar.header("Global filters")
    choices = {}
    if "project_id" in projects:
        choices["project_id"] = projects.project_id.tolist()
    if "experiment_id" in experiments:
        choices["experiment_id"] = experiments.experiment_id.tolist()
    filter_candidates = (
        PATIENT_ID_ALIASES
        + SAMPLE_TYPE_ALIASES
        + TREATMENT_ALIASES
        + CONTROL_ALIASES
        + TIME_ALIASES
    )
    for column in dict.fromkeys(filter_candidates):
        if column in samples:
            values = sorted(samples[column].dropna().astype(str).unique())
            if values:
                choices[column] = values
    if omics_options is not None:
        choices["omics_type"] = omics_options
    else:
        omics = load_table("omics_datasets")
        if "omics_type" in omics:
            choices["omics_type"] = omics.omics_type.tolist()
    selected = {}
    for key, options in choices.items():
        selected[key] = st.sidebar.multiselect(
            key.replace("_", " ").title(), options, default=options, key=f"global_{key}"
        )
    st.session_state["global_filters"] = selected
    return selected


def filtered_metadata(
    filters: dict[str, list[str]],
    metadata: pd.DataFrame | None = None,
    dataset_id: str | None = None,
) -> pd.DataFrame:
    d = load_table("samples") if metadata is None else metadata.copy()
    selected_sample_ids = st.session_state.get("selected_sample_ids")
    selected_dataset_id = dataset_id or st.session_state.get("selected_dataset_id")
    if selected_dataset_id and selected_sample_ids and "sample_id" in d:
        d = d[d["sample_id"].astype(str).isin(selected_sample_ids)]
    for col, values in filters.items():
        if col in d and values:
            d = d[d[col].isin(values)]
    return d
