"""In-memory scientific export helpers independent of Streamlit."""

from __future__ import annotations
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


def dataframe_csv(data: pd.DataFrame) -> bytes:
    return data.to_csv(index=False).encode("utf-8")


def matrix_csv(data: pd.DataFrame) -> bytes:
    return data.to_csv(index=True).encode("utf-8")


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
) -> bytes | None:
    """Return static figure bytes when Plotly's optional renderer is available."""
    try:
        return figure.to_image(format=format, width=width, height=height, scale=scale)
    except Exception:
        return None
