from __future__ import annotations
import duckdb
import pandas as pd
import streamlit as st
from src.data.discovery import dataset_file, discover_datasets


@st.cache_resource
def duckdb_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(":memory:")


@st.cache_data(show_spinner=False)
def query_measurements(
    omics: str, sample_ids: tuple[str, ...] = (), limit: int = 5000, offset: int = 0
) -> pd.DataFrame:
    row = discover_datasets().query("project_id == 'P1'").iloc[0]
    path = dataset_file(row, omics)
    unit = "relative_abundance" if omics == "microbiome" else "intensity"
    omics_type = (
        "microbiome_16s" if omics == "microbiome" else "metabolomics_untargeted"
    )
    where = ""
    params: list[object] = [str(path)]
    if sample_ids:
        where = "WHERE sample_id IN (" + ",".join("?" for _ in sample_ids) + ")"
        params.extend(sample_ids)
    params.extend([limit, offset])
    sql = f"SELECT sample_id, feature_id, value, '{omics_type}' AS omics_type, '{unit}' AS unit, 'example' AS processing_version FROM (UNPIVOT read_parquet(?) ON COLUMNS(* EXCLUDE (sample_id)) INTO NAME feature_id VALUE value) {where} LIMIT ? OFFSET ?"
    return duckdb_connection().execute(sql, params).df()
