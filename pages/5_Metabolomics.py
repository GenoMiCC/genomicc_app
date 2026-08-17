import numpy as np
import plotly.express as px
import streamlit as st
from src.analysis.differential import paired_differential
from src.analysis.metabolite_enrichment import over_representation
from src.analysis.ordination import pca_scores, pcoa_with_distance, wide_matrix
from src.components.filters import filtered_metadata, global_filters
from src.components.downloads import download_results
from src.components.dataset_selector import analysis_dataset_selector
from src.data.loaders import (
    load_dataset_matrix,
    load_dataset_role,
    load_matrix,
    load_table,
)
from src.visualization.common import volcano
from src.visualization.metabolomics_plots import score_plot
from src.services.exports import build_analysis_metadata

st.set_page_config(page_title="Metabolomics", layout="wide")
st.title("Metabolomics")


@st.cache_data(show_spinner=False)
def cached_pca(data):
    return pca_scores(data)


@st.cache_data(show_spinner=False)
def cached_pcoa(data):
    return pcoa_with_distance(data)


dataset = analysis_dataset_selector({"metabolomics"}, "met_dataset")
dataset_id = dataset["dataset_id"]
project_id = dataset["project_id"]
if dataset.get("is_temporary"):
    meta = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "sample_metadata"
    ).rename(columns={"treatment": "treatment_id"})
    met = load_dataset_matrix(dataset["dataset_path"], dataset["files"], "metabolomics")
    ann = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "metabolite_annotations"
    ).rename(
        columns={
            "HMDB_id": "hmdb_id",
            "HMDB_superclass": "hmdb_superclass",
            "HMDB_class": "hmdb_class",
            "HMDB_subclass": "hmdb_subclass",
        }
    )
    for col, default in {
        "donor_id": "Uploaded",
        "treatment_id": "Uploaded",
        "control_type": "",
        "pair_id": None,
    }.items():
        if col not in meta:
            meta[col] = meta.sample_id if col == "pair_id" else default
else:
    meta = filtered_metadata(global_filters())
    met = load_matrix("metabolomics")
    met = met[met.sample_id.isin(meta.sample_id)]
    ann = load_table("metabolites")
if met.empty:
    st.warning("No metabolomics samples match the active filters.")
    st.stop()
group = st.segmented_control(
    "Analysis group",
    ["Global structure", "Feature response"],
    default="Global structure",
)
analysis = st.selectbox(
    "Analysis",
    (
        ["PCA / PCoA"]
        if group == "Global structure"
        else ["Differential metabolites", "Pathway / class enrichment"]
    ),
)
if analysis == "PCA / PCoA":
    mode = st.radio("Ordination", ["PCA", "PCoA (Bray-Curtis)"], horizontal=True)
    color = st.selectbox("Color by", ["treatment_id", "donor_id", "control_type"])
    if mode == "PCA":
        scores = cached_pca(met)
        distance = None
    else:
        scores, distance = cached_pcoa(met)
    x, y = ("PC1", "PC2") if mode == "PCA" else ("PCo1", "PCo2")
    fig = score_plot(scores, meta, x, y, color)
    st.plotly_chart(fig, use_container_width=True)
    download_results(
        dataset_id=dataset_id,
        analysis=f"metabolomics_{mode.split()[0].lower()}",
        figure=fig,
        displayed=scores,
        matrix=distance,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis=mode,
            project=project_id,
            parameters={
                "color": color,
                "transform": "log1p" if mode == "PCA" else None,
                "distance_metric": "braycurtis" if mode != "PCA" else None,
            },
        ),
        key="met_global",
    )
    xmat = wide_matrix(met, "log1p")
    selected = xmat.var().nlargest(40).index
    st.plotly_chart(
        px.imshow(
            xmat[selected].iloc[:80],
            aspect="auto",
            color_continuous_scale="Viridis",
            title="Top-variable feature heatmap (first 80 samples)",
        ),
        use_container_width=True,
    )
elif analysis == "Differential metabolites":
    drugs = sorted(meta.loc[meta.treatment_id != "DMSO", "treatment_id"].unique())
    paired = "DMSO" in set(meta.treatment_id) and bool(drugs)
    if not paired:
        st.info(
            "Differential feature analysis requires treatment, matched DMSO control, and pair metadata."
        )
        st.stop()
    drug = st.selectbox("Treatment", drugs, key="met_drug")
    result = (
        paired_differential(met, meta, drug).merge(ann, on="feature_id", how="left")
        if not ann.empty
        else paired_differential(met, meta, drug)
    )
    fig = volcano(result)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(result, use_container_width=True, hide_index=True)
    significant = result[result.fdr < 0.05].head(30).feature_id
    xmat = wide_matrix(met, "log1p")
    if len(significant):
        st.plotly_chart(
            px.imshow(
                xmat[significant], aspect="auto", title="Significant metabolite heatmap"
            ),
            use_container_width=True,
        )
    else:
        st.info("No metabolites pass FDR < 0.05 for this selection.")
    download_results(
        dataset_id=dataset_id,
        analysis="differential_metabolites",
        selection=f"{drug}_vs_DMSO",
        figure=fig,
        displayed=result[result.fdr < 0.05],
        full=result,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="differential_metabolites",
            project=project_id,
            selection=drug,
            parameters={
                "comparison": "matched DMSO",
                "test": "paired t-test",
                "fdr_method": "Benjamini-Hochberg",
                "display_fdr_threshold": 0.05,
            },
        ),
        key="met_diff",
    )
else:
    available = [
        c for c in ["hmdb_superclass", "hmdb_class", "hmdb_subclass"] if c in ann
    ]
    if not available:
        st.info(
            "HMDB enrichment is unavailable because metabolite annotations with an HMDB category were not supplied."
        )
        st.stop()
    drugs = sorted(meta.loc[meta.treatment_id != "DMSO", "treatment_id"].unique())
    if "DMSO" not in set(meta.treatment_id) or not drugs:
        st.info(
            "HMDB enrichment additionally requires matched treatment/control metadata."
        )
        st.stop()
    drug = st.selectbox("Treatment", drugs, key="enrich_drug")
    result = paired_differential(met, meta, drug)
    category = st.selectbox("Annotation level", available)
    enrich = over_representation(result, ann, category, 0.1)
    fig = px.scatter(
        enrich,
        x="enrichment_score",
        y="category",
        size="significant",
        color="fdr",
        color_continuous_scale="Blues_r",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(enrich, use_container_width=True, hide_index=True)
    download_results(
        dataset_id=dataset_id,
        analysis="metabolite_enrichment",
        selection=drug,
        figure=fig,
        displayed=enrich,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="metabolite_enrichment",
            project=project_id,
            selection=drug,
            parameters={
                "annotation_level": category,
                "fdr_method": "Benjamini-Hochberg",
            },
        ),
        key="met_enrich",
    )
