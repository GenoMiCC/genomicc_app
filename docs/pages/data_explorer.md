# Data Explorer Page Context

Status: Active page context

## Purpose

Catalogue-driven browser for example and registered datasets. This is the main source of active dataset, active project, selected samples, and data-readiness context for downstream pages.

## Current Implementation

File: `pages/1_Data_Explorer.py`

- Discovers example datasets with `discover_datasets()`.
- Lets the user select project and dataset.
- Shows dataset metrics, description, generated example questions, structure, available analyses, file previews, common identifiers, metadata summary, sample filters, and data-ready rows.
- Reads registered files using local role mappings from dataset YAML manifests.
- Merges safely linkable clinical metadata into sample-level metadata for summaries/filtering where appropriate.

## Data Sources

- Dataset catalogue from `file_storage/*/*/example_dataset_metadata.yaml`.
- Any file roles listed in the selected dataset manifest.
- Sample metadata is required for sample filtering.
- Clinical metadata may enrich metadata summaries when linkable.

## Data Relationships

- `dataset_id` and `project_id` identify selected dataset context.
- `sample_id` is required for the selected sample cohort.
- Clinical metadata can be linked into analysis metadata when identifiers permit safe matching.

## Controls

- Project selectbox.
- Dataset selectbox.
- Dynamic metadata filter rows using selectbox plus slider or multiselect.
- Reset filters button.

## Visualizations / Tables

- Dataset structure diagram via `src.components.dataset_structure`.
- Available analyses via `src.components.analysis_tree`.
- File previews and metadata summary tables.
- Data ready for analysis table via `src.components.data_ready`.

## Downloads

- Each preview tab can download the full selected table as CSV.

## Session State

Writes:

- `selected_project_id`
- `selected_dataset_id`
- `selected_sample_ids`
- `active_sample_filters`
- `analysis_filter_rows`
- `analysis_filter_column_*`
- `analysis_filter_value_*`

## Accepted Decisions

- Data Explorer should be the source of truth for active dataset/cohort propagation.
- Data-readiness rows should dynamically reflect actual table roles and selected-sample overlap.
- Keep `use_container_width=True`.

## Known Issues

- It currently filters examples only when `is_example` exists, so non-example persisted uploads mainly enter through session state rather than long-term catalogue storage.
- Some helper logic is duplicated with Upload & Explore.

## Relevant Specs

- `docs/DATA_EXPLORER_DATA_READY_ANALYSIS_SPEC.md`
- `docs/UPLOAD_AND_EXPLORE_FINAL_SPEC.md`
- `docs/UPLOAD_AND_EXPLORE_LATEST_CHANGES_SPEC.md`
