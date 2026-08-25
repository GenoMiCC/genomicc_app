# Multi-Omics Integration Page Context

Status: Active page context

## Purpose

Explore microbiome-metabolomics associations for datasets containing both processed sequencing and metabolomics matrices.

## Current Implementation

File: `pages/8_Multi_Omics_Integration.py`

- Uses `analysis_dataset_selector({"microbiome", "metabolomics"}, "multi_dataset")`.
- Supports temporary datasets by selecting the available sequencing role and loading uploaded sample metadata, sequencing, and metabolomics roles.
- For non-temporary datasets, uses P1-compatible loaders and a treatment/donor subset workflow.
- Computes feature associations and displays heatmap, strongest associations table, and optional network.

## Data Sources

- Sample metadata
- Microbiome/amplicon/WGS-like matrix
- Metabolomics matrix

## Data Relationships

- Uses `sample_id` to intersect selected metadata, microbiome, and metabolomics.
- Non-temporary path assumes `treatment_id` and `donor_id` fields.

## Controls

- Dataset selector.
- Sequencing role selector for temporary datasets.
- Treatment and donor selectors for non-temporary datasets.
- Correlation and FDR thresholds.

## Visualizations / Analyses

- Spearman microbiome-metabolite association heatmap.
- Strongest positive/negative associations table.
- Thresholded association network when associations pass filters.

## Downloads

Uses `download_results()` and `download_network()`.

## Session State

Reads temporary dataset state through the dataset selector. Uses download keys `multi_assoc` and `multi_network`.

## Accepted Decisions

- Multi-omics association analysis remains separate from Metadata Overview.

## Known Issues

- Non-temporary path remains P1-oriented through treatment and donor assumptions.
- Current method note says Pearson, distance correlation, SparCC, and joint-RPCA are future interfaces; only Spearman is calculated.

## Relevant Specs

- `docs/GENOMICC_APP_REDESIGN_SPEC.md`
