# GenoMiCC UI Update Instructions

## Metadata Overview

**Update the Metadata Overview page with the following UI changes only.**

### 1. Add a Dataset dropdown directly below the "Metadata Overview" title

- Use the same shared dataset selector / compatible dataset records used by the other active analysis pages.
- The dropdown should list both registered repository datasets and compatible temporary uploaded datasets.
- Do not add an "All datasets" option.
- Once a dataset is selected, load metadata and availability only for that dataset.
- If useful, show the small project · dataset label below the selector, consistent with the Metabolomics page.

### 2. Add "Filter samples" directly below the dataset selector

- Reuse the existing shared metadata filter component already used by the Microbiome/Metabolomics analysis pages.
- Filters must be based dynamically on the selected dataset's metadata.
- Allow multiple filters to be added.
- Keep the existing Reset filters behavior.
- Do not create page-specific filtering logic if shared filter helpers already exist.

### 3. Apply the selected filters to the entire Metadata Overview page

The filtered cohort should drive:

- Samples metric
- Entities metric where applicable
- Sample types metric
- Dataset availability sample counts
- Patient timeline / longitudinal sample overview
- Metadata-source summaries and any downstream plots/tables

Do not filter the number of available data types merely because samples were filtered; data-type availability should still reflect which data modalities exist for the selected dataset.

### 4. Add a compact cohort indicator below the filters

Use a compact cohort indicator similar to the analysis pages:

`Selected cohort X / Y samples`

where:

- X = samples remaining after metadata filters
- Y = total samples in the selected dataset

If no filters are active, show X = Y.

### 5. Keep the rest of the Metadata Overview layout and visual design unchanged

The intended order should be:

```text
Metadata Overview
↓
Dataset [dropdown]
project · dataset label
↓
Filter samples
[dynamic metadata filters]
[Reset filters]
Selected cohort X / Y samples
↓
Samples | Entities | Sample types | Data types
↓
Dataset availability
↓
Patient timeline
↓
existing remaining content
```

Do not redesign the patient timeline or metadata summary visuals in this task.

---

## Microbiome

**Update `pages/4_Microbiome.py` to add the same shared `Filter samples for analysis` control used on the Metabolomics page.**

Requirements:

- Place the filter section directly below the dataset selector/project label and before the current cohort summary / tabs.
- Reuse the existing shared metadata filter component/helper already used by the Metabolomics page.
- Filters must be generated dynamically from metadata available for the selected microbiome dataset.
- Allow multiple filters to be added.
- Include the existing Reset filters control.
- Apply the filters to the microbiome analysis cohort used by all downstream tabs:
  - Overview
  - Preprocessing
  - Alpha diversity
  - Beta diversity
  - Taxonomic composition
- Update the cohort text dynamically, for example:
  - `30 of 57 samples selected · 40 microbial features`
- The Overview metrics must reflect the filtered cohort:
  - Selected samples = filtered sample count
  - Total samples = original dataset sample count
  - Microbial features unchanged unless existing preprocessing changes them
- Do not create new page-specific filtering logic if a shared filter implementation already exists.
- Do not redesign any other part of the Microbiome page.
- Preserve current analysis behavior except for applying the selected sample subset consistently across all analyses.

---

## Metabolomics

**Update `pages/5_Metabolomics.py` to hide these tabs from the user interface:**

- Differential analysis
- Heatmap
- Feature explorer

Keep only:

- Overview
- Preprocessing
- Ordination

Requirements:

- Remove/hide only the tab navigation and corresponding rendered sections.
- Keep the rest of the Metabolomics page unchanged.
- Do not alter preprocessing logic, ordination logic, dataset selection, sample filtering, cohort summaries, or existing calculations used by the remaining tabs.
- Do not delete shared analysis/visualization functions yet if they may still be useful later; simply stop exposing these three sections in the active page.
- Make sure there are no broken references or tab-index assumptions after removing them.

---

## Metabolite-Microbe Explorer

**Update `pages/10_Metabolite_Microbe_Explorer.py` with two UI corrections.**

### 1. Make "Filter samples for analysis" consistent with the Metabolomics page

The current filter UI on the Metabolite-Microbe Explorer is structurally different.

Change it to reuse the same shared filter component/pattern used by the Metabolomics page.

Requirements:

- Same overall layout and interaction pattern as Metabolomics.
- Show a compact selector for adding metadata filters.
- Allow multiple filters to be added.
- Render the active filter controls below.
- Keep the existing Reset filters behavior.
- Do not use the current large multiselect-style "Metadata filters" block.
- Reuse the shared filter implementation rather than maintaining a Metabolite-Microbe-specific version.
- Apply the selected metadata filters to the full analysis cohort used by all tabs.
- Keep the existing cohort text:
  - `Analysis cohort: X strains · Y metabolites · Z replicate samples`
- Update it dynamically after filtering.
- Preserve all existing filtering semantics; this is primarily a UI/consistency correction.

The intended visual structure should match the Metabolomics page:

```text
Filter samples for analysis
[ — Select — ]                             [+]
[active filter controls]
[Reset filters]

Analysis cohort: ...
```

### 2. Restore heatmap color-palette control in "Replicate QC"

In the `Replicate QC` tab, restore the heatmap color-palette selector that was previously requested.

The controls at the top of Replicate QC should be arranged compactly in columns, including:

- Metabolite selection
- Higher-variability threshold
- Heatmap color palette

The color-palette selector should provide only a small set of useful heatmap palettes, consistent with the main heatmap tab.

For example, reuse the same palette options/helper already used by the Metabolite-Microbe heatmap rather than defining another independent palette list.

Changing the palette must update the Replicate QC heatmap immediately.

Do not alter:

- CV/SD calculations
- replicate QC threshold logic
- current default threshold
- QC interpretation
- other Replicate QC plots/tables
- main heatmap behavior

Keep the rest of the Metabolite-Microbe Explorer unchanged.

---

## Scope Guard

Keep the rest of the pages unchanged. Do not change anything outside the instructions above.

The overall app structure has already been changed/restructured. If any function needs to be moved, place it in the appropriate existing shared location under `src/` rather than introducing duplicate page-local logic or creating unnecessary new architecture.
