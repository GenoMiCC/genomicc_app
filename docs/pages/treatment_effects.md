# Treatment Effects Page Context

Status: Active page context

## Purpose

Exploratory treatment-effect workspace focused on microbiome community response and drug similarity.

## Current Implementation

File: `pages/6_Treatment_Effects.py`

- Requires a dataset supporting both microbiome and drug-response style data.
- Stops for temporary datasets because the current workflow expects compatible treatment/control metadata plus single-strain response data.
- Uses backward-compatible P1 loaders for sample metadata, microbiome, metabolomics, strain sensitivity, and treatments.
- Provides Community prediction and Drug similarity analysis groups.

## Data Sources

- P1 sample metadata via `load_table("samples")`
- Microbiome matrix via `load_matrix("microbiome")`
- Metabolomics matrix via `load_matrix("metabolomics")`
- Single-strain sensitivity via `load_strain_sensitivity()`
- Treatment metadata via `load_table("treatments")`

## Data Relationships

- Uses `sample_id`, `treatment_id`, `taxon_id`, and `drug_id`.
- Current download metadata hard-codes `example_P1_001` and `P1`.

## Controls

- Dataset selector.
- Global filters.
- Analysis group segmented control.
- Analysis selector.
- Drug, correlation method, thresholds, response layer, and similarity metric controls depending on analysis.

## Visualizations / Analyses

- Strain vs community correlation.
- Prediction agreement table.
- Chemical similarity heatmap/network.
- Biological response similarity heatmap/network.
- Chemical-vs-biological similarity scatter with permutation test caption.

## Downloads

Uses `download_results()` and `download_network()`.

## Session State

Reads global filter keys and dataset selector state. Writes analysis/download keys such as `strain_drug` and `treat_*`.

## Accepted Decisions

- This page remains P1-style until generalized drug-response datasets are fully standardized.

## Known Issues

- The page is not fully generic despite using `analysis_dataset_selector`.
- It hard-codes P1 dataset/project identifiers in export metadata.
- Temporary datasets are explicitly unsupported.

## Relevant Specs

- `docs/GENOMICC_APP_REDESIGN_SPEC.md`
- `docs/Genomicc_group_info.md`
