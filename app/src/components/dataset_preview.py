"""Reusable Streamlit previews for processed dataset tables."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data.table_schema import detect_table_structure
from src.services.exports import dataframe_csv, export_filename


def render_file_preview_tab(
    *,
    role: str,
    filename: str,
    data: pd.DataFrame,
    dataset_id: str,
    key_prefix: str = "download_preview",
) -> None:
    detection = detect_table_structure(role, data)
    st.markdown(f"`{filename}` · {data.shape[0]:,} rows x {data.shape[1]:,} columns")
    st.caption(f"Structure: {detection['detected']}")
    st.caption(f"Identifier: {detection['identifier']}")
    with st.expander("Preview first 10 rows"):
        st.dataframe(data.head(10), use_container_width=True, hide_index=True)
        st.download_button(
            label="Download full selected table",
            data=dataframe_csv(data),
            file_name=export_filename(dataset_id, f"data_guide_{role}", "full", "csv"),
            mime="text/csv",
            key=f"{key_prefix}_{dataset_id}_{role}",
        )
