# Microbiome Page Context

Status: Active page context

## Purpose

Compact microbiome analysis workspace for compatible datasets with processed sequencing abundance data.

## Current Implementation

File: `pages/4_Microbiome.py`

- Uses `analysis_dataset_selector({"microbiome"}, "micro_dataset")` to select an example or temporary dataset with microbiome, amplicon, or WGS-like sequencing data.
- Supports sequencing role selection when multiple processed sequencing tables are available.
- Loads sample metadata, optional clinical metadata, sequencing matrix, and taxonomy.
- Applies active selected sample IDs when the selected dataset matches Data Explorer or Upload & Explore.
- Provides top-level tabs in this order: Overview, Preprocessing, Alpha diversity, Beta diversity, Taxonomic composition.
- Overview summarizes active microbiome dataset context. Preprocessing is currently a placeholder.
- Beta diversity/ordination keeps the ordination score cohort intact when changing metadata color annotations.

## Data Sources

- `sample_metadata`
- optional `clinical_metadata`
- `microbiome`, `amplicon`, or `wgs`
- optional `taxonomy`

## Data Relationships

- Requires `sample_id` in metadata and matrix for cohort matching.
- Merges clinical metadata by `sample_id` when clinical rows are sample-linked.
- Does not yet use the Metadata Overview patient-level clinical merge semantics.

## Controls

- Dataset selector.
- Sequencing table selector when needed.
- Top-level analysis tabs.
- Analysis-specific selectors for metrics, grouping/coloring, taxonomic level, distance/method, axes, top features, and plot style.

## Visualizations / Analyses

- Alpha diversity: Shannon, Simpson, observed taxa with points, box+points, or violin+points and optional nonparametric group test.
- Beta diversity / ordination: PCoA for ecological distances and PCA for transformed abundance tables.
- Ordination metadata coloring is visual-only: missing annotation values do not remove ordination score points.
- Ordination captions report the ordination cohort separately from metadata availability.
- Categorical ordination colors use a high-contrast qualitative palette with missing metadata shown in neutral gray.
- Continuous ordination colors use Viridis for valid values and a separate neutral-gray trace for missing values. Continuous plots use the metadata label only as the colorbar title; gray missing points are explained with a caption.
- Taxonomic composition: top taxa relative abundance stacked bars.

## Downloads

Uses `download_results()` for figures, displayed tables, matrices, and YAML metadata where relevant.

## Session State

Reads:

- `selected_dataset_id`
- `selected_sample_ids`
- temporary dataset state through dataset selector

Writes:

- `micro_alpha_*`
- `micro_beta_*`
- `micro_pca_*`
- `micro_pcoa_*`
- `micro_composition_*`

## Accepted Decisions

- Keep a compact tabbed workflow instead of stacking all analyses.
- Respect selected sample cohorts from Data Explorer or Upload & Explore when dataset IDs match.
- Keep result figures and data in tabs.
- Metadata annotation completeness must not be treated as an implicit ordination filter.

## Known Issues

- Some defaults still prefer familiar metadata names such as treatment or sampling-stage fields.
- Clinical metadata is merged only when sample-linked by `sample_id`; richer patient-level clinical linking is not centralized.

## Relevant Specs

- `docs/MICROBIOME_PAGE_FINAL_REDESIGN_SPEC.md`
