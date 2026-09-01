"""Reusable Plotly figures for cross-dataset feature overviews."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.data.metadata_semantics import display_label


def feature_flow_figure(summary: pd.DataFrame) -> go.Figure:
    """Build a compact Project -> Dataset -> Condition provenance diagram."""
    if summary.empty:
        return go.Figure()

    data = summary.sort_values(["project_id", "dataset_name", "condition"]).reset_index(
        drop=True
    )
    row_count = len(data)
    y_values = list(range(row_count, 0, -1))
    data = data.assign(_y=y_values)

    project_y = data.groupby("project_id")["_y"].mean().to_dict()
    dataset_y = data.groupby(["project_id", "dataset_id", "dataset_name"])["_y"].mean()
    palette = px.colors.qualitative.Safe
    project_colors = {
        project: palette[index % len(palette)]
        for index, project in enumerate(project_y)
    }

    fig = go.Figure()
    for (project_id, dataset_id, dataset_name), y in dataset_y.items():
        color = project_colors[project_id]
        fig.add_trace(
            go.Scatter(
                x=[0.07, 0.46],
                y=[project_y[project_id], y],
                mode="lines",
                line=dict(color=color, width=1.6),
                hoverinfo="skip",
                showlegend=False,
            )
        )
    for _, row in data.iterrows():
        color = project_colors[row["project_id"]]
        dataset_key = (row["project_id"], row["dataset_id"], row["dataset_name"])
        fig.add_trace(
            go.Scatter(
                x=[0.46, 0.82],
                y=[dataset_y[dataset_key], row["_y"]],
                mode="lines",
                line=dict(color=color, width=1.6),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    project_nodes = pd.DataFrame(
        {
            "x": 0.07,
            "y": list(project_y.values()),
            "label": list(project_y.keys()),
            "color": [project_colors[project] for project in project_y],
        }
    )
    dataset_nodes = pd.DataFrame(
        [
            {
                "x": 0.46,
                "y": y,
                "label": dataset_name,
                "color": project_colors[project_id],
            }
            for (project_id, _dataset_id, dataset_name), y in dataset_y.items()
        ]
    )
    condition_nodes = pd.DataFrame(
        {
            "x": 0.82,
            "y": data["_y"],
            "label": data.apply(
                lambda row: f"{row['condition']} · {int(row['samples']):,} samples",
                axis=1,
            ),
            "color": [project_colors[project] for project in data["project_id"]],
        }
    )

    for nodes, size, textposition in (
        (project_nodes, 16, "middle left"),
        (dataset_nodes, 13, "middle center"),
        (condition_nodes, 11, "middle right"),
    ):
        fig.add_trace(
            go.Scatter(
                x=nodes["x"],
                y=nodes["y"],
                mode="markers+text",
                marker=dict(size=size, color=nodes["color"], line=dict(color="white", width=1)),
                text=nodes["label"],
                textposition=textposition,
                textfont=dict(size=12),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    height = max(300, min(760, 120 + 54 * row_count))
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=12, b=12),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    fig.update_xaxes(visible=False, range=[-0.08, 1.08], fixedrange=True)
    fig.update_yaxes(visible=False, range=[0, row_count + 1], fixedrange=True)
    return fig


def per_dataset_feature_figure(
    measurements: pd.DataFrame,
    *,
    color_col: str | None,
    y_label: str,
) -> go.Figure:
    """Plot one dataset's native-scale feature measurements."""
    data = measurements.copy()
    if color_col and color_col in data:
        data[color_col] = data[color_col].fillna("Missing").astype(str)
        fig = px.box(
            data,
            x=color_col,
            y="value",
            color=color_col,
            points="all",
            hover_data=["sample_id", "dataset_name", "role_label"],
            labels={color_col: display_label(color_col), "value": y_label},
        )
        fig.update_layout(showlegend=False)
    else:
        data["Dataset"] = data["dataset_name"].astype(str)
        fig = px.strip(
            data,
            x="Dataset",
            y="value",
            hover_data=["sample_id", "role_label"],
            labels={"value": y_label},
        )
    fig.update_layout(height=430, margin=dict(l=8, r=8, t=24, b=80))
    fig.update_xaxes(tickangle=30)
    return fig


def combined_feature_figure(
    measurements: pd.DataFrame,
    *,
    y_col: str,
    y_label: str,
) -> go.Figure:
    """Plot selected feature measurements across projects/datasets."""
    data = measurements.copy()
    data["Project"] = data["project_id"].astype(str)
    data["Dataset"] = data["dataset_name"].astype(str)
    fig = px.box(
        data,
        x="Project",
        y=y_col,
        color="Dataset",
        points="all",
        hover_data=["sample_id", "role_label", "unit"],
        labels={y_col: y_label},
    )
    fig.update_layout(height=460, margin=dict(l=8, r=8, t=24, b=80))
    return fig
