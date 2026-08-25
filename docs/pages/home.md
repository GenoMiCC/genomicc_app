# Home Page Context

Status: Active page context

## Purpose

Entry page for the GenoMiCC portal. It introduces the app as a processed multi-omics exploration prototype.

## Current Implementation

File: `pages/0_Homepage.py`

- Calls `generate_demo_data()` so example data exists before navigation into analysis pages.
- Shows the project name from `src.config.PROJECT_NAME`.
- States the scientific scope and warns that raw sequencing/instrument processing is upstream.
- Contains a visible documentation to-do note.

## Data Sources

- `src.config.PROJECT_NAME`
- `src.data.demo_data.generate_demo_data`

## Controls / Visualizations / Analyses

No analytical controls, plots, or downloads.

## Session State

No direct session-state writes.

## Accepted Decisions

- The app should present itself as a processed-data portal, not a raw-data processing workflow.

## Known Issues

- The page still contains a general `To do` info block that may feel like developer-facing placeholder copy.

## Relevant Specs

- `docs/GENOMICC_APP_REDESIGN_SPEC.md`
- `docs/CURRENT_APP_STATE.md`
