# Upload & Explore Page Context

Status: Active page context

## Purpose

Ingestion, validation, identifier mapping, preview, filtering, and temporary registration for user-provided processed datasets.

## Current Implementation

File: `pages/2_Upload_And_Explore.py`

- Offers a compact source mode: manual upload or prototype Job ID retrieval.
- Job ID retrieval is UI-only and disabled for real external storage.
- Manual upload accepts sample metadata, optional clinical metadata, microbiome, taxonomy, metabolomics, metabolite annotations, and selected additional processed roles.
- Detects sample/feature identifiers, lets users confirm sample-level mappings, validates tables, summarizes metadata, filters samples, and registers valid uploads as session-scoped temporary datasets.

## Data Sources

- Uploaded CSV, TSV, or Parquet files.
- Temporary persisted files created by `src.data.ingestion.persist_temporary_dataset`.

## Data Relationships

- Canonicalizes linked sample-level tables to `sample_id`.
- Supports feature-level IDs for annotation tables.
- Clinical metadata can be included but is not globally normalized as patient-level metadata in every downstream page.

## Controls

- Data source radio.
- Dataset information inputs.
- File upload slots by role.
- Optional extra role selector.
- Identifier mapping checkboxes/selectboxes.
- Dynamic metadata filter rows.
- Register dataset button.

## Visualizations / Tables

- File previews.
- Validation detail messages.
- Feature-level connection summary.
- Dataset structure and available analyses.
- Metadata summary and data-ready table.

## Downloads

No main result-download workflow; uploaded data is represented through previews and temporary dataset registration.

## Session State

Writes:

- `upload_workspace`
- `uploaded_files`
- `identifier_mapping`
- `selected_sample_ids`
- `active_sample_filters`
- `temporary_datasets`
- `active_temporary_dataset_id`
- `selected_project_id`
- `selected_dataset_id`
- `registered_temporary_datasets`
- `file_role_mapping`
- upload form/filter keys

## Accepted Decisions

- Upload page handles processed data only.
- Retrieval by Job ID remains a prototype placeholder.
- File previews should be compact and tabbed.
- Temporary datasets are browser-session scoped.

## Known Issues

- Retrieval is not connected to any backend.
- Upload and Data Explorer share concepts but still have duplicated helper logic.

## Relevant Specs

- `docs/UPLOAD_AND_EXPLORE_FINAL_SPEC.md`
- `docs/UPLOAD_AND_EXPLORE_LATEST_CHANGES_SPEC.md`
