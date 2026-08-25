# Specification Index

Status: Active documentation index

This file records the current role of repository specification and design files. It does not replace the specs; it tells future Codex sessions which files to load for a task.

## Active Specs

- `docs/UPLOAD_AND_EXPLORE_FINAL_SPEC.md`: main prescriptive target for Upload & Explore, plus matching Data Explorer style expectations.
- `docs/UPLOAD_AND_EXPLORE_LATEST_CHANGES_SPEC.md`: latest accepted addendum for Upload & Explore; apply on top of the final spec.
- `docs/DATA_EXPLORER_DATA_READY_ANALYSIS_SPEC.md`: active target for the Data Explorer "Data ready for analysis" section.
- `docs/MICROBIOME_PAGE_FINAL_REDESIGN_SPEC.md`: active target for the Microbiome page.
- `docs/GenoMiCC_Metabolomics_Prototype_Spec.md`: active prototype target for the Metabolomics page; partially implemented.
- `docs/patient_overview_spec.md`: active historical-to-current bridge for longitudinal patient/sample timelines. Later conversation decisions supersede shaded group blocks and P1-specific assumptions.

## Reference / Historical Docs

- `docs/current_genomicc_app_documentation.md`: broad documentation snapshot. Useful background, but may lag behind the current repository after recent Overview, upload, Data Explorer, and formatting changes.
- `docs/GENOMICC_APP_REDESIGN_SPEC.md`: broad redesign specification. Important direction, but it conflicts with the current accepted decision to keep and rename the Overview page as Metadata Overview.
- `docs/Genomicc_group_info.md`: consortium project background, not an implementation spec.

## Consolidation Notes

- Upload & Explore has one main active spec plus one latest-change addendum; keep both because the addendum intentionally narrows/revises parts of the larger spec.
- Metadata Overview behavior is best reconstructed from `docs/patient_overview_spec.md`, `docs/CURRENT_APP_STATE.md`, and `docs/pages/metadata_overview.md`; do not rely only on the original patient overview spec.
- Do not delete historical specs yet. Several older requirements remain useful context, but future work should prioritize actual code, latest user feedback, and the page context docs.
