"""Generic feature-centric overview across GenoMiCC datasets."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.components.cards import metric_row
from src.data.cross_dataset import (
    add_within_project_scaled_value,
    available_feature_types,
    collect_available_features,
    condition_summary,
    extract_feature_metadata,
    measurement_units_are_comparable,
    prepare_cross_dataset_measurements,
    preferred_condition_column,
    summarize_occurrences,
)
from src.data.discovery import discover_datasets
from src.data.metadata_semantics import display_label
from src.visualization.cross_dataset import (
    combined_feature_figure,
    feature_flow_figure,
    per_dataset_feature_figure,
)

st.title("Cross-Dataset Overview")

# Include session uploads alongside registered repository datasets.
catalogue = discover_datasets()
temporary_catalogue = pd.DataFrame(st.session_state.get("temporary_datasets", []))
if not temporary_catalogue.empty:
    catalogue = pd.concat([catalogue, temporary_catalogue], ignore_index=True)
records = catalogue.to_dict("records") if not catalogue.empty else []

feature_types = available_feature_types(records)
if not feature_types:
    st.info(
        "No registered or temporary datasets with feature-level tables are available."
    )
    st.stop()

default_feature_type_index = (
    feature_types.index("Gene") if "Gene" in feature_types else 0
)
feature_type = st.selectbox(
    "Feature type",
    feature_types,
    index=default_feature_type_index,
    key="cross_feature_type",
)
features = collect_available_features(records, feature_type)
if features.empty:
    st.info(f"No {feature_type.lower()} features were found in compatible datasets.")
    st.stop()

feature_options = list(features.index)
selected_index = st.selectbox(
    "Feature",
    feature_options,
    format_func=lambda index: (
        f"{features.at[index, 'feature_label']} · "
        f"{features.at[index, 'roles']} · "
        f"{int(features.at[index, 'datasets']):,} dataset"
        f"{'' if int(features.at[index, 'datasets']) == 1 else 's'}"
    ),
    key=f"cross_feature_{feature_type}",
)
selected_feature = features.at[selected_index, "feature_label"]
measurements = prepare_cross_dataset_measurements(
    records, feature_type, selected_feature
)

if measurements.empty:
    st.warning("The selected feature was not found in any readable dataset.")
    st.stop()

summary = summarize_occurrences(measurements)
st.markdown("**Found in**")
metric_row(
    [
        ("Projects", summary["projects"]),
        ("Datasets", summary["datasets"]),
        ("Samples", summary["samples"]),
    ]
)

feature_metadata = extract_feature_metadata(measurements)
unit_text = ", ".join(
    sorted(unit for unit in feature_metadata["unit"].dropna().astype(str).unique())
)
if unit_text:
    st.caption(f"Native measurement units/scales: {unit_text}")

st.subheader("Where is this feature found?")
overview = condition_summary(measurements)
if not overview.empty:
    st.plotly_chart(
        feature_flow_figure(overview),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    table = overview.copy()
    table["Condition field"] = table["condition_field"].map(display_label)
    table = table.rename(
        columns={
            "project_id": "Project",
            "dataset_name": "Dataset",
            "condition": "Condition",
            "samples": "Samples",
        }
    )
    st.dataframe(
        table[["Project", "Dataset", "Condition field", "Condition", "Samples"]],
        use_container_width=True,
        hide_index=True,
    )

st.subheader("Measurements across projects")
for (project_id, dataset_id, dataset_name, role), group in measurements.groupby(
    ["project_id", "dataset_id", "dataset_name", "role"],
    dropna=False,
    sort=True,
):
    measurement_label = group["measurement_label"].dropna().astype(str).iloc[0]
    units = sorted(group["unit"].dropna().astype(str).unique())
    y_label = measurement_label
    if len(units) == 1:
        y_label = f"{measurement_label} ({units[0]})"
    elif units:
        y_label = f"{measurement_label} (dataset-specific units)"

    st.markdown(f"**{project_id} · {dataset_name} · {group['role_label'].iloc[0]}**")
    color_col = preferred_condition_column(group)
    if color_col:
        st.caption(f"Grouped by {display_label(color_col)}")
    else:
        st.caption("No categorical condition metadata was available for grouping.")
    st.plotly_chart(
        per_dataset_feature_figure(group, color_col=color_col, y_label=y_label),
        use_container_width=True,
    )

with st.expander("Feature occurrence details", expanded=False):
    st.dataframe(feature_metadata, use_container_width=True, hide_index=True)

show_combined = st.checkbox("Show projects together", key="cross_show_combined")
if show_combined:
    # Compare raw values only when their measurement definitions agree.
    comparable = measurement_units_are_comparable(measurements)
    if comparable:
        label = measurements["measurement_label"].dropna().astype(str).iloc[0]
        units = sorted(measurements["unit"].dropna().astype(str).unique())
        y_label = f"{label} ({units[0]})" if units else label
        st.caption(
            "Combined raw values are shown because role, measurement label, and unit match."
        )
        combined = measurements.copy()
        y_col = "value"
    else:
        st.caption(
            "Raw values are not combined because roles, units, or scales differ. "
            "Showing within-project z-score instead."
        )
        combined = add_within_project_scaled_value(measurements)
        y_col = "within_project_scaled_value"
        y_label = "Within-project scaled value (z-score)"
    st.plotly_chart(
        combined_feature_figure(combined, y_col=y_col, y_label=y_label),
        use_container_width=True,
    )

with st.expander("Scientific safeguards", expanded=False):
    st.write(
        "Feature matching uses exact normalized IDs/names only: capitalization and "
        "extra whitespace are ignored, but synonyms, ontology mappings, identifier "
        "translation, unit conversion, statistical testing, and batch correction are "
        "not performed."
    )
