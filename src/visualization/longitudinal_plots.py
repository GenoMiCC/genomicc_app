"""Reusable longitudinal sample availability plots."""

from __future__ import annotations

from numbers import Real

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


MISSING_LABEL = "Missing"
ACRONYM_LABELS = {
    "auc": "AUC",
    "bmi": "BMI",
    "crc": "CRC",
    "id": "ID",
    "na": "NA",
}


def display_label(value: str) -> str:
    source_labels = {
        "_clinical_md": "Clinical metadata",
        "_sample_md": "Sample metadata",
    }
    source_label = None
    label_value = str(value)
    for suffix, label in source_labels.items():
        if label_value.endswith(suffix):
            label_value = label_value[: -len(suffix)]
            source_label = label
            break

    words = label_value.replace("_", " ").split()
    label = " ".join(ACRONYM_LABELS.get(word.lower(), word.title()) for word in words)
    if source_label:
        return f"{label} ({source_label})"
    return label


def categorical_metadata_columns(
    metadata: pd.DataFrame,
    excluded: set[str] | None = None,
    max_unique: int = 30,
) -> list[str]:
    excluded = excluded or set()
    columns = []
    for column in metadata.columns:
        if column in excluded:
            continue
        values = metadata[column].dropna()
        if values.empty or values.nunique() < 2:
            continue
        if pd.api.types.is_numeric_dtype(values):
            continue
        if values.nunique() <= max_unique:
            columns.append(column)
    return columns


def numeric_metadata_columns(
    metadata: pd.DataFrame,
    excluded: set[str] | None = None,
) -> list[str]:
    excluded = excluded or set()
    columns = []
    for column in metadata.columns:
        if column in excluded:
            continue
        values = pd.to_numeric(metadata[column], errors="coerce").dropna()
        unique = values.nunique()
        is_binary = unique <= 2 and set(values.unique()).issubset({0, 1})
        if (
            not values.empty
            and not is_binary
            and (unique > 1 or pd.api.types.is_float_dtype(values))
        ):
            columns.append(column)
    return columns


def _ordered_unique(values: pd.Series) -> list[str]:
    return sorted(values.dropna().astype(str).unique(), key=lambda value: value.lower())


def _clean_display_value(value) -> str:
    if pd.isna(value):
        return "NA"
    if isinstance(value, Real) and not isinstance(value, bool):
        return f"{float(value):g}"
    return str(value)


def _scale_marker_sizes(
    values: pd.Series,
    reference_values: pd.Series | None = None,
    min_size: float = 8.0,
    max_size: float = 28.0,
) -> pd.Series:
    """Scale numeric metadata to an interpretable marker-size range."""
    numeric = pd.to_numeric(values, errors="coerce").replace(
        [float("inf"), float("-inf")],
        pd.NA,
    )
    reference = numeric if reference_values is None else pd.to_numeric(
        reference_values,
        errors="coerce",
    ).replace(
        [float("inf"), float("-inf")],
        pd.NA,
    )
    valid = reference.dropna()

    if valid.empty:
        return pd.Series(min_size, index=values.index, dtype=float)

    if valid.nunique() <= 1:
        return pd.Series(
            min_size + (max_size - min_size) / 2,
            index=values.index,
            dtype=float,
        )

    # Robust bounds prevent isolated extreme values from
    # making all other points appear nearly identical.
    lower = float(valid.quantile(0.05))
    upper = float(valid.quantile(0.95))

    if upper <= lower:
        lower = float(valid.min())
        upper = float(valid.max())

    if upper <= lower:
        return pd.Series(
            min_size + (max_size - min_size) / 2,
            index=values.index,
            dtype=float,
        )

    clipped = numeric.clip(lower=lower, upper=upper)

    scaled = min_size + (
        (clipped - lower) / (upper - lower)
    ) * (max_size - min_size)

    # Missing metadata remains missing semantically, but gets
    # a small marker so the biological sample is still visible.
    return scaled.fillna(min_size).astype(float)


def _format_size_legend_value(value: float) -> str:
    absolute = abs(value)
    if absolute != 0 and (absolute >= 10000 or absolute < 0.01):
        return f"{value:.2g}"
    if float(value).is_integer():
        return f"{value:,.0f}"
    if absolute >= 100:
        return f"{value:,.1f}"
    if absolute >= 10:
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    return f"{value:,.3f}".rstrip("0").rstrip(".")


def _size_legend_values(values: pd.Series, max_items: int = 4) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce").replace(
        [float("inf"), float("-inf")],
        pd.NA,
    )
    valid = numeric.dropna().drop_duplicates().sort_values()
    if valid.empty:
        return pd.Series(dtype=float)
    if len(valid) <= max_items:
        return valid.reset_index(drop=True)
    quantiles = pd.Series(
        valid.quantile([0, 1 / 3, 2 / 3, 1]).to_numpy(),
        dtype=float,
    )
    return quantiles.drop_duplicates().reset_index(drop=True)


def longitudinal_plot_data(
    metadata: pd.DataFrame,
    entity_col: str = "patient_id",
    date_col: str = "collection_date",
    sample_col: str = "sample_id",
) -> pd.DataFrame:
    required = {entity_col, date_col, sample_col}
    if metadata.empty or not required.issubset(metadata.columns):
        return pd.DataFrame(columns=[*required, "_collection_date"])

    data = metadata.copy()
    data[entity_col] = data[entity_col].fillna(MISSING_LABEL).astype(str)
    data[sample_col] = data[sample_col].astype(str)
    data["_collection_date"] = pd.to_datetime(data[date_col], errors="coerce")
    return data.sort_values(
        [entity_col, "_collection_date", sample_col], na_position="last"
    )


def patient_order_values(data: pd.DataFrame, entity_col: str = "patient_id") -> list[str]:
    if data.empty or entity_col not in data:
        return []
    return _ordered_unique(data[entity_col])


def build_longitudinal_timeline(
    metadata: pd.DataFrame,
    entity_col: str = "patient_id",
    date_col: str = "collection_date",
    sample_col: str = "sample_id",
    sample_type_col: str | None = None,
    color_col: str | None = None,
    size_col: str | None = None,
    connect_points: bool = False,
    patient_order: list[str] | None = None,
    patient_group_labels: dict[str, str] | None = None,
    grouping_title: str | None = None,
    hover_cols: list[str] | None = None,
) -> go.Figure:
    data = longitudinal_plot_data(metadata, entity_col, date_col, sample_col)
    valid_dates = data[data["_collection_date"].notna()].copy()
    order = patient_order or patient_order_values(data, entity_col)
    order = [patient for patient in order if patient in set(data[entity_col].astype(str))]
    ordered_groups = (
        [patient_group_labels.get(patient, MISSING_LABEL) or MISSING_LABEL for patient in order]
        if patient_group_labels
        else []
    )
    group_gap = 0.75 if patient_group_labels else 0.0
    group_breaks = sum(
        left != right for left, right in zip(ordered_groups, ordered_groups[1:])
    )
    current_y = len(order) + group_breaks * group_gap
    y_positions = {}
    previous_group = None
    for patient, group in zip(order, ordered_groups or [None] * len(order)):
        if previous_group is not None and group != previous_group:
            current_y -= group_gap
        y_positions[patient] = current_y
        current_y -= 1
        previous_group = group
    data["_y_position"] = data[entity_col].map(y_positions)
    valid_dates["_y_position"] = valid_dates[entity_col].map(y_positions)
    default_hover_cols = [
        column
        for column in [
            entity_col,
            sample_col,
            date_col,
            "sample_type",
            "sampling_stage",
            "treatment_group",
            "treatment_status",
            "relative_timepoint",
            "days_from_treatment_start",
            "drug_auc",
        ]
        if column in valid_dates
    ]
    hover_fields = [
        column
        for column in dict.fromkeys(hover_cols or default_hover_cols)
        if column in valid_dates.columns
    ]

    if color_col and color_col in valid_dates:
        valid_dates[color_col] = (
            valid_dates[color_col]
            .where(valid_dates[color_col].notna(), MISSING_LABEL)
            .astype(str)
            .replace({"": MISSING_LABEL, "nan": MISSING_LABEL, "NaT": MISSING_LABEL})
        )
    else:
        color_col = None

    if size_col and size_col in valid_dates.columns:
        original_size_values = pd.to_numeric(
            valid_dates[size_col],
            errors="coerce",
        ).replace(
            [float("inf"), float("-inf")],
            pd.NA,
        )

        if original_size_values.dropna().nunique() > 1:
            valid_dates[size_col] = original_size_values
            valid_dates["_marker_size_value"] = _scale_marker_sizes(
                original_size_values
            )
        else:
            size_col = None
    else:
        size_col = None

    if valid_dates.empty:
        figure = go.Figure()
        figure.update_layout(
            title="Longitudinal sample overview",
            xaxis_title=display_label(date_col),
            yaxis_title=display_label(entity_col),
            height=360,
            annotations=[
                {
                    "text": "No samples with valid collection dates are available.",
                    "xref": "paper",
                    "yref": "paper",
                    "x": 0.5,
                    "y": 0.5,
                    "showarrow": False,
                }
            ],
        )
        return figure

    tooltip_source_columns = [column for column in hover_fields if column != date_col]
    tooltip_columns = []
    for column in tooltip_source_columns:
        display_column = f"_tooltip_{column}"
        valid_dates[display_column] = valid_dates[column].map(_clean_display_value)
        tooltip_columns.append(display_column)
    date_insert_at = min(3, len(tooltip_columns))
    valid_dates["_tooltip_collection_date"] = valid_dates["_collection_date"].dt.strftime(
        "%d %b %Y"
    )
    tooltip_columns.insert(date_insert_at, "_tooltip_collection_date")
    label_map = {
        f"_tooltip_{entity_col}": "Patient",
        f"_tooltip_{sample_col}": "Sample",
        "_tooltip_collection_date": "Collection date",
    }
    hover_lines = []
    
    for index, column in enumerate(tooltip_columns):
        if column in label_map:
            label = label_map[column]
        else:
            clean_column = column.removeprefix("_tooltip_")
            label = display_label(clean_column)

        hover_lines.append(
            f"{label}: %{{customdata[{index}]}}"
        )

    figure = px.scatter(
        valid_dates,
        x="_collection_date",
        y="_y_position",
        color=color_col,
        size="_marker_size_value" if size_col else None,
        size_max=28,
        custom_data=tooltip_columns,
        color_discrete_sequence=px.colors.qualitative.Safe,
        title="Patient timeline",
    )
    marker_style = {"line": {"color": "white", "width": 0.8}}
    if not size_col:
        marker_style["size"] = 9

    figure.update_traces(
        hovertemplate="<br>".join(hover_lines) + "<extra></extra>",
        marker=marker_style,
    )

    if size_col:
        legend_values = _size_legend_values(valid_dates[size_col])
        scaled_legend_sizes = _scale_marker_sizes(
            legend_values,
            reference_values=valid_dates[size_col],
        )
        for index, (original_value, marker_size) in enumerate(
            zip(legend_values, scaled_legend_sizes)
        ):
            figure.add_trace(
                go.Scatter(
                    x=[None],
                    y=[None],
                    mode="markers",
                    marker={
                        "size": float(marker_size),
                        "color": "rgba(75, 85, 99, 0.72)",
                        "line": {"color": "white", "width": 0.8},
                    },
                    name=_format_size_legend_value(float(original_value)),
                    legendgroup="size_legend",
                    legendgrouptitle_text=display_label(size_col)
                    if index == 0
                    else None,
                    legendrank=1000 + index,
                    showlegend=True,
                    hoverinfo="skip",
                )
            )

    if connect_points:
        line_color = "rgba(85, 94, 104, 0.38)"
        line_sample_type_col = sample_type_col or (
            "sample_type" if "sample_type" in valid_dates else None
        )
        line_groups = [entity_col]
        if line_sample_type_col and line_sample_type_col in valid_dates:
            line_groups.append(line_sample_type_col)
        for _, group in valid_dates.groupby(line_groups, sort=False):
            group = group.sort_values(["_collection_date", sample_col])
            if len(group) < 2:
                continue
            figure.add_trace(
                go.Scatter(
                    x=group["_collection_date"],
                    y=group["_y_position"],
                    mode="lines",
                    line={"color": line_color, "width": 1.5},
                    hoverinfo="skip",
                    showlegend=False,
                )
            )

    y_min = min(y_positions.values()) if y_positions else 0
    y_max = max(y_positions.values()) if y_positions else 1
    if patient_group_labels:
        group_rows = []
        for patient in order:
            group_rows.append(
                {
                    "patient": patient,
                    "group": patient_group_labels.get(patient, MISSING_LABEL)
                    or MISSING_LABEL,
                    "position": y_positions[patient],
                }
            )
        group_frame = pd.DataFrame(group_rows)
        if not group_frame.empty:
            grouped = list(group_frame.groupby("group", sort=False))
            for group_name, group in grouped:
                group_top = float(group["position"].max())
                figure.add_annotation(
                    xref="paper",
                    yref="y",
                    x=-0.055,
                    y=group_top + 0.48,
                    text=f"<b>{group_name}</b>",
                    showarrow=False,
                    align="left",
                    xanchor="right",
                    font={"size": 12, "color": "#1f2937"},
                )
              
    figure.update_layout(
        height=max(380, min(820, 240 + 30 * max(len(order), 1) + 16 * group_breaks)),
        xaxis_title=display_label(date_col),
        yaxis_title="Patient",
        legend_title_text=display_label(color_col) if color_col else None,
        margin={
            "l": 135 if patient_group_labels else 20,
            "r": 20,
            "t": 60,
            "b": 40,
        },
    )
    figure.update_xaxes(type="date", tickformat="%Y-%m-%d")
    figure.update_yaxes(
        tickmode="array",
        tickvals=[y_positions[patient] for patient in order],
        ticktext=order,
        range=[y_min - 0.6, y_max + (0.95 if patient_group_labels else 0.6)],
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.16)",
        gridwidth=1,
    )
    return figure
