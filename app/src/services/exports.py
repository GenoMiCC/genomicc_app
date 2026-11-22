"""In-memory scientific export helpers independent of Streamlit."""

from __future__ import annotations
from csv import QUOTE_NONNUMERIC
from io import BytesIO
import json, re
from typing import Any
import pandas as pd
import plotly.graph_objects as go
import yaml


def sanitize_filename(value: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value).strip())
    return clean.strip("._") or "export"


def export_filename(
    dataset_id: str, analysis: str, selection: str | None, extension: str
) -> str:
    parts = [dataset_id, analysis, *([selection] if selection else [])]
    return (
        sanitize_filename("_".join(str(p) for p in parts if p))
        + "."
        + extension.lstrip(".")
    )


def build_analysis_metadata(
    *,
    dataset_id: str,
    analysis: str,
    project: str | None = None,
    selection: str | None = None,
    filters: dict[str, Any] | None = None,
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "dataset_id": dataset_id,
        "analysis": analysis,
        "project": project,
        "selection": selection,
        "filters": filters or {},
        "parameters": parameters or {},
    }


def _spreadsheet_text(value: Any) -> Any:
    if isinstance(value, str):
        leading = value.lstrip().lstrip("\ufeff").lstrip()
        if value.startswith(("\t", "\r", "\n", "\x00")) or leading.startswith(
            ("=", "+", "-", "@", "＝", "＋", "－", "＠", "\x00")
        ):
            return "'" + value
    return value


def _spreadsheet_csv(data: pd.DataFrame, *, index: bool) -> bytes:
    safe = data.rename(
        index=_spreadsheet_text if index else None,
        columns=_spreadsheet_text,
        copy=False,
    ).rename_axis(columns=_spreadsheet_text, copy=False)
    if index:
        safe = safe.rename_axis(index=_spreadsheet_text, copy=False)

    for position, dtype in enumerate(data.dtypes):
        if pd.api.types.is_string_dtype(dtype) or isinstance(dtype, pd.CategoricalDtype):
            safe.isetitem(position, data.iloc[:, position].map(_spreadsheet_text))

    return safe.to_csv(index=index, quoting=QUOTE_NONNUMERIC, lineterminator="\r\n").encode(
        "utf-8"
    )


def dataframe_csv(data: pd.DataFrame) -> bytes:
    return _spreadsheet_csv(data, index=False)


def matrix_csv(data: pd.DataFrame) -> bytes:
    return _spreadsheet_csv(data, index=True)


def metadata_yaml(data: dict[str, Any]) -> bytes:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True).encode("utf-8")


def metadata_json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, indent=2, default=str).encode("utf-8")


def figure_html(figure: go.Figure) -> bytes:
    return figure.to_html(full_html=True, include_plotlyjs=True).encode("utf-8")


def figure_static(
    figure: go.Figure,
    format: str = "png",
    width: int = 1400,
    height: int = 900,
    scale: int = 2,
    dpi: int = 300,
) -> bytes | None:
    """Return static figure bytes when Plotly's optional renderer is available."""
    try:
        if format.lower() == "tiff":
            from PIL import Image

            png = figure.to_image(format="png", width=width, height=height, scale=scale)
            image = Image.open(BytesIO(png))
            output = BytesIO()
            image.save(output, format="TIFF", dpi=(dpi, dpi))
            return output.getvalue()
        return figure.to_image(format=format, width=width, height=height, scale=scale)
    except Exception:
        return None


def preferred_figure_export() -> tuple[str, int]:
    """Read the app-wide static figure export preferences."""
    # Import lazily so this service remains usable outside Streamlit tests.
    import streamlit as st

    return (
        str(st.session_state.get("figure_export_format", "PNG")).lower(),
        int(st.session_state.get("figure_export_dpi", 300)),
    )
