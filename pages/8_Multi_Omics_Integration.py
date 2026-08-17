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
from src.visualization.network_plots import matrix_network, matrix_network_tables
from src.services.exports import build_analysis_metadata

st.set_page_config(page_title="Multi-Omics Integration", layout="wide")
st.title("Multi-Omics Integration")
dataset = analysis_dataset_selector({"microbiome", "metabolomics"}, "multi_dataset")
dataset_id = dataset["dataset_id"]
project_id = dataset["project_id"]
if dataset.get("is_temporary"):
    sequencing_role = sequencing_role_selector(dataset, "multi_sequencing_role")
    st.caption(
        f"Associating the uploaded {sequencing_role.upper() if sequencing_role=='wgs' else sequencing_role} table with metabolomics."
    )
    meta = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "sample_metadata"
    ).rename(columns={"treatment": "treatment_id"})
    micro = load_dataset_matrix(
        dataset["dataset_path"], dataset["files"], sequencing_role
    )
    met = load_dataset_matrix(dataset["dataset_path"], dataset["files"], "metabolomics")
    drug = "All uploaded samples"
    donor_options = (
        ["All", *sorted(meta.donor_id.dropna().unique())]
        if "donor_id" in meta
        else ["All"]
    )
    donor = st.selectbox("Donor", donor_options)
    ids = meta
else:
    global_filters()
    meta = load_table("samples")
    micro = load_matrix("microbiome")
    met = load_matrix("metabolomics")
    drug = st.selectbox(
        "Treatment",
        sorted(meta.loc[meta.treatment_id != "DMSO", "treatment_id"].unique()),
    )
    donor = st.selectbox("Donor", ["All", *sorted(meta.donor_id.unique())])
    ids = meta[meta.treatment_id.isin(["DMSO", drug])]
if donor != "All" and "donor_id" in ids:
    ids = ids[ids.donor_id == donor]
associations = feature_associations(
    micro[micro.sample_id.isin(ids.sample_id)],
    met[met.sample_id.isin(ids.sample_id)],
    20,
)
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
rho = st.slider("Minimum |correlation|", 0.1, 0.95, 0.6, 0.05)
fdr = st.slider("Maximum FDR", 0.01, 0.5, 0.1, 0.01)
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
    selection=drug,
    filters={"donor": donor},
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
    selection=drug,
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
        selection=drug,
        figure=network,
        nodes=nodes,
        edges=edges,
        parameters=params,
        key="multi_network",
    )
else:
    st.info("No associations pass the selected thresholds.")
st.info(
    "Future method interfaces: Pearson, distance correlation, SparCC, and joint-RPCA. Only Spearman is calculated in this prototype."
)
