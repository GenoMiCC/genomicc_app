# Metadata Overview Page Context

Status: Active page context

## Purpose

High-level overview of the active dataset's clinical cohort, sample metadata, longitudinal sample availability, and associated omics availability.

## Current Implementation

File: `pages/3_Overview.py`

- Navigation title is `Metadata Overview`.
- Uses `active_dataset_record()` and dataset manifest roles to load sample and clinical metadata for the active dataset.
- Falls back to P1 sample metadata through `load_table("samples")` only when no active sample metadata role is available.
- Shows metric cards for samples, entities, sample types, and available data types.
- Shows a dynamic Dataset availability table based on actual analysis-ready roles in the active dataset.
- Builds an enriched longitudinal sample table by joining patient-level clinical metadata onto sample metadata through a detected patient/entity key.
- Shows `Patient timeline` using `build_longitudinal_timeline()`.

## Data Sources

- Active dataset record from `src.data.dataset_availability.active_dataset_record`.
- `sample_metadata` role for biological sample rows.
- `clinical_metadata` role for richer patient-level variables when available.
- Analysis-ready omics roles for availability counts.

## Data Relationships

- Detects entity keys from aliases such as patient, participant, subject, person, individual, pat, or donor IDs.
- Detects sample IDs from sample/specimen/biospecimen aliases.
- Detects date columns from known collection/sampling names or parseable date columns.
- Preserves one row per biological sample when merging clinical metadata.
- Avoids duplicate `_x` / `_y` columns by protecting sample-level longitudinal fields and preferring clinical fields for patient-level variables.

## Controls

One row of four controls:

- Display: `Dots` or `Dots + line`.
- Arrange patients by: dynamically detected patient-level categorical metadata.
- Color by: dynamically detected categorical metadata, with clinical fields ranked first.
- Size by: dynamically detected numeric metadata, with clinical fields ranked first.

## Visualizations

- Patient timeline: Y-axis is patient/entity, X-axis is collection date.
- Arrangement groups are shown as compact bold labels above grouped patients, with vertical spacing between groups.
- Current plot helper still includes subtle horizontal separators between groups; latest accepted design says not to use horizontal separator lines.

## Downloads

No page-specific downloads.

## Session State

Reads:

- `selected_dataset_id`
- `active_temporary_dataset_id`
- `selected_project_id`
- `temporary_datasets`
- `selected_sample_ids`
- global filter state

Writes:

- `patient_overview_display`
- `patient_overview_arrange`
- `patient_overview_color`
- `patient_overview_size`
- `global_filters`

## Accepted Decisions

- This page is generic Metadata Overview, not P1-specific.
- Do not hard-code P1-only metadata fields or placeholder modalities.
- Clinical metadata is preferred for patient-level categories/numerics.
- Sample metadata is preferred for sample IDs, collection dates, sample type, sampling stage, and sample-level timing.
- Dataset availability should show only data types actually present and analysis-ready for the active dataset.
- Missing metadata should remain visible/handled as missing, not replaced with arbitrary values.

## Known Issues / Discrepancies

- `src.visualization.longitudinal_plots.build_longitudinal_timeline()` currently draws horizontal group separators, but the latest design note requests no horizontal separator lines.
- The y-axis title remains `Patient`, matching the prior explicit user correction, even though the implementation supports more generic entity IDs.
- The active clinical/sample merge is implemented in the page rather than a shared metadata module, so future pages may not automatically inherit it.

## Relevant Specs

- `docs/patient_overview_spec.md`
- `docs/SPEC_INDEX.md`
- `docs/CURRENT_APP_STATE.md`
