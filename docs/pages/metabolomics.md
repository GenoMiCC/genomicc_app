# Metabolomics Page Context

Status: Active page context

## Purpose

Prototype metabolomics analysis workflow for processed quantitative feature matrices connected to sample metadata.

## Current Implementation

File: `pages/5_Metabolomics.py`

- Uses `analysis_dataset_selector({"metabolomics"}, "met_dataset")`.
- Loads sample metadata, optional clinical metadata, metabolomics abundance data, and optional metabolite annotations.
- Applies selected sample IDs when the selected dataset matches active Data Explorer or Upload & Explore context.
- Provides sections: Overview, Preprocessing, Ordination, Differential analysis, Heatmap, Feature explorer.
- Stores preprocessing stages and selected results in session state for downstream sections.
- Ordination keeps the full score cohort visible when changing metadata color annotations.

## Data Sources

- `sample_metadata`
- optional `clinical_metadata`
- `metabolomics`
- optional `metabolite_annotations`

## Data Relationships

- Requires `sample_id` to connect metabolomics rows to metadata.
- Converts long sample-feature-value data to wide matrices for analysis.
- Annotation joins use `feature_id`.

## Controls

- Dataset selector.
- Section segmented control.
- Metadata filters.
- Preprocessing settings for blank filtering, prevalence/variance filtering, missing value handling, normalization, and transformation.
- Ordination controls for PCA/PCoA, distance, scaling, color, axes, and stage selection.
- Differential controls for grouping, pairing, tests, FDR, fold-change threshold, and feature labeling.
- Heatmap and feature explorer controls.

## Visualizations / Analyses

- Cohort overview metrics.
- Preprocessing stage summary.
- PCA and PCoA ordinations.
- Ordination metadata coloring is visual-only: missing annotation values do not remove score points.
- Ordination captions report the ordination cohort separately from metadata availability.
- Categorical ordination colors use a high-contrast qualitative palette with missing metadata shown in neutral gray.
- Continuous ordination colors use Viridis for valid values and a separate neutral-gray trace for missing values. Continuous plots use the metadata label only as the colorbar title; gray missing points are explained with a caption.
- PERMANOVA remains metadata-dependent and uses only samples with valid categorical grouping metadata.
- Differential feature statistics and feature-level box/violin plots.
- Heatmap of selected/top/significant features.
- Single feature explorer.

## Downloads

Uses `download_results()` and direct download buttons for stage matrices, settings, scores, loadings, differential results, posthoc results, heatmaps, and feature data.

## Session State

Important keys include:

- `met_section`
- `met_overview_*`
- `met_preprocessing_stages`
- `met_available_preprocessing_stages`
- `met_preprocessing_settings`
- `met_pca_result`
- `met_pcoa_result`
- `met_differential_result`
- `met_selected_feature`

## Accepted Decisions

- The page should be platform-agnostic across targeted, semi-targeted, and untargeted metabolomics.
- Optional annotations enrich display but should not be mandatory.
- Keep current Streamlit compatibility: `use_container_width=True`.
- Global dataframe formatting should show very small/long-decimal values in scientific notation for display.
- Metadata annotation completeness must not be treated as an implicit ordination filter.

## Known Issues

- The prototype is broad and still contains some long lines/layout sections that would benefit from cleanup.
- Clinical/sample metadata merge semantics are not fully shared with Metadata Overview.
- Full spec coverage is partial.

## Relevant Specs

- `docs/GenoMiCC_Metabolomics_Prototype_Spec.md`
