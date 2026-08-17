from pathlib import Path
import re
import pandas as pd
import streamlit as st
from src.data.discovery import dataset_file,discover_datasets
from src.data.example_dataset_descriptions import get_example_dataset_about
from src.services.exports import dataframe_csv,export_filename

st.set_page_config( page_title="Data Explorer", layout="wide",)

st.title("Data Explorer")


def read_dataset_table(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def file_dimension(row: pd.Series, role: str) -> str:
    path = dataset_file(row, role)
    if not path or not path.exists():
        return "Unavailable"
    try:
        data = read_dataset_table(path)
    except Exception:
        return "Unreadable"
    return f"({data.shape[0]:,}, {data.shape[1]:,})"


def about_bullets(text: str) -> list[str]:
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=\.)\s+", str(text).strip())
        if sentence.strip()
    ]


@st.cache_data
def summarize_metadata_levels(df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for col in df.columns:
        vc = df[col].dropna().astype(str).value_counts()
        out.append(
            {
                "ATTRIBUTES": col,
                "LEVELS": list(vc.index),
                "COUNTS": list(vc.values),
            }
        )
    return pd.DataFrame(out)

catalogue = discover_datasets()
temporary = st.session_state.get("temporary_datasets", [])

if temporary:
    temporary_catalogue = pd.DataFrame(temporary)
    catalogue = pd.concat(
        [catalogue, temporary_catalogue],
        ignore_index=True,
        sort=False,
    )

st.subheader("Dataset catalogue")

# -----------------------------
# Filters
# -----------------------------
projects = ["All", *sorted(catalogue.project_id.unique())]
c1, c2 = st.columns(2)
project = c1.selectbox(
    "Project",
    projects,
    help=(
        "Choose All to view every consortium project, or select one project "
        "to narrow the dataset catalogue."
    ),
)

if project == "All":
    filtered = catalogue
else:
    filtered = catalogue[catalogue.project_id == project]

omics_values = sorted({omic for values in filtered.omics for omic in values})
omics = c2.selectbox(
    "Omics type",
    ["All", *omics_values],
    help=(
        "Choose All to view every data type, or select a specific omics type "
        "to show only datasets that include it. For example, selecting "
        "metabolomics shows datasets with metabolomics data."
    ),
)

if omics != "All":
    filtered = filtered[
        filtered.omics.apply(lambda values: omics in values)
    ]

if filtered.empty:
    st.info("No datasets match these filters.")
    st.stop()

# -----------------------------
# Dataset catalogue table
# -----------------------------
display = (
    filtered
    .assign(Omics=filtered.omics.apply(lambda values: " + ".join(values)))
    [["project_id", "dataset_name", "Omics"]]
    .rename(
        columns={
            "project_id": "Project",
            "dataset_name": "Dataset",
        }
    )
)

st.dataframe(
    display,
    width="stretch",
    hide_index=True,
)

# -----------------------------
# Dataset selection
# -----------------------------
dataset_lookup = filtered.set_index("dataset_id")

dataset_id = st.selectbox(
    "Dataset",
    filtered.dataset_id,
    format_func=lambda dataset_id: dataset_lookup.loc[dataset_id, "dataset_name"],
    help=(
        "Choose a dataset to inspect its description, producing group, "
        "available omics, files, dimensions, and preview table."
    ),
)

row = dataset_lookup.loc[dataset_id]

# -----------------------------
# Dataset status notes
# -----------------------------
if row.is_example:
    st.info(
        "**Example dataset**  \n"
        "Synthetic data for demonstrating portal functionality."
    )

elif row.get("is_temporary", False):
    st.info(
        "**Temporary uploaded dataset**  \n"
        "Available only in this browser session."
    )

# -----------------------------
# Example dataset context
# -----------------------------
about_dataset = get_example_dataset_about(dataset_id)

if row.is_example and about_dataset:
    with st.expander("About this dataset", expanded=False):
        st.markdown(f"**Description:** {row.description}")
        st.markdown("**About this dataset:**")
        for bullet in about_bullets(str(about_dataset["about"])):
            st.markdown(f"- {bullet}")

        st.markdown(f"**Common identifier:** {about_dataset['common_identifier']}")
        st.markdown(f"**Producing group:** {row.producing_group}")
        st.markdown(f"**Available omics:** {', '.join(row.omics)}")

# -----------------------------
# Dataset description
# -----------------------------
if not (row.is_example and about_dataset):
    st.markdown(
        f"""
**Description:** {row.description}

**Producing group:** {row.producing_group}

**Available omics:** {", ".join(row.omics)}
"""
    )

# -----------------------------
# Sample count
# -----------------------------
sample_path = dataset_file(row, "sample_metadata")

if sample_path and sample_path.exists():
    sample_count = len(pd.read_csv(sample_path))
else:
    sample_count = 0

st.metric("Samples", sample_count)

# -----------------------------
# Available files
# -----------------------------
files = pd.DataFrame(
    [
        {
            "Role": role,
            "File": name,
            "File dimension (rows, columns)": file_dimension(row, role),
        }
        for role, name in row.files.items()
    ]
)

st.dataframe(
    files,
    width="stretch",
    hide_index=True,
)

# -----------------------------
# File preview
# -----------------------------
role = st.selectbox(
    "Preview file role",
    list(row.files),
    help="Choose which file in the selected dataset to preview and download.",
)

path = dataset_file(row, role)

if path and path.exists():
    full_data = read_dataset_table(path)
    data = full_data.head(30)

    st.caption("Preview limited to 30 rows.")

    st.dataframe(
        data,
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        label="Download full selected table",
        data=dataframe_csv(full_data),
        file_name=export_filename(
            dataset_id,
            f"data_explorer_{role}",
            "full",
            "csv",
        ),
        mime="text/csv",
    )

    if role in {"sample_metadata", "clinical_metadata"}:
        st.subheader("Metadata attribute levels")
        st.caption(
            "Levels and counts are calculated from the full selected metadata table."
        )
        st.dataframe(
            summarize_metadata_levels(full_data),
            width="stretch",
            hide_index=True,
        )

else:
    st.warning("The selected file is listed in metadata but is unavailable.")
