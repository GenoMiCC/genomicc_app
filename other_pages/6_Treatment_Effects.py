import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from other_pages.shared.src.analysis.drug_similarity import (
    matrix_permutation_test,
    response_similarity,
    synthetic_fingerprints,
    tanimoto_matrix,
)
from other_pages.treatment_effects.src.analysis.strain_community import (
    community_response,
    prediction_agreement,
    strain_correlations,
)
from src.components.filters import global_filters
from src.components.downloads import download_network, download_results
from src.components.dataset_selector import analysis_dataset_selector
from src.data.loaders import load_matrix, load_strain_sensitivity, load_table
from other_pages.treatment_effects.src.visualization.common import heatmap
from src.visualization.network_plots import matrix_network, matrix_network_tables
from src.services.exports import build_analysis_metadata

st.title("Treatment Effects")
dataset = analysis_dataset_selector({"microbiome", "drug_response"}, "treatment_dataset")
if dataset.get("is_temporary"):
    st.info(
        "Treatment Effects is unavailable for this temporary dataset. It requires treatment/control metadata plus a compatible single-strain response table. The upload remains available for Microbiome exploration."
    )
    st.stop()
global_filters()
meta = load_table("samples")
micro = load_matrix("microbiome")
met = load_matrix("metabolomics")
strain = load_strain_sensitivity()
drugs = sorted(strain.drug_id.unique())
group = st.segmented_control(
    "Analysis group",
    ["Community prediction", "Drug similarity"],
    default="Community prediction",
)
analysis = st.selectbox(
    "Analysis",
    (
        ["Strain vs community", "Prediction agreement"]
        if group == "Community prediction"
        else ["Chemical similarity", "Biological similarity", "Chemical vs biological"]
    ),
)
if analysis == "Strain vs community":
    method = st.radio("Correlation", ["Spearman", "Pearson"], horizontal=True)
    drug = st.selectbox("Drug", drugs, key="strain_drug")
    z = strain[strain.drug_id == drug].merge(
        community_response(micro, meta, drug), on="taxon_id"
    )
    summary = strain_correlations(micro, meta, strain, method)
    fig = px.scatter(
        z,
        x="growth_inhibition",
        y="delta_abundance",
        trendline="ols",
        hover_name="taxon_id",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(summary, use_container_width=True, hide_index=True)
    st.plotly_chart(
        px.bar(summary, x="drug_id", y="correlation", color="fdr"),
        use_container_width=True,
    )
    download_results(
        dataset_id="example_P1_001",
        analysis="strain_community_correlation",
        selection=drug,
        figure=fig,
        displayed=summary,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="strain_community_correlation",
            project="P1",
            selection=drug,
            parameters={
                "correlation_method": method,
                "fdr_method": "Benjamini-Hochberg",
            },
        ),
        key="treat_strain",
    )
elif analysis == "Prediction agreement":
    st.warning(
        "Exploratory model: baseline abundance × monoculture inhibition is not a validated biological model."
    )
    result = prediction_agreement(micro, meta, strain)
    st.dataframe(result, use_container_width=True, hide_index=True)
    download_results(
        dataset_id="example_P1_001",
        analysis="prediction_agreement",
        displayed=result,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="prediction_agreement",
            project="P1",
            parameters={"model": "baseline abundance x monoculture inhibition"},
        ),
        key="treat_predict",
    )
elif analysis == "Chemical similarity":
    chem = tanimoto_matrix(synthetic_fingerprints(drugs))
    threshold = st.slider("Tanimoto edge threshold", 0.1, 0.95, 0.6, 0.05)
    heat = heatmap(chem, "Synthetic fingerprint Tanimoto similarity")
    network = matrix_network(chem, threshold)
    nodes, edges = matrix_network_tables(chem, threshold)
    st.plotly_chart(heat, use_container_width=True)
    st.plotly_chart(network, use_container_width=True)
    params = build_analysis_metadata(
        dataset_id="example_P1_001",
        analysis="chemical_similarity",
        project="P1",
        parameters={
            "fingerprints": "synthetic",
            "metric": "Tanimoto",
            "edge_threshold": threshold,
        },
    )
    download_results(
        dataset_id="example_P1_001",
        analysis="tanimoto_similarity",
        figure=heat,
        matrix=chem,
        parameters=params,
        key="treat_chem_matrix",
    )
    download_network(
        dataset_id="example_P1_001",
        analysis="chemical_similarity_network",
        selection=f"threshold_{threshold}",
        figure=network,
        nodes=nodes,
        edges=edges,
        parameters=params,
        key="treat_chem_network",
    )
elif analysis == "Biological similarity":
    layer = st.selectbox("Response layer", ["Microbiome", "Metabolome"])
    metric = st.selectbox(
        "Similarity", ["Spearman", "Pearson", "Cosine", "Bray-Curtis"]
    )
    long = micro if layer == "Microbiome" else met
    x = (
        long.merge(meta[["sample_id", "treatment_id"]], on="sample_id")
        .query("treatment_id != 'DMSO'")
        .pivot_table(
            index="treatment_id", columns="feature_id", values="value", aggfunc="mean"
        )
    )
    bio = response_similarity(x, metric)
    heat = heatmap(bio, f"{layer} {metric} similarity")
    network = matrix_network(bio, 0.6)
    nodes, edges = matrix_network_tables(bio, 0.6)
    st.plotly_chart(heat, use_container_width=True)
    st.plotly_chart(network, use_container_width=True)
    params = build_analysis_metadata(
        dataset_id="example_P1_001",
        analysis="biological_similarity",
        project="P1",
        parameters={"layer": layer, "similarity_metric": metric, "edge_threshold": 0.6},
    )
    download_results(
        dataset_id="example_P1_001",
        analysis="biological_similarity",
        selection=f"{layer}_{metric}",
        figure=heat,
        matrix=bio,
        parameters=params,
        key="treat_bio_matrix",
    )
    download_network(
        dataset_id="example_P1_001",
        analysis="biological_similarity_network",
        selection=f"{layer}_{metric}",
        figure=network,
        nodes=nodes,
        edges=edges,
        parameters=params,
        key="treat_bio_network",
    )
else:
    x = (
        micro.merge(meta[["sample_id", "treatment_id"]], on="sample_id")
        .query("treatment_id != 'DMSO'")
        .pivot_table(
            index="treatment_id", columns="feature_id", values="value", aggfunc="mean"
        )
    )
    bio = response_similarity(x, "Spearman")
    chem = tanimoto_matrix(synthetic_fingerprints(drugs)).loc[bio.index, bio.index]
    indices = np.triu_indices(len(chem), 1)
    tri = pd.DataFrame(
        {"chemical": chem.values[indices], "biological": bio.values[indices]}
    )
    stat, p = matrix_permutation_test(chem, bio, 199)
    fig = px.scatter(tri, x="chemical", y="biological")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        f"Mantel-style Spearman association = {stat:.3f}; permutation p = {p:.4f}. Matrix entries are not treated as independent observations."
    )
    download_results(
        dataset_id="example_P1_001",
        analysis="chemical_vs_biological_similarity",
        figure=fig,
        displayed=tri,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="chemical_vs_biological_similarity",
            project="P1",
            parameters={
                "test": "Mantel-style label permutation",
                "permutations": 199,
                "statistic": stat,
                "p_value": p,
            },
        ),
        key="treat_compare",
    )
