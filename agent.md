# Project Agent Instructions

## Scope

These instructions apply to the `20260810_GenomiCC_App` project directory and all files within it.

## Filesystem boundary

Agents working on this project must restrict reads, searches, edits, and analysis to this project folder:

`/Users/abzershah/Downloads/20260810_GenomiCC_App`

Do not read, inspect, index, summarize, or infer from files outside this directory unless the user explicitly grants permission for a specific external path.

## Data handling

- Treat all project data as scoped to this repository.
- Do not load data from parent directories, sibling folders, home-directory locations, cloud-sync folders, browser downloads, or temporary locations outside the project unless explicitly instructed.
- Do not follow symlinks or references that resolve outside the project folder without explicit user approval.
- If a task appears to require external data, stop and ask the user for the exact approved path or source.

## Allowed project work

Within the project folder, agents may:

- Read source code, documentation, configuration, tests, templates, and project data.
- Edit files only after asking the user and receiving explicit approval for the specific code or file changes.
- Run local checks and tests that operate on this project.
- Create project-local files needed for implementation, documentation, or validation.

## Code-change approval

Before making any code changes, agents must ask the user for approval and wait for confirmation. This applies to source code, Streamlit pages, scripts, tests, configuration files, and project metadata that affects application behavior.

Agents may inspect files and propose changes without approval, but must not apply patches, rewrite files, or run commands that modify code until the user confirms.

## Safety defaults

- Preserve user changes.
- Avoid destructive actions unless explicitly requested.
- Prefer narrow, project-local commands.
- Report any blocked action caused by the filesystem boundary instead of working around it.

## Streamlit compatibility

- Prefer `use_container_width=True` for Streamlit components that should fill available horizontal space.
- Avoid `width="stretch"`, especially for `st.dataframe()`, `st.plotly_chart()`, and container methods such as `column.dataframe()`, because it is not compatible with all Streamlit versions used for this project.

## Metadata Overview page

- Treat `pages/3_Overview.py` as a clinical/sample metadata overview, with omics shown only as associated available data types.
- Do not hard-code P1-specific field names or assumptions into the Overview page.
- Detect available metadata fields dynamically. If clinical metadata is available, expose suitable patient-level categorical and numeric fields. If sample metadata is available, expose sample-level fields and longitudinal sample availability.
- If both clinical and sample metadata are available, link them through the appropriate patient/entity identifier and preserve one row per biological sample without duplicate `_x` / `_y` columns.
