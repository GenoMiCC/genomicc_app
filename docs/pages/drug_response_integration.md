# Drug Response Integration Page Context

Status: Active page context

## Purpose

Mechanistic drug-response integration page for P1-style workflows connecting microbiome, metabolomics, candidate mechanisms, assays, and validation evidence.

## Current Implementation

File: `pages/7_Drug_Response_Integration.py`

- Uses P1-style example data through backward-compatible loaders.
- Requires drug metadata and related response/evidence tables.
- Organizes many analyses under grouped selectors, including structure/similarity, donor variability, taxa/metabolite associations, clustering, mechanism hypotheses, candidate genes, validation evidence, and assay/in-vivo templates.

## Data Sources

- Sample metadata
- Drug metadata
- Metabolite annotations
- Taxonomy
- Microbiome and metabolomics matrices
- Candidate genes
- Validation evidence
- Species/enzyme assays
- Animal metadata and measurements

## Data Relationships

- Uses `sample_id`, `treatment_id`/`drug_id`, `donor_id`, `feature_id`, taxon IDs, metabolite IDs, and candidate gene links.
- Many calculations assume P1-like schema and role availability.

## Controls

- Drug selector.
- Analysis group and analysis selectors.
- Threshold, metric, donor, enrichment, clustering, mechanism, candidate, species, enzyme, and evidence controls depending on selected analysis.

## Visualizations / Analyses

- Drug similarity and networks.
- Donor variability.
- Species-metabolite associations.
- Clustering and mechanism plots.
- Candidate gene and validation evidence tables.
- Species/enzyme assay plots.
- In-vivo template views.

## Downloads

Uses `download_results()` and `download_network()` across analyses.

## Session State

Uses keys prefixed with `dri_` for selected analysis settings and downloads.

## Accepted Decisions

- This remains a specialized integration page rather than the generic Metadata Overview.
- Detailed omics/drug analyses belong here and in omics pages, not on Metadata Overview.

## Known Issues

- Strongly P1-schema dependent.
- Several workflows are exploratory templates rather than validated production analyses.

## Relevant Specs

- `docs/GENOMICC_APP_REDESIGN_SPEC.md`
- `docs/Genomicc_group_info.md`
