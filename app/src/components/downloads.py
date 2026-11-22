"""Consistent compact Streamlit download controls."""

from __future__ import annotations

from base64 import b64encode
from contextlib import nullcontext
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from src.services.exports import (
    dataframe_csv,
    export_filename,
    figure_static,
    matrix_csv,
    metadata_yaml,
    preferred_figure_export,
)
from src.visualization.network_plots import graphml_bytes


def _is_session_upload(dataset_id: str) -> bool:
    return dataset_id.startswith("temporary_") or dataset_id == "current_upload"


def download_button(
    container,
    dataset_id: str,
    label: str,
    data: bytes,
    file_name: str,
    mime: str,
    *,
    key: str,
    use_container_width: bool = False,
) -> None:
    if not _is_session_upload(dataset_id):
        container.download_button(
            label, data, file_name, mime, key=key, use_container_width=use_container_width
        )
        return

    # Deliver sensitive exports to this browser without a shared media URL.
    payload = b64encode(data).decode("ascii")
    width = "width:100%;box-sizing:border-box;" if use_container_width else ""
    with (nullcontext() if container is st else container):
        components.html(
            '<div style="font-family:system-ui;margin:0">'
            f'<a download="{escape(file_name)}" '
            f'href="data:{escape(mime)};base64,{payload}" '
            f'style="{width}display:inline-block;padding:8px 12px;border-radius:8px;'
            'background:#e0f2fe;border:1px solid #bae6fd;color:#075985;'
            f'text-align:center;text-decoration:none;font-size:14px">{escape(label)}</a></div>',
            height=52,
        )


def download_results(
    *,
    dataset_id: str,
    analysis: str,
    selection: str | None = None,
    figure: go.Figure | None = None,
    displayed: pd.DataFrame | None = None,
    full: pd.DataFrame | None = None,
    matrix: pd.DataFrame | None = None,
    parameters: dict | None = None,
    key: str = "download",
) -> None:
    format_name, dpi = preferred_figure_export()
    primary = []
    if displayed is not None:
        primary.append(
            (
                "Results CSV",
                dataframe_csv(displayed),
                export_filename(dataset_id, analysis, selection, "csv"),
                "text/csv",
                "results",
            )
        )
    if parameters is not None:
        primary.append(
            (
                "Parameters YAML",
                metadata_yaml(parameters),
                export_filename(
                    dataset_id, analysis, f"{selection or 'all'}_parameters", "yaml"
                ),
                "application/x-yaml",
                "parameters",
            )
        )
    if figure is not None and not _is_session_upload(dataset_id):
        static = figure_static(
            figure,
            format_name,
            scale=max(1, dpi // 150) if format_name in {"png", "tiff"} else 1,
            dpi=dpi,
        )
        if static is not None:
            primary.append(
                (
                    f"Figure export ({format_name.upper()})",
                    static,
                    export_filename(dataset_id, analysis, selection, format_name),
                    {
                        "png": "image/png",
                        "svg": "image/svg+xml",
                        "pdf": "application/pdf",
                        "tiff": "image/tiff",
                    }[format_name],
                    "figure_export",
                )
            )
    if primary:
        cols = st.columns(len(primary))
        for column, (label, data, name, mime, suffix) in zip(cols, primary):
            download_button(
                column, dataset_id, label, data, name, mime, key=f"{key}_{suffix}"
            )

    additional = []
    if matrix is not None:
        additional.append(
            (
                "Numeric matrix",
                matrix_csv(matrix),
                export_filename(
                    dataset_id, analysis, f"{selection or 'all'}_matrix", "csv"
                ),
            )
        )
    if additional:
        st.caption("Additional outputs")
        cols = st.columns(min(4, len(additional)))
        for i, (label, data, name) in enumerate(additional):
            download_button(
                cols[i % len(cols)],
                dataset_id,
                label,
                data,
                name,
                "text/csv",
                key=f"{key}_{name}",
            )


def download_network(
    *,
    dataset_id: str,
    analysis: str,
    selection: str | None,
    figure: go.Figure,
    nodes: pd.DataFrame,
    edges: pd.DataFrame,
    parameters: dict,
    key: str,
) -> None:
    download_results(
        dataset_id=dataset_id,
        analysis=analysis,
        selection=selection,
        figure=figure,
        parameters=parameters,
        key=key,
    )
    cols = st.columns(3)
    download_button(
        cols[0],
        dataset_id,
        "Node table",
        dataframe_csv(nodes),
        export_filename(dataset_id, analysis, f"{selection}_nodes", "csv"),
        "text/csv",
        key=f"{key}_nodes",
    )
    download_button(
        cols[1],
        dataset_id,
        "Edge table",
        dataframe_csv(edges),
        export_filename(dataset_id, analysis, f"{selection}_edges", "csv"),
        "text/csv",
        key=f"{key}_edges",
    )
    download_button(
        cols[2],
        dataset_id,
        "GraphML",
        graphml_bytes(nodes, edges),
        export_filename(dataset_id, analysis, selection, "graphml"),
        "application/graphml+xml",
        key=f"{key}_graphml",
    )
