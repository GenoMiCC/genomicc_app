"""Consistent compact Streamlit download controls."""

from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.services.exports import (
    dataframe_csv,
    export_filename,
    figure_html,
    figure_static,
    matrix_csv,
    metadata_yaml,
)
from src.visualization.network_plots import graphml_bytes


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
    st.markdown("**Download results**")
    buttons = []
    static_available = True
    if figure is not None:
        buttons.append(
            (
                "Interactive figure",
                figure_html(figure),
                export_filename(dataset_id, analysis, selection, "html"),
                "text/html",
            )
        )
        png = figure_static(figure, "png")
        static_available = png is not None
        if png is not None:
            buttons.append(
                (
                    "PNG figure",
                    png,
                    export_filename(dataset_id, analysis, selection, "png"),
                    "image/png",
                )
            )
        svg = figure_static(figure, "svg")
        if svg is not None:
            buttons.append(
                (
                    "SVG figure",
                    svg,
                    export_filename(dataset_id, analysis, selection, "svg"),
                    "image/svg+xml",
                )
            )
    if displayed is not None:
        buttons.append(
            (
                "Displayed results",
                dataframe_csv(displayed),
                export_filename(dataset_id, analysis, selection, "csv"),
                "text/csv",
            )
        )
    if full is not None and (displayed is None or not full.equals(displayed)):
        buttons.append(
            (
                "Full results",
                dataframe_csv(full),
                export_filename(
                    dataset_id, analysis, f"{selection or 'all'}_full", "csv"
                ),
                "text/csv",
            )
        )
    if matrix is not None:
        buttons.append(
            (
                "Numeric matrix",
                matrix_csv(matrix),
                export_filename(
                    dataset_id, analysis, f"{selection or 'all'}_matrix", "csv"
                ),
                "text/csv",
            )
        )
    if parameters is not None:
        buttons.append(
            (
                "Parameters",
                metadata_yaml(parameters),
                export_filename(
                    dataset_id, analysis, f"{selection or 'all'}_parameters", "yaml"
                ),
                "application/x-yaml",
            )
        )
    cols = st.columns(min(4, max(1, len(buttons))))
    for i, (label, data, name, mime) in enumerate(buttons):
        cols[i % len(cols)].download_button(
            label, data, name, mime, key=f"{key}_{name}"
        )
    if figure is not None and not static_available:
        st.caption(
            "Use the Plotly camera control for PNG, or download interactive HTML. Server-side PNG/SVG requires the optional Kaleido renderer."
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
    cols[0].download_button(
        "Node table",
        dataframe_csv(nodes),
        export_filename(dataset_id, analysis, f"{selection}_nodes", "csv"),
        "text/csv",
        key=f"{key}_nodes",
    )
    cols[1].download_button(
        "Edge table",
        dataframe_csv(edges),
        export_filename(dataset_id, analysis, f"{selection}_edges", "csv"),
        "text/csv",
        key=f"{key}_edges",
    )
    cols[2].download_button(
        "GraphML",
        graphml_bytes(nodes, edges),
        export_filename(dataset_id, analysis, selection, "graphml"),
        "application/graphml+xml",
        key=f"{key}_graphml",
    )
