# Current App State

Status: Active handoff document

## Purpose

GenoMiCC is a Streamlit portal for exploring processed consortium datasets. It focuses on dataset discovery, processed table upload/validation, cohort filtering, and downstream microbiome, metabolomics, treatment-effect, drug-response, and multi-omics analyses. It is not a raw FASTQ, instrument-file, or image-processing pipeline.

## Architecture

- Entry point: `app.py`
- Pages live in `pages/` and are registered with `st.navigation`.
- Shared UI components live in `src/components/`.
- Dataset discovery/loading lives in `src/data/`.
- Scientific calculations live in `src/analysis/`.
- Plot builders live in `src/visualization/`.
- Export helpers live in `src/services/`.
- Example datasets live under `file_storage/P1` through `file_storage/P8`.

`app.py` is the only current top-level `st.set_page_config()` caller and applies global dataframe formatting. Keep page files free of `st.set_page_config()`.

## Current Pages

- Home: landing/overview page with project scope and upstream-processing warning.
- Data Explorer: catalogue-driven dataset browser, file previewer, metadata summarizer, cohort filter, and data-readiness source of truth.
- Upload & Explore: processed-file ingestion, identifier mapping, validation, temporary dataset registration, and uploaded-cohort filtering.
- Metadata Overview: high-level clinical/sample metadata overview, dynamic omics availability table, and longitudinal patient/entity timeline.
- Microbiome: compact microbiome analysis workspace for alpha diversity, ordination, and taxonomic composition.
- Metabolomics: prototype metabolomics workflow with overview, preprocessing, ordination, differential analysis, heatmap, and feature explorer.
- Treatment Effects: P1-style microbiome/drug-response analyses requiring compatible drug-response data.
- Drug Response Integration: P1-style mechanistic and drug-response integration analyses.
- Multi-Omics Integration: microbiome-metabolomics correlation and network exploration.

Page-specific context files are in `docs/pages/`.

## Dataset Discovery And Loading

`src/data/discovery.py` scans `file_storage/` for `dataset_metadata.yaml` or `example_dataset_metadata.yaml`, returning records with `dataset_id`, `dataset_name`, `project_id`, `omics`, `sample_type`, `dataset_path`, and `files`.

`dataset_file(record, role)` resolves semantic file roles to local paths. Examples include `sample_metadata`, `clinical_metadata`, `microbiome`, `taxonomy`, `metabolomics`, `metabolite_annotations`, `rnaseq`, `riboseq`, `proteomics`, `imaging`, and `drug_response`.

`src/data/loaders.py` still provides backward-compatible P1-oriented loaders such as `load_table()` and `load_matrix()`. Newer catalogue-aware pages prefer `load_dataset_role()` / `load_dataset_matrix()` with selected dataset records.

## Active Dataset And Session State

Data Explorer and Upload & Explore publish the active analysis context through Streamlit session state:

- `selected_project_id`
- `selected_dataset_id`
- `selected_sample_ids`
- `active_sample_filters`
- `temporary_datasets`
- `active_temporary_dataset_id`
- `registered_temporary_datasets`
- `upload_workspace`
- `uploaded_files`
- `identifier_mapping`
- `file_role_mapping`

Analysis pages should respect the active dataset/cohort when compatible. `src/components/dataset_selector.py` combines discovered example datasets with `temporary_datasets` and filters candidates by required omics roles.

## Metadata And Omics Relationships

- `sample_id` is the primary biological sample identifier for sample-level omics matrices.
- Patient/entity IDs may appear as `patient_id`, `pat_id`, `donor_id`, `participant_id`, or similar aliases.
- Clinical metadata is patient/cohort-oriented and may contain richer categorical/numeric fields.
- Sample metadata is sample-oriented and should preserve one row per biological specimen.
- When clinical and sample metadata are linked, use an appropriate patient/entity key and avoid multiplying sample rows or creating `_x` / `_y` duplicates.

## Example Datasets

- P1 `example_P1_001`: longitudinal drug-microbiome dataset with sample metadata, clinical metadata, microbiome, taxonomy, metabolomics, and metabolite annotations. Current accepted design excludes placeholder WGS/transcriptomics/proteomics rows from this example.
- P2 `example_P2_001`: spatial CRC dataset with sample metadata, spatial features, and transcriptomics.
- P3 `example_P3_001`: bacteria-organoid dataset with microbiome/bacterial abundance, drug screen, and metabolic assay.
- P4 `example_P4_001`: metabolite-immune dataset with sample metadata, clinical metadata, metabolomics, annotations, and immune phenotype.
- P5 `example_P5_001`: PDO signalling dataset with transcriptomics, phenotype, and treatment response.
- P6 `example_P6_001`: cell-plasticity dataset with single-cell transcriptomics, epigenomics, and microbiome.
- P7 `example_P7_001`: translation dataset with clinical metadata, RNA-seq, Ribo-seq, and proteomics.
- P8 `example_P8_001`: organ-chip dataset with imaging, microbiome/bacterial abundance, and drug response.

## Implementation Conventions

- Prefer `use_container_width=True` for Streamlit components that should fill available width.
- Do not replace compatible calls with `width="stretch"`.
- Keep the app generic across projects; do not make new pages or helpers P1-specific unless the page is explicitly P1-style.
- Use catalogue/discovery helpers instead of duplicating file-role detection.
- Preserve realistic `NA` / `NaN` metadata values.
- Global dataframe formatting displays numbers with more than four decimal places in scientific notation while preserving underlying values.

## Current Status

Implemented:
- Multipage navigation, catalogue discovery, Data Explorer, upload validation/temporary registration, global dataframe formatting, dynamic dataset availability, Metadata Overview timeline, Microbiome analysis, and substantial Metabolomics prototype workflow.

Latest implementation checkpoint:

- `67085a9 feat: standardize ordination metadata coloring`

Recent related commits:

- `8d6d38e feat: add metadata overview and patient timelines`
- `180136b chore: centralize Streamlit app setup`

Local branch checkpoint:

- Branch: `redesign`
- Current HEAD: `b284c49 chore: remove generated developer overview docx`
- Upstream: none configured

Partially implemented:
- Generic temporary dataset propagation across all downstream pages.
- Full metabolomics specification.
- Upload retrieval by Job ID, currently prototype UI only.
- Dynamic clinical/sample metadata semantics beyond the Metadata Overview and Data Explorer.

Planned / spec only:
- Full external dataset retrieval.
- Production-grade multi-omics methods beyond current prototype calculations.
- Several redesign-spec items around global navigation and overlap reduction remain unresolved or superseded.

## Known Current-Code vs Intended-Behavior Discrepancies

- `docs/GENOMICC_APP_REDESIGN_SPEC.md` says to remove Overview from navigation, but latest accepted direction keeps it as `Metadata Overview`.
- Latest timeline feedback asks for compact group labels without horizontal separator lines; current plotting helper still draws subtle separators.
- Treatment Effects, Drug Response Integration, and parts of Multi-Omics Integration remain P1-style even though the wider app direction is generic active-dataset behavior.
- Upload Job ID retrieval is intentionally nonfunctional prototype UI.
- `pytest` has been observed to segfault in this local environment before collection; use targeted `py_compile` and smoke checks when full test startup fails.

## Future Session Loading Strategy

For general architecture work, load:

1. `agent.md`
2. `docs/CURRENT_APP_STATE.md`

For page-specific work, load:

1. `agent.md`
2. `docs/CURRENT_APP_STATE.md`
3. `docs/pages/<relevant_page>.md`
4. Relevant active spec(s) from `docs/SPEC_INDEX.md`
5. The actual implementation files before editing

Do not load every page document and every spec for a narrow page task.
