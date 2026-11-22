from __future__ import annotations
import pandas as pd
import streamlit as st
from src.data.discovery import discover_datasets

SEQUENCING_OMICS = {"microbiome", "amplicon", "wgs"}


def _supports(record: dict, required_omics: set[str]) -> bool:
    available = set(record.get("omics", []))
    for required in required_omics:
        if required == "microbiome":
            if not available & SEQUENCING_OMICS:
                return False
        elif required not in available:
            return False
    return True


def compatible_dataset_records(
    catalogue_records: list[dict],
    temporary_records: list[dict],
    required_omics: set[str],
) -> list[dict]:
    """Return example and temporary records that satisfy analysis requirements."""
    candidates = [*catalogue_records, *temporary_records]
    return [record for record in candidates if _supports(record, required_omics)]


def analysis_dataset_selector(required_omics: set[str], key: str) -> dict:
    """Select P1 or a compatible temporary upload for an analysis page."""
    catalogue = discover_datasets()
    examples = catalogue[catalogue.is_example == True].to_dict("records")
    temporary = st.session_state.get("temporary_datasets", [])
    candidates = compatible_dataset_records(examples, temporary, required_omics)
    if not candidates:
        st.info(f"No dataset with {', '.join(sorted(required_omics))} is available.")
        st.stop()
    options = {d["dataset_id"]: d for d in candidates}
    selected = st.selectbox(
        "Dataset",
        list(options),
        format_func=lambda x: options[x]["dataset_name"],
        key=key,
    )
    record = options[selected]
    if record.get("is_example") and record.get("is_temporary"):
        st.info(
            "**Preloaded example dataset** — synthetic data available only in this browser session."
        )
    elif record.get("is_temporary"):
        st.info(
            "**Temporary uploaded dataset** — available only in this browser session."
        )
    return record


def sequencing_role_selector(record: dict, key: str) -> str:
    """Choose a processed sequencing matrix when a dataset contains more than one."""
    roles = [
        role
        for role in ("microbiome", "amplicon", "wgs")
        if role in record.get("files", {})
    ]
    if not roles:
        raise ValueError("The selected dataset has no processed sequencing table")
    if len(roles) == 1:
        return roles[0]
    labels = {"microbiome": "Microbiome", "amplicon": "Amplicon", "wgs": "WGS"}
    return st.selectbox(
        "Sequencing table", roles, format_func=lambda role: labels[role], key=key
    )
