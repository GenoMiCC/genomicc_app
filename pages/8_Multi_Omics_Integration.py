import pandas as pd
import plotly.express as px
import streamlit as st
from src.analysis.multiomics import feature_associations
from src.components.filters import global_filters
from src.components.downloads import download_network, download_results
from src.components.dataset_selector import (
    analysis_dataset_selector,
    sequencing_role_selector,
)
from src.data.loaders import (
    load_dataset_matrix,
    load_dataset_role,
    load_matrix,
    load_table,
)
from src.data.metadata_semantics import find_patient_id_column, find_treatment_column
from src.visualization.network_plots import matrix_network, matrix_network_tables
from src.services.exports import build_analysis_metadata


CONTROL_LABELS = {
    "control",
    "dmso",
    "vehicle",
    "untreated",
    "no treatment",
    "none",
    "baseline",
}


def _metadata_values(metadata: pd.DataFrame, field: str | None) -> list[str]:
    if not field or field not in metadata:
        return []
    values = metadata[field].dropna().astype(str)
    return sorted(value for value in values.unique() if value.strip())


def _treatment_field(metadata: pd.DataFrame) -> str | None:
    return find_treatment_column(metadata)


def _entity_field(metadata: pd.DataFrame) -> str | None:
    return find_patient_id_column(metadata)


def _control_values(values: list[str]) -> list[str]:
    return [value for value in values if value.strip().lower() in CONTROL_LABELS]


def _filter_by_optional_value(
    metadata: pd.DataFrame, field: str | None, value: str
) -> pd.DataFrame:
    if not field or field not in metadata or value == "All":
        return metadata
    return metadata[metadata[field].astype(str) == value]


st.title("Multi-Omics Integration")
dataset = analysis_dataset_selector({"microbiome", "metabolomics"}, "multi_dataset")
dataset_id = dataset["dataset_id"]
project_id = dataset["project_id"]
if dataset.get("is_temporary"):
    sequencing_role = sequencing_role_selector(dataset, "multi_sequencing_role")
    st.caption(
        "Associating the uploaded "
        f"{sequencing_role.upper() if sequencing_role == 'wgs' else sequencing_role} "
        "table with metabolomics."
    )
    meta = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "sample_metadata"
    )
    micro = load_dataset_matrix(
        dataset["dataset_path"], dataset["files"], sequencing_role
    )
    met = load_dataset_matrix(dataset["dataset_path"], dataset["files"], "metabolomics")
else:
    global_filters()
    meta = load_table("samples")
    micro = load_matrix("microbiome")
    met = load_matrix("metabolomics")

if "sample_id" not in meta:
    st.warning("Sample metadata does not include a sample_id column for this dataset.")
    st.stop()

meta = meta.copy()
meta["sample_id"] = meta["sample_id"].astype(str)
treatment_field = _treatment_field(meta)
treatment_values = _metadata_values(meta, treatment_field)
entity_field = _entity_field(meta)
entity_values = _metadata_values(meta, entity_field)
ids = meta
treatment_selection = "All available samples"

controls = st.columns(2)
with controls[0]:
    if treatment_field and treatment_values:
        treatment_options = ["All available samples", *treatment_values]
        non_control_values = [
            value
            for value in treatment_values
            if value.strip().lower() not in CONTROL_LABELS
        ]
        default_value = (
            non_control_values[0] if non_control_values else treatment_values[0]
        )
        treatment_selection = st.selectbox(
            f"Treatment / therapy ({treatment_field})",
            treatment_options,
            index=treatment_options.index(default_value),
        )
        if treatment_selection != "All available samples":
            selected_values = [treatment_selection]
            if treatment_field in {"treatment_id", "treatment", "drug_id", "drug"}:
                selected_values.extend(_control_values(treatment_values))
            ids = ids[ids[treatment_field].astype(str).isin(selected_values)]
    else:
        st.selectbox(
            "Treatment / therapy",
            ["No treatment metadata available"],
            disabled=True,
        )
with controls[1]:
    if entity_field and entity_values:
        entity = st.selectbox(f"Entity ({entity_field})", ["All", *entity_values])
        ids = _filter_by_optional_value(ids, entity_field, entity)
    else:
        entity = "All"
        st.selectbox("Entity", ["No entity metadata available"], disabled=True)

shared_sample_ids = set(ids["sample_id"]) & set(micro["sample_id"].astype(str)) & set(
    met["sample_id"].astype(str)
)
if not shared_sample_ids:
    st.info("No samples are shared across the selected metadata and omics tables.")
    st.stop()

associations = feature_associations(
    micro[micro["sample_id"].astype(str).isin(shared_sample_ids)],
    met[met["sample_id"].astype(str).isin(shared_sample_ids)],
    20,
)
if associations.empty:
    st.info("No feature associations could be calculated for the selected samples.")
    st.stop()
corr = associations.pivot(index="feature_a", columns="feature_b", values="correlation")
heat = px.imshow(
    corr,
    aspect="auto",
    color_continuous_scale="RdBu_r",
    zmin=-1,
    zmax=1,
    title="Microbiome × metabolite Spearman associations",
)
st.plotly_chart(heat, use_container_width=True)

col1, col2 = st.columns(2)

with col1:
    rho = st.slider(
        "Minimum |correlation|",
        0.1, 0.95, 0.6, 0.05
    )

with col2:
    fdr = st.slider(
        "Maximum FDR",
        0.01, 0.5, 0.1, 0.01
    )

selected = associations[
    (associations.correlation.abs() >= rho) & (associations.fdr <= fdr)
]
st.subheader("Strongest associations")
st.dataframe(
    pd.concat(
        [
            associations.nsmallest(10, "correlation"),
            associations.nlargest(10, "correlation"),
        ]
    ).drop_duplicates(),
    use_container_width=True,
    hide_index=True,
)
params = build_analysis_metadata(
    dataset_id=dataset_id,
    analysis="multiomics_associations",
    project=project_id,
    selection=treatment_selection,
    filters={
        "treatment_field": treatment_field,
        "entity_field": entity_field,
        "entity": entity,
    },
    parameters={
        "correlation_method": "Spearman",
        "absolute_correlation_threshold": rho,
        "fdr_threshold": fdr,
        "fdr_method": "Benjamini-Hochberg",
    },
)
download_results(
    dataset_id=dataset_id,
    analysis="multiomics_associations",
    selection=treatment_selection,
    figure=heat,
    displayed=selected,
    full=associations,
    matrix=corr,
    parameters=params,
    key="multi_assoc",
)
if len(selected):
    network_matrix = selected.pivot(
        index="feature_a", columns="feature_b", values="correlation"
    ).fillna(0)
    network = matrix_network(network_matrix, rho, True)
    nodes, edges = matrix_network_tables(network_matrix, rho, True)
    st.plotly_chart(network, use_container_width=True)
    download_network(
        dataset_id=dataset_id,
        analysis="multiomics_network",
        selection=treatment_selection,
        figure=network,
        nodes=nodes,
        edges=edges,
        parameters=params,
        key="multi_network",
    )
else:
    st.info("No associations pass the selected thresholds.")
st.info(
    "Only Spearman is calculated in this prototype. Future method interfaces such as Pearson, joint-RPCA will be added. "
)
