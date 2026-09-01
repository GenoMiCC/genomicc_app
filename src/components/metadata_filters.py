"""Reusable Streamlit metadata cohort filter controls."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.data.upload_tables import eligible_filter_columns
from src.data.metadata_semantics import display_label


def _metadata_filter_value(
    metadata: pd.DataFrame, column: str, key: str, show_controls: bool
):
    series = metadata[column].dropna()
    if pd.api.types.is_numeric_dtype(series):
        min_value = float(series.min())
        max_value = float(series.max())
        if min_value == max_value:
            return None
        if show_controls:
            return st.slider(
                column,
                min_value=min_value,
                max_value=max_value,
                value=(min_value, max_value),
                key=key,
                label_visibility="collapsed",
            )
        return st.session_state.get(key, (min_value, max_value))
    if "date" in column.lower():
        dates = pd.to_datetime(series, errors="coerce").dropna()
        if dates.empty:
            return None
        default = (dates.min().date(), dates.max().date())
        if show_controls:
            return st.date_input(
                column,
                value=default,
                key=key,
                label_visibility="collapsed",
            )
        return st.session_state.get(key, default)
    options = sorted(series.astype(str).unique())
    if show_controls:
        return st.multiselect(
            column,
            options,
            default=options,
            key=key,
            label_visibility="collapsed",
        )
    return st.session_state.get(key, options)


def _apply_one_metadata_filter(
    filtered: pd.DataFrame, metadata: pd.DataFrame, column: str, value
) -> pd.DataFrame:
    if value is None:
        return filtered
    if pd.api.types.is_numeric_dtype(metadata[column].dropna()):
        low, high = value
        return filtered[filtered[column].between(low, high)]
    if "date" in column.lower():
        if isinstance(value, tuple) and len(value) == 2:
            low, high = pd.to_datetime(value[0]), pd.to_datetime(value[1])
            parsed = pd.to_datetime(filtered[column], errors="coerce")
            return filtered[parsed.between(low, high)]
        return filtered
    return filtered[filtered[column].astype(str).isin(value)]


def apply_metadata_filters(
    metadata: pd.DataFrame,
    key_prefix: str,
    show_controls: bool = True,
    *,
    title: str = "Filter samples for analysis",
    excluded_columns: set[str] | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Render/add metadata filters and return the filtered sample metadata."""
    filtered = metadata.copy()
    active_filters = {}
    excluded_columns = excluded_columns or set()
    eligible_columns = [
        column
        for column in eligible_filter_columns(metadata)
        if column not in excluded_columns
    ]
    rows_key = f"{key_prefix}_filter_rows"

    if rows_key not in st.session_state:
        st.session_state[rows_key] = [0]

    if show_controls:
        st.subheader(title)
        if not eligible_columns:
            st.info("No metadata fields are available for cohort filtering.")

    for filter_id in st.session_state[rows_key]:
        column_key = f"{key_prefix}_filter_column_{filter_id}"
        value_key = f"{key_prefix}_filter_value_{filter_id}"

        if show_controls:
            c1, c2, c3 = st.columns([2, 5, 0.6])
            with c1:
                column = st.selectbox(
                    "Metadata field",
                    ["— Select —", *eligible_columns],
                    key=column_key,
                    label_visibility="collapsed",
                    format_func=lambda value: (
                        value if value == "— Select —" else display_label(value)
                    ),
                )
            with c2:
                value = (
                    _metadata_filter_value(metadata, column, value_key, True)
                    if column != "— Select —"
                    else None
                )
            with c3:
                if st.button(
                    "＋",
                    key=f"{key_prefix}_add_filter_{filter_id}",
                    help="Add another metadata filter",
                ):
                    next_id = max(st.session_state[rows_key]) + 1
                    st.session_state[rows_key].append(next_id)
                    st.rerun()
        else:
            column = st.session_state.get(column_key, "— Select —")
            value = (
                _metadata_filter_value(metadata, column, value_key, False)
                if column in eligible_columns
                else None
            )

        if column != "— Select —" and column in eligible_columns:
            active_filters[column] = value
            filtered = _apply_one_metadata_filter(filtered, metadata, column, value)

    if show_controls and st.button("Reset filters", key=f"{key_prefix}_reset"):
        for key in list(st.session_state.keys()):
            if key.startswith(f"{key_prefix}_filter_column_") or key.startswith(
                f"{key_prefix}_filter_value_"
            ):
                del st.session_state[key]
        st.session_state[rows_key] = [0]
        st.rerun()

    return filtered, active_filters
