import pandas as pd
import plotly.express as px
import streamlit as st
from src.analysis.differential import demo_taxonomic_results
from src.analysis.diversity import alpha_diversity, paired_tests
from src.analysis.ordination import pcoa_with_distance
from src.components.downloads import download_results
from src.components.filters import filtered_metadata, global_filters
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
from src.visualization.common import volcano
from src.visualization.metabolomics_plots import score_plot
from src.visualization.microbiome_plots import composition_plot, paired_plot
from src.services.exports import build_analysis_metadata

st.set_page_config(page_title="Microbiome", layout="wide")
st.title("Microbiome")


@st.cache_data(show_spinner=False)
def cached_alpha(data):
    return alpha_diversity(data)


@st.cache_data(show_spinner=False)
def cached_pcoa(data, metric):
    return pcoa_with_distance(data, metric)


dataset = analysis_dataset_selector({"microbiome"}, "micro_dataset")
dataset_id = dataset["dataset_id"]
project_id = dataset["project_id"]
if dataset.get("is_temporary"):
    sequencing_role = sequencing_role_selector(dataset, "micro_sequencing_role")
    st.caption(
        f"Using the uploaded {sequencing_role.upper() if sequencing_role=='wgs' else sequencing_role} processed sequencing table."
    )
    meta = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "sample_metadata"
    ).rename(columns={"treatment": "treatment_id"})
    micro = load_dataset_matrix(
        dataset["dataset_path"], dataset["files"], sequencing_role
    )
    taxonomy = load_dataset_role(dataset["dataset_path"], dataset["files"], "taxonomy")
    for col, default in {
        "donor_id": "Uploaded",
        "treatment_id": "Uploaded",
        "control_type": "",
        "time_point": "",
        "pair_id": None,
    }.items():
        if col not in meta:
            meta[col] = meta.sample_id if col == "pair_id" else default
    if taxonomy.empty:
        features = sorted(micro.feature_id.unique())
        taxonomy = pd.DataFrame(
            {"feature_id": features, "genus": features, "species": features}
        )
    for col in ["kingdom", "phylum", "class", "family"]:
        if col not in taxonomy:
            taxonomy[col] = "Not provided"
else:
    meta = filtered_metadata(global_filters())
    micro = load_matrix("microbiome")
    micro = micro[micro.sample_id.isin(meta.sample_id)]
    taxonomy = load_table("taxonomy")
if micro.empty:
    st.warning("No microbiome samples match the active filters.")
    st.stop()
group = st.segmented_control(
    "Analysis group", ["Diversity", "Taxonomic response"], default="Diversity"
)
options = (
    ["Alpha diversity", "Beta diversity"]
    if group == "Diversity"
    else ["Composition", "Differential abundance"]
)
analysis = st.selectbox("Analysis", options)
if analysis == "Alpha diversity":
    alpha = cached_alpha(micro).merge(meta, on="sample_id")
    metric = st.selectbox("Metric", ["Shannon", "Simpson", "Observed taxa"])
    method = st.selectbox("Paired test", ["Wilcoxon", "Paired t-test"])
    drugs = sorted(alpha.loc[alpha.treatment_id != "DMSO", "treatment_id"].unique())
    paired = "DMSO" in set(alpha.treatment_id) and bool(drugs)
    if paired:
        drug = st.selectbox("Treatment", drugs, key="alpha_drug")
        fig = paired_plot(alpha, metric, drug)
        result = paired_tests(alpha, metric, method)
        selection = f"{drug}_vs_DMSO"
    else:
        drug = "all_samples"
        selection = drug
        result = alpha[["sample_id", metric, "donor_id", "treatment_id"]]
        fig = px.scatter(
            result,
            x="sample_id",
            y=metric,
            color="treatment_id",
            title=f"{metric} across uploaded samples",
        )
        st.info(
            "Paired treatment statistics are unavailable because treatment, DMSO, and pair metadata are not all present."
        )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(result, use_container_width=True, hide_index=True)
    download_results(
        dataset_id=dataset_id,
        analysis=f"microbiome_{metric}",
        selection=selection,
        figure=fig,
        displayed=result,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="alpha_diversity",
            project=project_id,
            selection=drug,
            parameters={
                "metric": metric,
                "paired_test": method if paired else None,
                "fdr_method": "Benjamini-Hochberg" if paired else None,
            },
        ),
        key="micro_alpha",
    )
elif analysis == "Beta diversity":
    metric = st.radio("Distance", ["braycurtis", "jaccard"], horizontal=True)
    scores, distance = cached_pcoa(micro, metric)
    color = st.selectbox("Color by", ["treatment_id", "donor_id"])
    fig = score_plot(scores, meta, "PCo1", "PCo2", color)
    st.plotly_chart(fig, use_container_width=True)
    download_results(
        dataset_id=dataset_id,
        analysis="microbiome_pcoa",
        selection=metric,
        figure=fig,
        displayed=scores,
        matrix=distance,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="microbiome_pcoa",
            project=project_id,
            parameters={"distance_metric": metric, "color": color},
        ),
        key="micro_beta",
    )
    st.info(
        "PERMANOVA should use a restricted design such as community ~ treatment + donor. PERMDISP must be checked alongside it. UniFrac is disabled until a validated phylogenetic tree is supplied."
    )
elif analysis == "Composition":
    level = st.selectbox(
        "Taxonomic level", ["phylum", "class", "family", "genus", "species"]
    )
    top = st.slider("Top taxa", 5, 30, 20)
    fig = composition_plot(micro, meta, taxonomy, level, top)
    st.plotly_chart(fig, use_container_width=True)
    download_results(
        dataset_id=dataset_id,
        analysis="taxonomic_composition",
        selection=level,
        figure=fig,
        displayed=micro,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="taxonomic_composition",
            project=project_id,
            parameters={"taxonomic_level": level, "top_n": top},
        ),
        key="micro_composition",
    )
else:
    if dataset.get("is_temporary"):
        st.info(
            "Differential abundance is unavailable for temporary uploads in this prototype. It requires a validated compositional method and suitable treatment/control metadata."
        )
    else:
        st.warning(
            "Demo result only — not a compositional differential-abundance analysis. Integrate ANCOM-BC2 for real inference."
        )
        result = demo_taxonomic_results(taxonomy)
        fig = volcano(result, "Demo taxonomic differential abundance")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(result, use_container_width=True, hide_index=True)
        download_results(
            dataset_id=dataset_id,
            analysis="demo_differential_taxa",
            figure=fig,
            displayed=result,
            parameters=build_analysis_metadata(
                dataset_id=dataset_id,
                analysis="demo_differential_taxa",
                project=project_id,
                parameters={"fdr_method": "Benjamini-Hochberg", "demo_only": True},
            ),
            key="micro_diff",
        )
