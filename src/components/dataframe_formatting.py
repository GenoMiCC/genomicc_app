"""Global Streamlit dataframe display formatting."""

from __future__ import annotations

from numbers import Real

import numpy as np
import pandas as pd
import streamlit as st
from pandas.io.formats.style import Styler
from streamlit.delta_generator import DeltaGenerator


def scientific_if_long_decimal(value) -> str:
    """Use scientific notation when a displayed number needs >4 decimal places."""
    if isinstance(value, bool) or not isinstance(value, Real):
        return value
    if not np.isfinite(value):
        return "NA" if pd.isna(value) else str(value)
    if float(value).is_integer():
        return f"{int(value)}"

    fixed = f"{float(value):.12f}".rstrip("0").rstrip(".")
    decimals = fixed.partition(".")[2]
    if len(decimals) > 4:
        return f"{float(value):.4e}"
    return fixed


def _numeric_formatters(data: pd.DataFrame) -> dict[str, callable]:
    return {
        column: scientific_if_long_decimal
        for column in data.select_dtypes(include="number").columns
    }


def format_dataframe_for_display(data):
    """Return a Styler for numeric display while preserving the source values."""
    if isinstance(data, Styler):
        return data
    if isinstance(data, pd.Series):
        data = data.to_frame()
    if not isinstance(data, pd.DataFrame):
        return data

    formatters = _numeric_formatters(data)
    if not formatters:
        return data
    return data.style.format(formatters, na_rep="NA")


def apply_global_dataframe_formatting() -> None:
    if getattr(st, "_genomicc_dataframe_formatting_applied", False):
        return

    original_st_dataframe = st.dataframe
    original_delta_dataframe = DeltaGenerator.dataframe

    def dataframe_with_global_formatting(data=None, *args, **kwargs):
        return original_st_dataframe(format_dataframe_for_display(data), *args, **kwargs)

    def delta_dataframe_with_global_formatting(self, data=None, *args, **kwargs):
        return original_delta_dataframe(
            self, format_dataframe_for_display(data), *args, **kwargs
        )

    st.dataframe = dataframe_with_global_formatting
    DeltaGenerator.dataframe = delta_dataframe_with_global_formatting
    st._genomicc_dataframe_formatting_applied = True
