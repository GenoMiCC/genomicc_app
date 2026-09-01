"""Reusable Streamlit metadata summary charts."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.data.dataset_catalog import metadata_role_tables
from src.data.metadata_semantics import (
    MISSING_LABEL,
    categorical_metadata_columns,
    classify_metadata_column,
    display_label,
    numeric_metadata_columns,
    normalize_column_name,
)

TECHNICAL_METADATA_FIELDS = {
    "patient_id",
    "sample_id",
    "stool_sample_id",
    "donor_id",
    "pair_id",
    "experiment_id",
    "project_id",
    "dataset_id",
    "feature_id",
    "filename",
    "file_name",
    "file_path",
    "path",
    "uuid",
    "hash",
    "index",
    "url",
}

DISCRETE_NUMERIC_HINTS = (
    "count",
    "grade",
    "score",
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


def useful_metadata_columns(metadata: pd.DataFrame) -> list[str]:
    useful = []
    for column in metadata.columns:
        normalized = normalize_column_name(column)
        if (
            normalized in TECHNICAL_METADATA_FIELDS
            or normalized.endswith("_id")
            or normalized.endswith("_unit")
        ):
            continue

        non_missing = metadata[column].dropna()
        if non_missing.empty or non_missing.nunique() <= 1:
            continue
        if pd.api.types.is_numeric_dtype(non_missing) or non_missing.nunique() <= 30:
            useful.append(column)
    return useful


def format_metadata_number(value) -> str:
    if pd.isna(value):
        return "NA"
    number = float(value)
    if number.is_integer():
        return f"{number:.0f}"
    return f"{number:.2f}".rstrip("0").rstrip(".")


def format_metadata_percent(value) -> str:
    if pd.isna(value):
        return "NA"
    percent = float(value) * 100
    return f"{percent:.2f}".rstrip("0").rstrip(".") + "%"


def format_metadata_unit(unit: str | None) -> str | None:
    if not unit:
        return None
    return str(unit).strip().replace("*", "·") or None


def metadata_column_unit(metadata: pd.DataFrame, column: str) -> str | None:
    unit_column = f"{column}_unit"
    if unit_column not in metadata:
        normalized_unit_column = f"{normalize_column_name(column)}_unit"
        unit_column = next(
            (
                candidate
                for candidate in metadata.columns
                if normalize_column_name(candidate) == normalized_unit_column
            ),
            None,
        )
        if unit_column is None:
            return None

    units = metadata[unit_column].dropna().astype(str).str.strip()
    units = units[units != ""].unique()
    if len(units) != 1:
        return None
    return format_metadata_unit(units[0])


def metadata_display_label(
    column: str, metadata: pd.DataFrame | None = None, unit: str | None = None
) -> str:
    label = display_label(column)
    if unit is None and metadata is not None:
        unit = metadata_column_unit(metadata, column)
    return f"{label} ({unit})" if unit else label


def categorical_chart(metadata: pd.DataFrame, column: str):
    label = metadata_display_label(column, metadata)
    values = (
        metadata[column]
        .where(metadata[column].notna(), MISSING_LABEL)
        .astype(str)
        .replace({"": MISSING_LABEL, "nan": MISSING_LABEL, "NaT": MISSING_LABEL})
    )
    counts = values.value_counts(dropna=False).rename_axis(column).reset_index(name="count")
    n_categories = len(counts)
    counts["_percent_display"] = (counts["count"] / counts["count"].sum()).map(
        format_metadata_percent
    )

    if n_categories <= 5:
        fig = px.pie(
            counts,
            values="count",
            names=column,
            hole=0.55,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig.update_traces(
            customdata=counts[["_percent_display"]],
            domain={"x": [0.12, 0.88], "y": [0.24, 0.96]},
            textposition="inside",
            text=counts["_percent_display"],
            textinfo="text",
            hovertemplate=(
                "%{label}<br>%{value:,} records<br>%{customdata[0]}<extra></extra>"
            ),
        )
        fig.update_layout(
            title={"text": label, "font": {"size": 14}},
            height=250,
            margin={"l": 4, "r": 4, "t": 42, "b": 70},
            legend={
                "orientation": "h",
                "x": 0.5,
                "xanchor": "center",
                "y": -0.04,
                "font": {"size": 10},
            },
            showlegend=True,
        )
    else:
        counts = counts.sort_values("count", ascending=True)
        fig = px.bar(
            counts,
            x="count",
            y=column,
            orientation="h",
            color=column,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig.update_traces(hovertemplate="%{y}<br>%{x:,} records<extra></extra>")
        fig.update_layout(
            title={"text": label, "font": {"size": 14}},
            height=max(250, 32 * n_categories + 80),
            margin={"l": 8, "r": 8, "t": 44, "b": 24},
            xaxis_title=None,
            yaxis_title=None,
            showlegend=False,
        )
        fig.update_xaxes(tickformat=",d")
    return fig


def discrete_numeric_category(column: str, values: pd.Series) -> bool:
    normalized = normalize_column_name(column)
    if any(hint in normalized for hint in CONTINUOUS_NUMERIC_HINTS):
        return False
    if not any(hint in normalized for hint in DISCRETE_NUMERIC_HINTS):
        return False
    if values.nunique() > 12:
        return False
    return values.astype(float).map(float.is_integer).all()


def numeric_chart(metadata: pd.DataFrame, column: str):
    values = pd.to_numeric(metadata[column], errors="coerce")
    valid = values.dropna()
    missing_count = int(values.isna().sum())
    if valid.empty:
        return None

    label = metadata_display_label(column, metadata)
    if discrete_numeric_category(column, valid):
        counts = valid.value_counts().sort_index().rename_axis(column).reset_index(name="count")
        counts["_display_value"] = counts[column].map(format_metadata_number)
        fig = px.bar(counts, x=column, y="count", custom_data=["_display_value"])
        fig.update_traces(
            hovertemplate=(
                f"{label}: %{{customdata[0]}}<br>Records: %{{y:,}}<extra></extra>"
            ),
        )
    elif len(valid) <= 12:
        plot_data = pd.DataFrame({column: valid, "_row": ""})
        plot_data["_display_value"] = plot_data[column].map(format_metadata_number)
        fig = px.strip(plot_data, x=column, y="_row", custom_data=["_display_value"])
        fig.update_traces(
            jitter=0.15,
            marker={"size": 8},
            hovertemplate=f"{label}: %{{customdata[0]}}<extra></extra>",
        )
        fig.update_yaxes(showticklabels=False, title=None)
    else:
        plot_data = pd.DataFrame({column: valid})
        plot_data["_display_value"] = plot_data[column].map(format_metadata_number)
        fig = px.box(plot_data, x=column, points="all", custom_data=["_display_value"])
        fig.update_traces(
            jitter=0.25,
            pointpos=0,
            hovertemplate=f"{label}: %{{customdata[0]}}<extra></extra>",
        )

    title = label
    if missing_count:
        title += f"<br><sup>{missing_count:,} missing</sup>"
    fig.update_layout(
        title={"text": title, "font": {"size": 14}},
        height=230,
        margin={"l": 8, "r": 8, "t": 52, "b": 28},
        xaxis_title=None,
        yaxis_title=None,
        showlegend=False,
    )
    fig.update_xaxes(tickformat=".2~f")
    return fig


def date_chart(metadata: pd.DataFrame, column: str):
    label = metadata_display_label(column, metadata)
    parsed = pd.to_datetime(metadata[column], errors="coerce")
    counts = parsed.dropna().dt.date.value_counts().sort_index().reset_index()
    counts.columns = [column, "count"]
    if counts.empty:
        return None
    fig = px.line(counts, x=column, y="count", markers=True, title=label)
    fig.update_layout(
        height=230,
        margin={"l": 8, "r": 8, "t": 52, "b": 28},
        xaxis_title=None,
        yaxis_title=None,
        showlegend=False,
    )
    fig.update_yaxes(tickformat=",d")
    return fig


def render_metadata_visual_summary(
    metadata: pd.DataFrame,
    *,
    columns_per_row: int = 4,
    key_prefix: str = "metadata_overview",
    empty_message: str = "No suitable metadata fields are available for compact charts.",
) -> None:
    useful_columns = useful_metadata_columns(metadata)
    if not useful_columns:
        st.info(empty_message)
        return

    subset = metadata[useful_columns]
    categorical_fields = categorical_metadata_columns(subset, max_unique=30)
    numeric_fields = numeric_metadata_columns(subset)
    date_fields = [
        column
        for column in subset.columns
        if classify_metadata_column(subset, column) == "date"
    ]
    fields = sorted(
        [*categorical_fields, *numeric_fields, *date_fields],
        key=lambda field: display_label(field).lower(),
    )
    if not fields:
        st.info(empty_message)
        return

    for offset in range(0, len(fields), columns_per_row):
        columns = st.columns(columns_per_row)
        for container, field in zip(columns, fields[offset : offset + columns_per_row]):
            with container:
                fig = (
                    categorical_chart(metadata, field)
                    if field in categorical_fields
                    else date_chart(metadata, field)
                    if field in date_fields
                    else numeric_chart(metadata, field)
                )
                if fig is not None:
                    st.plotly_chart(
                        fig,
                        use_container_width=True,
                        key=f"{key_prefix}_{field}",
                    )


def render_dataset_metadata_overview(row: pd.Series | dict) -> None:
    tables = metadata_role_tables(row)
    if not tables:
        st.info("No clinical or sample metadata file is available for this dataset.")
        return
    for role, label, metadata in tables:
        if not useful_metadata_columns(metadata):
            continue
        st.markdown(f"**{label}**")
        render_metadata_visual_summary(
            metadata,
            columns_per_row=4,
            key_prefix=f"metadata_overview_{role}",
        )
