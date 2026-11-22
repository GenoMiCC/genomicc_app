import pandas as pd
import streamlit as st

from src.components.dataset_preview import render_file_preview_tab
from src.data.dataset_catalog import (
    dataset_file_records,
    identifier_table,
    safe_analysis_metadata,
)
from src.data.discovery import dataset_file, discover_datasets
from src.data.table_schema import read_dataset_table, summarize_metadata_attributes

st.title("Help & Data Guide")

st.subheader("Microbe-metabolite upload format")
st.write(
    "Microbe-metabolite experiments measure metabolite concentration or intensity "
    "across microbial strains or species. The Upload & Explore page accepts either "
    "long or wide measurement tables and stores both as the same canonical long table."
)
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Example long format**")
    st.dataframe(
        pd.DataFrame(
            {
                "metabolite": ["Acetate", "Acetate", "Butyrate"],
                "species": ["E. coli", "B. fragilis", "E. coli"],
                "replicate": ["Rep1", "Rep1", "Rep1"],
                "concentration_uM": [21.4, 8.7, 3.2],
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "In long format, each row represents one metabolite measurement for one "
        "strain/sample."
    )
with c2:
    st.markdown("**Example wide format**")
    st.dataframe(
        pd.DataFrame(
            {
                "species": ["E. coli", "B. fragilis", "A. muciniphila"],
                "replicate": ["Rep1", "Rep1", "Rep1"],
                "Acetate": [21.4, 8.7, 5.3],
                "Butyrate": [3.2, 10.6, 1.4],
                "Lactate": [12.8, 4.1, 7.2],
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "In wide format, metabolites are stored in separate columns. The app converts "
        "this internally to long format after the user confirms the mapping."
    )

st.markdown("**Canonical columns**")
st.dataframe(
    pd.DataFrame(
        {
            "Canonical field": [
                "metabolite",
                "measurement_value",
                "species_or_strain",
                "connection_id",
                "replicate",
                "sample_name",
            ],
            "Required": ["Yes", "Yes", "Yes", "Yes", "No", "No"],
        }
    ),
    use_container_width=True,
    hide_index=True,
)

with st.expander("Rule-based column suggestions", expanded=False):
    st.dataframe(
        pd.DataFrame(
            {
                "Semantic role": [
                    "Metabolite / compound",
                    "Metabolite measurement",
                    "Microbial abundance",
                    "Species / strain",
                    "Replicate",
                    "Sample / filename",
                    "Connection ID",
                ],
                "Candidate column-name keywords": [
                    "metabolite, compound, feature",
                    "concentration, intensity, value",
                    "abundance",
                    "species, strain, organism, taxon",
                    "rep, replicate",
                    "sample, filename, file",
                    "sample_id, index_column, index, id",
                ],
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.write(
        "Suggestions are based only on column names. They are never silently accepted; "
        "the user confirms or changes the mapping in Upload & Explore."
    )

# Use example datasets for the guide's table previews.
catalogue = discover_datasets()
if "is_example" in catalogue:
    catalogue = catalogue[catalogue["is_example"].fillna(False)].copy()

st.subheader("Choose a dataset")
projects = ["All", *sorted(catalogue.project_id.unique())]
c1, c2 = st.columns(2)
project = c1.selectbox("Project", projects, key="help_project")
filtered = (
    catalogue.copy()
    if project == "All"
    else catalogue[catalogue.project_id == project].copy()
)
if filtered.empty:
    st.info("No datasets are available for the selected project.")
    st.stop()

dataset_lookup = filtered.set_index("dataset_id")
dataset_id = c2.selectbox(
    "Dataset",
    filtered.dataset_id,
    format_func=lambda selected: dataset_lookup.loc[selected, "dataset_name"],
    key="help_dataset",
)
row = dataset_lookup.loc[dataset_id]
file_records = dataset_file_records(row)

st.markdown(f"### {row.dataset_name}")
st.caption(
    f"{row.project_id}" + (f" · {row.producing_group}" if row.producing_group else "")
)

st.subheader("Metadata fields and structure")
analysis_metadata = safe_analysis_metadata(row)
if analysis_metadata.empty:
    st.info("No sample-level metadata file is available for this dataset.")
else:
    st.dataframe(
        summarize_metadata_attributes(analysis_metadata),
        use_container_width=True,
        hide_index=True,
    )

with st.expander("Automatic metadata summary charts", expanded=False):
    st.write(
        "Upload & Explore renders compact metadata charts automatically: low-cardinality "
        "categorical fields use pie charts, categorical fields with more levels use bar "
        "charts, continuous numeric fields use distribution plots, date fields use "
        "count-over-time lines, and ID-like or extremely high-cardinality fields are "
        "skipped."
    )

st.subheader("Dataset contents & previews")
role_options = [record["role"] for record in file_records]
if not role_options:
    st.warning("No files are registered for this dataset.")
else:
    role_lookup = {record["role"]: record for record in file_records}
    overview = pd.DataFrame(file_records)[
        ["category", "label", "dimensions", "filename"]
    ]
    st.dataframe(overview, use_container_width=True, hide_index=True)
    tabs = st.tabs([role_lookup[role]["label"] for role in role_options])
    for tab, role in zip(tabs, role_options):
        with tab:
            path = dataset_file(row, role)
            if path and path.exists():
                render_file_preview_tab(
                    role=role,
                    filename=role_lookup[role]["filename"],
                    data=read_dataset_table(path),
                    dataset_id=dataset_id,
                    key_prefix="download_help",
                )
            else:
                st.warning(
                    "The selected file is listed in metadata but is unavailable."
                )

with st.expander("Common identifiers", expanded=False):
    identifiers = identifier_table(row)
    if identifiers.empty:
        st.write("Common identifier: Not determined from the available example files.")
    else:
        st.dataframe(identifiers, use_container_width=True, hide_index=True)

with st.expander("References & visual resources", expanded=False):
    st.write(
        "Dataset structure views are generated dynamically from repository dataset "
        "metadata and rendered with app-local HTML/CSS."
    )
    st.write("No third-party static visual assets are used in this data guide.")
