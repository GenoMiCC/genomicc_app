"""Shared ordination plotting helpers for metadata annotation."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.visualization.longitudinal_plots import display_label


MISSING_COLOR = "#B8B8B8"
ORDINATION_CATEGORICAL_PALETTE = px.colors.qualitative.Bold
ORDINATION_CONTINUOUS_SCALE = "Viridis"
DISCRETE_NUMERIC_HINTS = (
    "count",
    "grade",
    "stage",
    "type",
    "rank",
    "cycle",
    "replicate",
    "copies",
)
CONTINUOUS_NUMERIC_HINTS = (
    "age",
    "auc",
    "bmi",
    "body",
    "concentration",
    "dose",
    "height",
    "level",
    "measurement",
    "weight",
)


def format_ordination_number(value) -> str:
    if pd.isna(value):
        return "NA"

    number = float(value)
    if number.is_integer():
        return f"{number:.0f}"
    return f"{number:.2f}".rstrip("0").rstrip(".")


def metadata_column_unit(metadata: pd.DataFrame, column: str) -> str | None:
    normalized_unit_column = f"{_normalize_column_name(column)}_unit"
    unit_column = next(
        (
            candidate
            for candidate in metadata.columns
            if _normalize_column_name(candidate) == normalized_unit_column
        ),
        None,
    )
    if unit_column is None:
        return None

    units = metadata[unit_column].dropna().astype(str).str.strip()
    units = units[units != ""].unique()
    if len(units) != 1:
        return None

    return str(units[0]).replace("*", "·")


def metadata_display_label(metadata: pd.DataFrame, column: str) -> str:
    unit = metadata_column_unit(metadata, column)
    label = display_label(column)
    return f"{label} ({unit})" if unit else label


def ordination_metadata_availability(
    plot_data: pd.DataFrame, metadata: pd.DataFrame, color_field: str | None
) -> tuple[int, int, str | None]:
    total = len(plot_data)
    if not color_field or color_field not in plot_data:
        return total, total, None

    if _is_continuous_metadata(color_field, plot_data[color_field]):
        valid = pd.to_numeric(plot_data[color_field], errors="coerce").notna()
    else:
        valid = plot_data[color_field].notna() & (
            plot_data[color_field].astype(str).str.strip() != ""
        )

    label = metadata_display_label(metadata, color_field)
    return int(valid.sum()), total, f"{label} available for {int(valid.sum()):,} / {total:,} samples"


def ordination_color_is_continuous(
    plot_data: pd.DataFrame, color_field: str | None
) -> bool:
    if not color_field or color_field not in plot_data:
        return False
    return _is_continuous_metadata(color_field, plot_data[color_field])


def ordination_missing_metadata_caption(
    plot_data: pd.DataFrame, color_field: str | None
) -> str | None:
    if not ordination_color_is_continuous(plot_data, color_field):
        return None

    numeric_color = pd.to_numeric(plot_data[color_field], errors="coerce")
    missing_count = int(numeric_color.isna().sum())
    if not missing_count:
        return None

    return f"Gray points: metadata unavailable ({missing_count:,} / {len(plot_data):,} samples)."


def ordination_scatter_figure(
    plot_data: pd.DataFrame,
    metadata: pd.DataFrame,
    x_axis: str,
    y_axis: str,
    color_field: str | None,
    title: str,
) -> go.Figure:
    color_is_continuous = ordination_color_is_continuous(plot_data, color_field)
    if color_field and color_field in plot_data:
        if color_is_continuous:
            figure = _continuous_ordination_figure(
                plot_data, metadata, x_axis, y_axis, color_field, title
            )
        else:
            figure = _categorical_ordination_figure(
                plot_data, metadata, x_axis, y_axis, color_field, title
            )
    else:
        figure = go.Figure()
        figure.add_trace(
            go.Scatter(
                x=plot_data[x_axis],
                y=plot_data[y_axis],
                mode="markers",
                name="Samples",
                marker=_valid_marker(color="#1F77B4"),
                customdata=plot_data[["sample_id"]],
                hovertemplate=(
                    "Sample: %{customdata[0]}<br>"
                    f"{x_axis}: %{{x:.2f}}<br>{y_axis}: %{{y:.2f}}<extra></extra>"
                ),
            )
        )

    figure.update_layout(
        title=title,
        legend_title_text=None
        if color_is_continuous
        else metadata_display_label(metadata, color_field)
        if color_field
        else None,
    )
    figure.update_xaxes(tickformat=".2~f")
    figure.update_yaxes(tickformat=".2~f")
    return figure


def _categorical_ordination_figure(
    plot_data: pd.DataFrame,
    metadata: pd.DataFrame,
    x_axis: str,
    y_axis: str,
    color_field: str,
    title: str,
) -> go.Figure:
    figure = go.Figure()
    label = metadata_display_label(metadata, color_field)
    values = plot_data[color_field]
    valid_mask = values.notna() & (values.astype(str).str.strip() != "")
    valid_data = plot_data[valid_mask].copy()
    missing_data = plot_data[~valid_mask].copy()

    categories = list(dict.fromkeys(valid_data[color_field].astype(str)))
    for index, category in enumerate(categories):
        group = valid_data[valid_data[color_field].astype(str) == category]
        figure.add_trace(
            go.Scatter(
                x=group[x_axis],
                y=group[y_axis],
                mode="markers",
                name=category,
                marker=_valid_marker(
                    color=ORDINATION_CATEGORICAL_PALETTE[
                        index % len(ORDINATION_CATEGORICAL_PALETTE)
                    ]
                ),
                customdata=group[["sample_id", color_field]].astype(str),
                hovertemplate=(
                    "Sample: %{customdata[0]}<br>"
                    f"{x_axis}: %{{x:.2f}}<br>{y_axis}: %{{y:.2f}}<br>"
                    f"{label}: %{{customdata[1]}}<extra></extra>"
                ),
            )
        )

    _add_missing_trace(figure, missing_data, x_axis, y_axis, label, "Missing")
    figure.update_layout(title=title, legend_title_text=label)
    return figure


def _continuous_ordination_figure(
    plot_data: pd.DataFrame,
    metadata: pd.DataFrame,
    x_axis: str,
    y_axis: str,
    color_field: str,
    title: str,
) -> go.Figure:
    figure = go.Figure()
    label = metadata_display_label(metadata, color_field)
    numeric_color = pd.to_numeric(plot_data[color_field], errors="coerce")
    valid_data = plot_data[numeric_color.notna()].copy()
    missing_data = plot_data[numeric_color.isna()].copy()
    valid_values = numeric_color[numeric_color.notna()]

    if not valid_data.empty:
        valid_data["_display_color_value"] = valid_values.map(format_ordination_number)
        figure.add_trace(
            go.Scatter(
                x=valid_data[x_axis],
                y=valid_data[y_axis],
                mode="markers",
                name=label,
                showlegend=False,
                marker={
                    "color": valid_values,
                    "colorscale": ORDINATION_CONTINUOUS_SCALE,
                    "cmin": float(valid_values.min()),
                    "cmax": float(valid_values.max()),
                    "size": 9,
                    "line": {"width": 0.7, "color": "white"},
                    "colorbar": {"title": {"text": label}, "tickformat": ".2~f"},
                },
                customdata=valid_data[["sample_id", "_display_color_value"]],
                hovertemplate=(
                    "Sample: %{customdata[0]}<br>"
                    f"{x_axis}: %{{x:.2f}}<br>{y_axis}: %{{y:.2f}}<br>"
                    f"{label}: %{{customdata[1]}}<extra></extra>"
                ),
            )
        )

    _add_missing_trace(
        figure, missing_data, x_axis, y_axis, label, "NA", showlegend=False
    )
    figure.update_layout(title=title, legend_title_text=None)
    return figure


def _add_missing_trace(
    figure: go.Figure,
    data: pd.DataFrame,
    x_axis: str,
    y_axis: str,
    label: str,
    missing_value: str,
    showlegend: bool = True,
) -> None:
    if data.empty:
        return

    figure.add_trace(
        go.Scatter(
            x=data[x_axis],
            y=data[y_axis],
            mode="markers",
            name="Missing",
            showlegend=showlegend,
            marker={
                "color": MISSING_COLOR,
                "size": 8,
                "opacity": 0.65,
                "line": {"width": 0.7, "color": "white"},
            },
            customdata=data[["sample_id"]],
            hovertemplate=(
                "Sample: %{customdata[0]}<br>"
                f"{x_axis}: %{{x:.2f}}<br>{y_axis}: %{{y:.2f}}<br>"
                f"{label}: {missing_value}<extra></extra>"
            ),
        )
    )


def _is_continuous_metadata(column: str, series: pd.Series) -> bool:
    normalized = _normalize_column_name(column)
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return False

    if any(hint in normalized for hint in DISCRETE_NUMERIC_HINTS):
        return not (
            values.nunique() <= 12
            and values.astype(float).map(float.is_integer).all()
        )
    if any(hint in normalized for hint in CONTINUOUS_NUMERIC_HINTS):
        return True

    if pd.api.types.is_numeric_dtype(series.dropna()):
        return True
    return len(values) == series.dropna().shape[0] and values.nunique() > 2


def _valid_marker(color: str) -> dict:
    return {
        "color": color,
        "size": 9,
        "line": {"width": 0.7, "color": "white"},
    }


def _normalize_column_name(name: str) -> str:
    return str(name).strip().lower().replace("-", "_").replace(" ", "_").replace(".", "_")
