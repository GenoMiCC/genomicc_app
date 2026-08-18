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
    preferred_figure_export,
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
    format_name, dpi = preferred_figure_export()
    primary = []
    if figure is not None:
        primary.append(
            (
                "Interactive figure",
                figure_html(figure),
                export_filename(dataset_id, analysis, selection, "html"),
                "text/html",
                "interactive",
            )
        )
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
    if figure is not None:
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
            column.download_button(label, data, name, mime, key=f"{key}_{suffix}")

    additional = []
    if full is not None and (displayed is None or not full.equals(displayed)):
        additional.append(
            (
                "Full results",
                dataframe_csv(full),
                export_filename(
                    dataset_id, analysis, f"{selection or 'all'}_full", "csv"
                ),
            )
        )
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
            cols[i % len(cols)].download_button(
                label, data, name, "text/csv", key=f"{key}_{name}"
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
