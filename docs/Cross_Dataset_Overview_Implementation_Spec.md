# Cross-Dataset Overview — Implementation Spec

## Scope

Implement a new active Streamlit page:

`pages/6_Cross_Dataset_Overview.py`

The page should provide a generic, feature-centric overview across registered GenoMiCC datasets and projects.

The first version must support multiple feature types rather than metabolites only.

Examples:

- Metabolite
- Species
- Gene
- Protein
- Other supported feature roles already represented in the app

The core workflow is:

1. Select a feature type.
2. Select/search a feature available across compatible datasets.
3. Find where that feature occurs across projects/datasets.
4. Show which samples and experimental conditions are associated with it.
5. Visualize the feature separately within each project.
6. Optionally show a combined cross-project view when scientifically appropriate.

This is a focused new-page implementation only.

Do **not** redesign, refactor, rename, or otherwise modify unrelated existing pages, functions, analyses, or workflows.

If reusable functionality already exists, reuse it. If new functionality is required, place it in the appropriate existing `src/` layer.

Do not perform unrelated cleanup.

---

## 1. Page name and navigation

Create:

`pages/6_Cross_Dataset_Overview.py`

Register it in `app.py` as:

**Cross-Dataset Overview**

Place it in the appropriate active navigation section.

Do not rename or reorder unrelated pages unless required solely to register this new page.

---

## 2. Data sources

Search across both:

- registered repository datasets from the existing dataset/discovery infrastructure;
- validated temporary datasets from `st.session_state["temporary_datasets"]`.

Reuse the current shared dataset catalogue, discovery, loading, role, and temporary-dataset infrastructure.

Do not create a second registry or an independent dataset-discovery mechanism.

---

## 3. Feature type selector

At the top of the page show:

```text
Cross-Dataset Overview

Feature type
[ Metabolite | Species | Gene | Protein | ... ]

Feature
[ search/select feature ]
```

The available feature types should be derived from supported dataset roles where practical.

The initial feature-role mapping can follow the app's existing role semantics, for example:

- Metabolite → metabolomics / microbe-metabolite roles
- Species → microbiome / amplicon / taxonomy roles
- Gene → transcriptomics / rnaseq / riboseq roles
- Protein → proteomics roles

Use `src/data/roles.py` or existing role semantics rather than duplicating role definitions inside the page.

Do not hard-code project-specific feature mappings.

---

## 4. Feature selector/search

Once a feature type is selected, dynamically build the available feature list from compatible registered datasets.

The feature selector should:

- allow searching/selecting one feature;
- only show features relevant to the selected feature type;
- preserve original feature names/IDs;
- support conservative normalized matching for trivial differences such as capitalization or whitespace.

Do not implement aggressive fuzzy matching in this first version.

Do not automatically assume biologically similar labels are identical.

Do not implement ontology mapping, synonym resolution, KEGG/UniProt/NCBI identifier translation, or automated identifier harmonization yet.

---

## 5. Shared implementation

Keep the page thin.

Before creating anything new, inspect and reuse existing modules such as:

- `src/data/dataset_catalog.py`
- `src/data/discovery.py`
- `src/data/loaders.py`
- `src/data/metadata_semantics.py`
- `src/data/roles.py`
- existing visualization modules

If new generic cross-dataset logic is required, create:

`src/data/cross_dataset.py`

This module should remain framework-independent and should not import Streamlit.

Possible responsibilities/functions include:

- `normalize_feature_name()`
- `available_feature_types()`
- `collect_available_features()`
- `find_feature_occurrences()`
- `prepare_cross_dataset_measurements()`
- `extract_feature_metadata()`
- measurement-unit extraction
- long-form cross-project table preparation

Use generic names such as `feature`, not metabolite-specific names.

If new reusable figures are needed, create:

`src/visualization/cross_dataset.py`

Possible responsibilities:

- Sankey/flow overview
- per-project feature plot
- optional combined comparison plot

Reuse existing Plotly or plotting helpers when appropriate.

Do not duplicate existing dataset loading, metadata alias handling, role semantics, or filtering logic.

---

## 6. Summary metrics

After selecting a feature, show compact summary metrics such as:

```text
Found in:
X projects · Y datasets · Z samples
```

Only count datasets in which the selected feature is actually present.

Avoid counting a project/dataset merely because it contains the same data type.

---

## 7. Project → Dataset → Samples / Conditions overview

Create a compact cross-dataset overview showing where the selected feature appears.

Conceptually:

```text
Project
  → Dataset
    → Samples / relevant conditions
```

Prefer a Sankey/flow visualization when it remains readable.

Use metadata semantics dynamically rather than requiring a single hard-coded condition column.

Relevant metadata may differ by dataset and could include, where available:

- treatment/group
- disease/condition
- sample type
- timepoint
- experimental condition
- response group
- other useful categorical metadata

Do not force every project into the same condition field.

If no useful condition metadata exists, fall back gracefully to:

```text
Project → Dataset → Samples
```

A compact supporting table may also be shown if useful.

Do not redesign or alter other metadata visualizations elsewhere in the app.

---

## 8. Per-project measurement plots

Below the cross-dataset overview, show one plot per project containing the selected feature.

Example:

```text
P1
[feature measurement plot]

P3
[feature measurement plot]

P6
[feature measurement plot]
```

Each project plot should:

- show the selected feature across relevant samples;
- preserve the dataset/project's native measurement scale;
- show the unit when available;
- retain dataset identity if a project contains more than one compatible dataset;
- use useful available metadata for grouping/coloring when appropriate;
- use simple plots consistent with the existing app style.

Possible plot types include box + points, strip/point plots, or equivalent simple distributions depending on available metadata.

Do not add statistical testing in this first version.

Do not automatically convert units.

---

## 9. Measurement labels should be generic

Because the page supports multiple feature types, avoid assuming every measurement is a concentration.

Use suitable generic labeling such as:

- Measurement value
- Abundance
- Expression
- Intensity
- Concentration

where the dataset role/metadata supports a more specific label.

For example:

- metabolite → concentration/intensity
- species → abundance
- gene → expression/count/normalized expression
- protein → abundance/intensity

Reuse available role/schema information where possible.

Do not invent units or measurement types when they are not present in the source data.

---

## 10. Optional combined cross-project plot

Add an optional control:

```text
[ ] Show projects together
```

When enabled:

### If values are directly comparable

If measurement types and units are clearly compatible, allow a combined raw-value plot across projects.

### If units/scales differ

Do not silently combine raw values.

Instead provide a clearly labelled normalized comparison, for example:

```text
Within-project scaled value
```

Use a simple method such as:

- within-project z-score; or
- within-project min-max scaling.

State which method is being used.

Raw/native per-project plots must remain visible and remain the primary view.

Do not perform automatic unit conversion in this first version.

---

## 11. Scientific safeguards

The first version should remain conservative.

Requirements:

- Do not merge features based on vague string similarity.
- Do not infer biological equivalence from similar names.
- Do not automatically harmonize identifiers across databases.
- Do not automatically convert units.
- Do not imply that raw measurements from different projects are directly comparable when scales/units differ.
- Clearly distinguish native/raw values from normalized combined values.
- Preserve missing values appropriately.
- Do not introduce statistical testing.
- Do not introduce pathway analysis.
- Do not introduce correlation/network analysis.
- Do not introduce cross-project batch correction or harmonization.

This page is an overview/exploration page only.

---

## 12. Page structure

The first version should remain simple.

Suggested layout:

```text
Cross-Dataset Overview

Feature type
[selector]

Feature
[search/select]

Found in
X projects | Y datasets | Z samples

Where is this feature found?
[Sankey / compact flow]
[optional supporting summary table]

Measurements across projects

P1 · Dataset A
[plot]

P3 · Dataset B
[plot]

P6 · Dataset C
[plot]

[ ] Show projects together

[combined raw or clearly labelled scaled plot]
```

Do not add unnecessary tabs in the first version unless the existing app architecture strongly requires them.

---

## 13. Existing app structure must be preserved

The app has already been substantially restructured.

Respect the current architecture:

- `pages/` = thin Streamlit controllers
- `src/data/` = framework-independent discovery/loading/schema/data preparation
- `src/analysis/` = scientific/statistical calculations
- `src/visualization/` = reusable figures
- `src/components/` = reusable Streamlit UI components
- `src/services/` = higher-level application orchestration when genuinely needed

If a function already exists, reuse it.

If a new function is required, place it in the appropriate existing layer.

Do not move existing functions merely for cosmetic reasons.

Do not create generic dumping-ground modules such as `utils.py`.

Do not introduce `src/workflows/` for this task.

---

## 14. Explicitly out of scope

Do **not** modify unrelated existing functionality.

Specifically, do not:

- redesign Metadata Overview;
- redesign Data Explorer;
- change Upload & Explore;
- change Microbiome;
- change Metabolomics;
- change Metabolite-Microbe Explorer;
- redesign Multi-Omics Integration;
- rename Multi-Omics Integration;
- implement Patient-Specific Integration;
- change dataset registration behavior;
- change temporary dataset semantics;
- change existing metadata filter behavior;
- refactor existing scientific methods;
- remove legacy loaders;
- reorganize unrelated `src/` modules;
- rewrite README;
- modify internal docs;
- perform broad repository cleanup;
- perform formatting-only changes to unrelated files.

Only modify existing files when strictly necessary to:

1. register the new page;
2. reuse existing functionality cleanly;
3. expose a small generic helper needed by the new page.

Preserve all unrelated existing behavior.

---

## 15. Tests

Add focused tests for new framework-independent cross-dataset functionality.

Examples:

- feature-name normalization;
- feature-type → compatible-role mapping;
- available feature collection;
- feature occurrence discovery;
- correct project/dataset/sample counting;
- unit extraction;
- preparation of per-project long-form measurements;
- behavior when condition metadata is absent;
- behavior when units differ.

Do not add heavy Streamlit UI tests.

Keep active tests under `tests/`.

The existing local pytest bootstrap may exit with code 139. If that still occurs:

- run direct Python tests/import smoke checks for the new modules;
- report the known environment issue clearly.

---

## 16. Validation

After implementation, verify:

1. `app.py` compiles/imports.
2. All active pages compile.
3. `pages/6_Cross_Dataset_Overview.py` imports successfully.
4. Existing registered datasets still load normally.
5. Compatible temporary datasets can also contribute features.
6. Feature type selection restricts feature discovery to appropriate roles.
7. Selecting a feature returns only datasets actually containing that feature.
8. Project/dataset/sample counts are correct.
9. Missing condition metadata is handled gracefully.
10. Per-project plots preserve native measurement scale.
11. Units are shown when available.
12. Combined raw plotting is not used when units/scales are incompatible.
13. Normalized combined plots are clearly labelled.
14. `src/data` remains Streamlit-independent.
15. No `src/data → src/components` dependency is introduced.
16. Existing pages and functionality remain unchanged.

---

## 17. Final report

At completion, report:

- files created;
- existing files modified;
- new page registration change;
- shared functions reused;
- new functions added and why they were necessary;
- supported feature types in the first version;
- how feature matching works;
- how project/sample/condition summaries are prepared;
- how measurement units/scales are handled;
- how the combined plot behaves when projects are not directly comparable;
- tests added;
- validation results;
- any limitations intentionally left for a later version;
- `git status --short`.

Explicitly confirm that unrelated existing pages/functions were not changed.

Do not start additional refactoring or a second version after completing this task.
