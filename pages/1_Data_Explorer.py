import streamlit as st

from src.components.analysis_tree import analysis_items_from_roles, render_available_analyses
from src.components.dataset_structure import (
    render_dataset_structure as shared_render_dataset_structure,
)
from src.components.metadata_summary import render_dataset_metadata_overview
from src.data.dataset_catalog import (
    dataset_file_records,
    # dynamic_questions,
    example_and_temporary_catalogue,
    safe_analysis_metadata,
    sample_level_ids,
    sample_summary,
)

st.title("Data Explorer")

catalogue = example_and_temporary_catalogue(st.session_state.get("temporary_datasets", []))

st.subheader("Choose a dataset")

projects = sorted(
    catalogue["project_id"]
    .dropna()
    .astype(str)
    .unique()
)

c1, c2 = st.columns(2)
project = c1.selectbox(
    "Project",
    projects,
    help="Select a consortium project to view its available datasets.",
)

filtered = catalogue[catalogue["project_id"].astype(str) == project].copy()

if filtered.empty:
    st.info("No datasets are available for the selected project.")
    st.stop()

dataset_lookup = filtered.set_index("dataset_id")

dataset_id = c2.selectbox(
    "Dataset",
    filtered.dataset_id,
    format_func=lambda selected: dataset_lookup.loc[selected, "dataset_name"],
    help=(
        "Choose a dataset to inspect its description, producing group, "
        "available omics, files, dimensions, and preview table."
    ),
)

row = dataset_lookup.loc[dataset_id]

file_records = dataset_file_records(row)
analysis_metadata = safe_analysis_metadata(row)
summary = sample_summary(row)
sampling_stages = (
    analysis_metadata["sampling_stage"].dropna().nunique()
    if "sampling_stage" in analysis_metadata
    else None
)

st.markdown(f"### {row.dataset_name}")
st.caption(
    f"{row.project_id}" + (f" · {row.producing_group}" if row.producing_group else "")
)

metric_cols = st.columns(5)
metric_cols[0].metric("Biological samples", summary["samples"])
metric_cols[1].metric("Patients / donors", summary["patients"])
metric_cols[2].metric("Data types", len(row.omics))
metric_cols[3].metric("Files", len(row.files))
metric_cols[4].metric(
    "Sampling stages",
    f"{sampling_stages:,}" if sampling_stages else "—",
)

if row.get("sample_type"):
    st.caption("Biological material: " + " · ".join(row.sample_type))
if row.omics:
    st.caption("Available data types: " + " · ".join(row.omics))

# with st.expander("About this dataset", expanded=False):
#     st.info(str(row.description))
#     st.markdown("**Example questions**")
#     for question in dynamic_questions(row):
#         st.markdown(f"- {question}")
#     st.caption(
#         "This is a minimal demonstration dataset and may not contain every data type "
#         "planned by the project."
#     )

st.subheader("Dataset structure")
st.caption(
    "Files are grouped by data type. Dimensions describe the most likely unit "
    "of observation for each file, rather than treating every row as a biological sample."
)
shared_render_dataset_structure(row.dataset_name, file_records)

st.subheader("Available analyses")
analyses = analysis_items_from_roles(set(row.files))
if analyses:
    render_available_analyses(analyses)
else:
    st.info("No analysis template is currently mapped to this file combination.")

st.subheader("Metadata overview")
render_dataset_metadata_overview(row)

selected_sample_ids = sample_level_ids(row)
active_filters = {}

st.session_state["selected_project_id"] = row.project_id
st.session_state["selected_dataset_id"] = dataset_id
st.session_state["selected_sample_ids"] = sorted(selected_sample_ids)
st.session_state["active_sample_filters"] = active_filters
