from __future__ import annotations
import pandas as pd
import streamlit as st
from src.data.loaders import load_table


def global_filters() -> dict[str, list[str]]:
    samples = load_table("samples")
    projects = load_table("projects")
    experiments = load_table("experiments")
    st.sidebar.header("Global filters")
    choices = {
        "project_id": projects.project_id.tolist(),
        "experiment_id": experiments.experiment_id.tolist(),
        "donor_id": sorted(samples.donor_id.dropna().unique()),
        "treatment_id": sorted(samples.treatment_id.dropna().unique()),
        "control_type": sorted(samples.control_type.dropna().unique()),
        "time_point": sorted(samples.time_point.dropna().unique()),
        "omics_type": load_table("omics_datasets").omics_type.tolist(),
    }
    selected = {}
    for key, options in choices.items():
        selected[key] = st.sidebar.multiselect(
            key.replace("_", " ").title(), options, default=options, key=f"global_{key}"
        )
    st.session_state["global_filters"] = selected
    return selected


def filtered_metadata(filters: dict[str, list[str]]) -> pd.DataFrame:
    d = load_table("samples")
    selected_sample_ids = st.session_state.get("selected_sample_ids")
    selected_dataset_id = st.session_state.get("selected_dataset_id")
    if selected_dataset_id == "example_P1_001" and selected_sample_ids:
        d = d[d["sample_id"].astype(str).isin(selected_sample_ids)]
    for col, values in filters.items():
        if col in d and values:
            d = d[d[col].isin(values)]
    return d
