"""Progressive drug → community → metabolite → species → gene → evidence workspace."""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from other_pages.drug_response.src.analysis.biotransformation import (
    candidate_correlations,
)
from other_pages.drug_response.src.analysis.differential import all_drug_differential
from other_pages.drug_response.src.analysis.donor_variability import donor_variability
from other_pages.drug_response.src.analysis.drug_clustering import (
    cluster_drugs,
    enrichment_profile,
)
from other_pages.drug_response.src.analysis.drug_microbiome import (
    continuous_association,
    drug_control_responses,
    matched_drug_pair_distances,
    structural_group_test,
    summarize_drug_pairs,
)
from other_pages.shared.src.analysis.drug_similarity import (
    synthetic_fingerprints,
    tanimoto_matrix,
)
from other_pages.drug_response.src.analysis.gene_prioritization import (
    candidate_gene_table,
)
from other_pages.drug_response.src.analysis.in_vivo import in_vivo_availability
from other_pages.drug_response.src.analysis.metabolite_enrichment import (
    directional_enrichment,
)
from other_pages.drug_response.src.analysis.species_metabolite import (
    species_metabolite_associations,
)
from other_pages.drug_response.src.analysis.validation import (
    time_course_summary,
    validate_evidence_status,
)
from src.components.filters import global_filters
from src.components.downloads import download_network, download_results
from src.components.dataset_selector import analysis_dataset_selector
from src.data.loaders import load_matrix, load_table
from other_pages.drug_response.src.visualization.drug_response_plots import (
    donor_variability_plot,
    pair_group_plot,
    question,
    ranked_associations,
)
from other_pages.drug_response.src.visualization.mechanism_plots import (
    candidate_flow,
)
from other_pages.drug_response.src.visualization.validation_plots import (
    evidence_matrix,
    time_course,
)
from src.services.exports import build_analysis_metadata

st.title("Drug Response Integration")
dataset = analysis_dataset_selector(
    {"microbiome", "metabolomics", "drug_response"}, "drug_response_dataset"
)
if dataset.get("is_temporary"):
    st.info(
        "Drug Response Integration is unavailable for this temporary dataset. It requires matched treatment/control metadata, drug metadata, and candidate-role annotations. Use Microbiome, Metabolomics, or Multi-Omics Integration for the currently available capabilities."
    )
    st.stop()
global_filters()
meta = load_table("samples")
drugs = load_table("treatments")
ann = load_table("metabolites")
taxonomy = load_table("taxonomy")
micro = load_matrix("microbiome")
met = load_matrix("metabolomics")
drug = st.selectbox(
    "Investigate drug",
    sorted(drugs.treatment_id.unique()),
    format_func=lambda x: f"{x} — {drugs.set_index('treatment_id').loc[x,'name']}",
)

groups = {
    "Community response": ["Structure & community", "Donor variability"],
    "Metabolic response": [
        "Differential metabolites & HMDB enrichment",
        "Drug clustering",
        "Mode-of-action patterns",
    ],
    "Candidate mechanisms": [
        "Candidate biotransformation",
        "Candidate microbes",
        "Candidate genes",
    ],
    "Validation evidence": [
        "Evidence ladder",
        "Single-species assay",
        "Single-enzyme assay",
        "In vivo validation",
    ],
}
group = st.segmented_control(
    "Analysis group", list(groups), default="Community response"
)
analysis = st.selectbox("Analysis", groups[group])


@st.cache_data(show_spinner=False)
def differential_all(met, meta):
    return all_drug_differential(met, meta)


@st.cache_data(show_spinner=False)
def enrich_all(results, ann):
    return directional_enrichment(results, ann, "hmdb_subclass", 0.1)


@st.cache_data(show_spinner=False)
def response_all(micro, meta):
    return drug_control_responses(micro, meta)


if analysis == "Structure & community":
    question(
        "Do structurally similar drugs produce more similar microbial-community profiles within the same donor?"
    )
    threshold = st.slider("Structural similarity threshold", 0.5, 0.95, 0.75, 0.05)
    ids = sorted(drugs.treatment_id)
    chem = tanimoto_matrix(synthetic_fingerprints(ids))
    rows = matched_drug_pair_distances(micro, meta, chem, threshold)
    summary = summarize_drug_pairs(rows)
    test = structural_group_test(summary)
    assoc = continuous_association(summary)
    view = st.segmented_control(
        "View",
        ["Grouped comparison", "Continuous relationship"],
        default="Grouped comparison",
    )
    if view == "Grouped comparison":
        fig = pair_group_plot(summary)
    else:
        fig = px.scatter(
            summary,
            x="tanimoto_similarity",
            y="mean_bray_curtis",
            hover_data=["drug_1", "drug_2", "n_donors"],
            trendline="ols",
        )
    st.plotly_chart(fig, use_container_width=True)
    with st.expander("How to read this plot"):
        st.write(
            "Tanimoto values nearer 1 indicate more similar synthetic fingerprints. Bray–Curtis is 0 for identical communities and approaches 1 as they differ. Drug pairs reuse drugs and are not independent."
        )
    with st.expander("Show statistical details"):
        st.json(
            {
                "exploratory_mann_whitney": test,
                "exploratory_spearman": assoc,
                "matching": ["donor", "experiment", "time point", "concentration"],
                "fingerprints": "deterministic synthetic demo",
            }
        )
        st.dataframe(summary, use_container_width=True, hide_index=True)
    download_results(
        dataset_id="example_P1_001",
        analysis="structure_community",
        selection=view,
        figure=fig,
        displayed=summary,
        full=rows,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="structure_community",
            project="P1",
            parameters={
                "tanimoto_threshold": threshold,
                "view": view,
                "matching": ["donor", "experiment", "time_point", "concentration"],
            },
        ),
        key="dri_structure",
    )
elif analysis == "Donor variability":
    question(
        "Which drugs produce the most variable microbiome responses between donors?"
    )
    responses = response_all(micro, meta)
    variability = donor_variability(responses)
    metric = st.segmented_control(
        "Response concept", ["Bray-Curtis", "Shannon"], default="Bray-Curtis"
    )
    top = st.slider("Top drugs by variability", 5, 29, 10)
    sort = "sd_bray_curtis" if metric == "Bray-Curtis" else "sd_delta_shannon"
    shown = variability.nlargest(top, sort)
    fig = donor_variability_plot(shown, metric)
    st.plotly_chart(fig, use_container_width=True)
    st.info(
        "Shannon variability describes alpha-diversity response. Bray–Curtis variability describes community-composition response; these are distinct concepts."
    )
    with st.expander("Show statistical details"):
        st.dataframe(
            responses[responses.drug.isin(shown.drug)], use_container_width=True, hide_index=True
        )
        st.dataframe(shown, use_container_width=True, hide_index=True)
    download_results(
        dataset_id="example_P1_001",
        analysis="donor_variability",
        selection=metric,
        figure=fig,
        displayed=shown,
        full=variability,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="donor_variability",
            project="P1",
            parameters={"response_metric": metric, "top_n": top},
        ),
        key="dri_donor",
    )
elif analysis in {
    "Differential metabolites & HMDB enrichment",
    "Drug clustering",
    "Mode-of-action patterns",
}:
    results = differential_all(met, meta)
    enrichment = enrich_all(results, ann)
    if analysis == "Differential metabolites & HMDB enrichment":
        question(
            "Which synthetic HMDB-like metabolite subclasses are over-represented among metabolites changed by this drug?"
        )
        d = enrichment[enrichment.drug == drug]
        value = st.selectbox(
            "Heatmap value", ["enrichment_score", "n_significant", "fdr"]
        )
        shown = d.nsmallest(15, "fdr").sort_values(value)
        fig = px.bar(
            shown,
            x=value,
            y="category",
            color="direction",
            orientation="h",
            hover_data=["fdr", "n_significant", "n_background"],
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            "Increased and decreased metabolites are enriched separately. Demo annotations are synthetic and are not actual HMDB records."
        )
        with st.expander("Show statistical details"):
            st.dataframe(d, use_container_width=True, hide_index=True)
        enrichment_matrix = enrichment.pivot_table(
            index=["category", "direction"], columns="drug", values=value, fill_value=0
        )
        download_results(
            dataset_id="example_P1_001",
            analysis="HMDB_enrichment",
            selection=drug,
            figure=fig,
            displayed=shown,
            full=d,
            matrix=enrichment_matrix,
            parameters=build_analysis_metadata(
                dataset_id="example_P1_001",
                analysis="HMDB_enrichment",
                project="P1",
                selection=drug,
                parameters={
                    "value": value,
                    "category_level": "HMDB_subclass",
                    "fdr_method": "Benjamini-Hochberg",
                },
            ),
            key="dri_enrich",
        )
    elif analysis == "Drug clustering":
        question("Which drugs have related metabolite-subclass enrichment profiles?")
        metric = st.selectbox("Distance", ["correlation", "cosine", "euclidean"])
        methods = ["average", "complete", "single"] + (
            ["ward"] if metric == "euclidean" else []
        )
        method = st.selectbox("Linkage", methods)
        profile = enrichment_profile(enrichment)
        assignments, _ = cluster_drugs(profile, metric, method)
        ordered = assignments.sort_values("cluster").drug
        fig = px.imshow(
            profile.loc[ordered],
            aspect="auto",
            color_continuous_scale="Viridis",
            title="Clustered enrichment profile",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(assignments, use_container_width=True, hide_index=True)
        download_results(
            dataset_id="example_P1_001",
            analysis="drug_clustering",
            selection=f"{metric}_{method}",
            figure=fig,
            displayed=assignments,
            matrix=profile,
            parameters=build_analysis_metadata(
                dataset_id="example_P1_001",
                analysis="drug_clustering",
                project="P1",
                parameters={"distance_metric": metric, "linkage": method},
            ),
            key="dri_cluster",
        )
    else:
        question(
            "Do drugs sharing a broad demo mode of action repeatedly affect similar metabolite subclasses?"
        )
        x = enrichment.merge(
            drugs[["treatment_id", "mode_of_action"]],
            left_on="drug",
            right_on="treatment_id",
        )
        x = (
            x[x.fdr < 0.1]
            .groupby(["mode_of_action", "category"], as_index=False)
            .agg(
                n_drugs=("drug", "nunique"),
                median_enrichment=("enrichment_score", "median"),
            )
        )
        fig = px.scatter(
            x,
            x="mode_of_action",
            y="category",
            size="n_drugs",
            color="median_enrichment",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Exploratory summary using synthetic broad mechanism metadata.")
        download_results(
            dataset_id="example_P1_001",
            analysis="mode_of_action_patterns",
            figure=fig,
            displayed=x,
            parameters=build_analysis_metadata(
                dataset_id="example_P1_001",
                analysis="mode_of_action_patterns",
                project="P1",
                parameters={"fdr_threshold": 0.1},
            ),
            key="dri_moa",
        )
elif analysis == "Candidate biotransformation":
    question(
        "Which candidate drug-associated metabolites track the selected parent-drug feature?"
    )
    method = st.segmented_control(
        "Association method", ["Spearman", "Pearson"], default="Spearman"
    )
    candidates = candidate_correlations(met, meta, ann, drug, method)
    fig = ranked_associations(candidates)
    st.plotly_chart(fig, use_container_width=True)
    st.warning(
        "Correlation alone does not demonstrate biotransformation. Candidate annotations do not prove product identity."
    )
    with st.expander("Show statistical details"):
        st.dataframe(candidates, use_container_width=True, hide_index=True)
    download_results(
        dataset_id="example_P1_001",
        analysis="candidate_metabolites",
        selection=drug,
        figure=fig,
        displayed=candidates,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="candidate_metabolites",
            project="P1",
            selection=drug,
            parameters={
                "correlation_method": method,
                "fdr_method": "Benjamini-Hochberg",
            },
        ),
        key="dri_candidates",
    )
elif analysis in {"Candidate microbes", "Candidate genes"}:
    candidates = ann[
        (ann.parent_drug_id == drug) & (ann.feature_role == "candidate_drug_metabolite")
    ]
    if candidates.empty:
        st.info("No candidate drug-associated metabolites are available for this drug.")
        st.stop()
    metabolite = st.selectbox(
        "Candidate metabolite",
        candidates.feature_id,
        format_func=lambda x: ann.set_index("feature_id").loc[x, "metabolite_name"],
    )
    associations = species_metabolite_associations(
        micro, met, meta, taxonomy, drug, metabolite
    )
    if analysis == "Candidate microbes":
        question(
            "Which bacterial species are associated with the abundance of this candidate drug-associated metabolite?"
        )
        top = pd.concat(
            [associations.nlargest(8, "rho"), associations.nsmallest(8, "rho")]
        )
        fig = ranked_associations(top, "species")
        flow_selected = associations[associations.rho.abs() > 0.3]
        flow = candidate_flow(drug, metabolite, flow_selected)
        st.plotly_chart(fig, use_container_width=True)
        st.plotly_chart(flow, use_container_width=True)
        st.warning(
            "Species–metabolite correlation does not establish that a species produces the metabolite."
        )
        with st.expander("Show statistical details"):
            st.dataframe(associations, use_container_width=True, hide_index=True)
        nodes = pd.DataFrame(
            [
                {"node_id": drug, "node_type": "drug"},
                {"node_id": metabolite, "node_type": "metabolite"},
                *[
                    {"node_id": r.species_id, "node_type": "species"}
                    for r in flow_selected.itertuples()
                ],
            ]
        ).drop_duplicates()
        edges = pd.DataFrame(
            [
                {"source": drug, "target": metabolite, "weight": 1.0},
                *[
                    {"source": metabolite, "target": r.species_id, "weight": abs(r.rho)}
                    for r in flow_selected.itertuples()
                ],
            ]
        )
        params = build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="species_metabolite",
            project="P1",
            selection=drug,
            parameters={
                "metabolite": metabolite,
                "correlation_method": "Spearman",
                "absolute_rho_threshold": 0.3,
            },
        )
        download_results(
            dataset_id="example_P1_001",
            analysis="species_metabolite_correlations",
            selection=drug,
            figure=fig,
            displayed=top,
            full=associations,
            parameters=params,
            key="dri_species",
        )
        download_network(
            dataset_id="example_P1_001",
            analysis="candidate_association_network",
            selection=drug,
            figure=flow,
            nodes=nodes,
            edges=edges,
            parameters=params,
            key="dri_flow",
        )
    else:
        question("Do associated species contain precomputed candidate enzyme homologs?")
        genes = load_table("candidate_genes")
        ranked = candidate_gene_table(genes, associations)
        st.dataframe(ranked, use_container_width=True, hide_index=True)
        st.warning(
            "Sequence homology supports prioritization but does not establish enzyme activity."
        )
        download_results(
            dataset_id="example_P1_001",
            analysis="candidate_gene_ranking",
            selection=drug,
            displayed=ranked,
            parameters=build_analysis_metadata(
                dataset_id="example_P1_001",
                analysis="candidate_gene_ranking",
                project="P1",
                selection=drug,
                parameters={
                    "metabolite": metabolite,
                    "inputs": [
                        "species association",
                        "sequence identity",
                        "query coverage",
                        "functional annotation",
                    ],
                },
            ),
            key="dri_genes",
        )
elif analysis == "Evidence ladder":
    question(
        "How far has each candidate relationship progressed from association to experimental validation?"
    )
    evidence = load_table("evidence")
    validate_evidence_status(evidence)
    e = evidence[evidence.drug_id == drug]
    fig = evidence_matrix(e)
    st.plotly_chart(fig, use_container_width=True)
    download_results(
        dataset_id="example_P1_001",
        analysis="candidate_evidence",
        selection=drug,
        figure=fig,
        displayed=e,
        parameters=build_analysis_metadata(
            dataset_id="example_P1_001",
            analysis="candidate_evidence",
            project="P1",
            selection=drug,
        ),
        key="dri_evidence",
    )
elif analysis == "Single-species assay":
    question(
        "Does the available single-species experiment show parent-drug depletion, candidate-metabolite formation, or growth change over time?"
    )
    assays = load_table("species_assays")
    assays = assays[assays.drug_id == drug]
    if assays.empty:
        st.info(
            "Single-species analysis unavailable. This requires time-resolved bacterial assay measurements and available control metadata."
        )
    else:
        value = st.selectbox(
            "Measurement",
            ["parent_drug_abundance", "candidate_metabolite_abundance", "growth"],
        )
        fig = time_course(assays, value)
        summary = time_course_summary(assays, [value])
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("Show summaries"):
            st.dataframe(summary, use_container_width=True, hide_index=True)
        download_results(
            dataset_id="example_P1_001",
            analysis="single_species_time_course",
            selection=f"{drug}_{value}",
            figure=fig,
            displayed=summary,
            full=assays,
            parameters=build_analysis_metadata(
                dataset_id="example_P1_001",
                analysis="single_species_time_course",
                project="P1",
                selection=drug,
                parameters={"measurement": value},
            ),
            key="dri_assay",
        )
elif analysis == "Single-enzyme assay":
    assays = load_table("enzyme_assays")
    st.info(
        "Single-enzyme analysis unavailable. This requires enzyme/gene identifiers, substrate and product measurements, times, replicates, and available controls."
        if assays.empty
        else "Enzyme assay data available."
    )
else:
    animals = load_table("animals")
    measurements = load_table("animal_measurements")
    available, message = in_vivo_availability(animals, measurements)
    st.info(message)
    st.caption(
        "The schema supports linked animals, configurable groups, time points, tissues, tumor measurements, and parent-drug/candidate-metabolite concentrations. Survival analysis remains unavailable until real survival data exist."
    )
