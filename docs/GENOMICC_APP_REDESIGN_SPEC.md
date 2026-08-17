# GenoMiCC App Redesign Specification

## Status of this document

This file is a **prescriptive implementation specification** for improving the GenoMiCC Streamlit app with Codex. It should be treated as the design and behavior target for the app, not as a description of the current implementation.

### Requirement labels

- **REQUIRED** — implement this behavior unless technically impossible.
- **PREFERRED** — follow this design direction while allowing implementation flexibility.
- **FUTURE** — document/prepare for this, but do not implement unless explicitly requested.

---

# 1. Global app direction

## 1.1 App role

**REQUIRED**

The GenoMiCC app is a processed multi-omics exploration and analysis portal. It should help a user:

1. select a project and dataset,
2. understand what the dataset contains,
3. inspect all files,
4. understand how files are linked,
5. see which analyses are possible,
6. define a sample cohort using metadata,
7. carry that cohort into downstream project-level analyses.

The app should not present itself as a raw-data processing pipeline.

---

## 1.2 Sidebar navigation

Use the approved visual mockup as the general UI reference.

**REQUIRED**

Organize the left navigation into named sections:

```text
HOME
  Home

DATA
  Data Explorer
  Upload & Explore

ANALYSIS
  Microbiome
  Metabolomics
  Treatment Effects
  Drug Response Integration
  Multi-Omics Integration
```

### Overview page

**REQUIRED**

Remove the current `Overview` page from navigation.

Its useful dataset-summary functionality should be absorbed into `Data Explorer`.

Do not create a second page that repeats:

- sample counts,
- patient/donor counts,
- data-type counts,
- file availability,
- metadata summaries,
- dataset availability.

---

# 2. Data Explorer

## 2.1 Purpose

**REQUIRED**

`Data Explorer` is the central dataset-understanding and cohort-selection page.

A user should be able to answer the following questions on this page:

- Which project and dataset am I viewing?
- What biological/scientific question does this dataset represent?
- How many samples, patients, data types, and files are present?
- Which files belong to each data type?
- What does each file look like?
- How are the files linked?
- Which analyses are supported by the available data?
- Which metadata variables are available for sample selection?
- Which samples will be passed to downstream analyses after filtering?
- How many of the filtered samples are actually shared across the selected omics layers?

The page should avoid repeating the same information in multiple sections.

---

## 2.2 General visual template

**REQUIRED**

Use the approved Data Explorer mockup as the visual direction:

- clean white/light background,
- dark sidebar,
- compact colored summary cards,
- restrained pastel color families,
- rounded but not excessively large cards,
- clear section hierarchy,
- generous whitespace,
- no unnecessary explanatory paragraphs.

**PREFERRED**

The page should feel like a scientific data portal rather than a generic admin dashboard.

Do not overuse icons, gradients, shadows, or decorative graphics.

---

## 2.3 Dataset selection

**REQUIRED**

At the top of the page provide:

```text
Project       Dataset
[ dropdown ]  [ dropdown ]
```

The initial workflow should focus on **investigation within one project**.

### Omics filter

**PREFERRED**

Do not show an `Omics type` selector at the top unless the number of registered datasets becomes large enough that it provides clear value.

Available omics are already communicated by the Dataset Structure.

---

## 2.4 Dataset summary metrics

**REQUIRED**

Immediately below dataset selection, show compact metric cards derived dynamically from the selected dataset.

Examples:

- Biological samples
- Patients / donors, when meaningful
- Data types
- Files
- Sampling stages, when meaningful

Do not infer biological sample counts from arbitrary table row counts.

Use `sample_metadata.sample_id` as the primary sample-count source where available.

---

# 3. About this dataset

## 3.1 Presentation

**REQUIRED**

Place this content inside:

```python
with st.expander("About this dataset", expanded=False):
```

Inside the expander, show the short description using `st.info`.

Example structure:

```python
with st.expander("About this dataset", expanded=False):
    st.info("Short dataset description.")

    st.markdown("**Questions you can investigate**")
    ...
```

The section should be collapsed by default.

---

## 3.2 Content rules

**REQUIRED**

Keep this section minimal.

It should contain only:

1. one concise description of the dataset,
2. a short list of scientific questions that can be investigated.

Do **not** repeat:

- the complete file list,
- all available data types,
- identifiers,
- dimensions,
- analysis-method details.

Those are shown elsewhere.

### Example for P1

Description:

> Synthetic example dataset demonstrating links between gut microbiome drug metabolism and colorectal-cancer therapy response using paired microbiome, metabolomics, clinical, and drug-response data.

Possible questions:

- Do treatments alter microbial community composition?
- Which metabolites change following treatment?
- Are microbial and metabolite responses associated?
- Do clinical variables relate to omics responses?
- Which microbial species, metabolites, or candidate genes may contribute to drug biotransformation?

---

# 4. Dataset Structure

## 4.1 Purpose

**REQUIRED**

Show a dynamic visual hierarchy of the selected dataset:

```text
Selected dataset
    → Data type
        → File role
            → Actual file
```

The visualization must be generated from the dataset metadata / YAML and actual files, not hard-coded for P1.

---

## 4.2 Visual style

**REQUIRED**

Use visually distinct color families for major data types.

Example:

- Metadata — blue
- Microbiome — green
- Metabolomics — purple
- Drug response / treatment — orange
- Multi-omics / integration — teal
- Mechanistic / validation — muted red/pink
- Other project-specific types — additional restrained colors

Child nodes should use lighter shades of the same parent color family.

### Leaf node content

Each file leaf should show:

1. human-readable file role,
2. actual filename,
3. meaningful dimensions.

Examples:

```text
Sample metadata
example_sample_metadata.csv
18 samples × 14 attributes
```

```text
Taxonomy
microbiome_taxonomy.csv
120 taxa × 7 attributes
```

```text
Metabolomics abundance
metabolomics_abundance.csv
18 samples × 250 features
```

Do not call every row a sample.

Dimension labels must reflect the likely unit of observation.

---

# 5. Common identifiers

## 5.1 Presentation

**REQUIRED**

Place identifier/linkage information inside a separate collapsed expander:

```python
with st.expander("Common identifiers", expanded=False):
```

Use a compact table rather than prose.

Example:

| Identifier | Purpose |
|---|---|
| `sample_id` | Connects sample metadata with sample-level omics and clinical measurements |
| `pat_id` | Connects longitudinal samples from the same patient |
| `drug_id` | Connects drug metadata with response, candidate, validation, and assay tables |
| Microbial feature ID | Connects abundance features with taxonomy / strain annotations |
| Metabolite feature ID | Connects metabolomics features with metabolite annotations |

Only show identifiers relevant to the selected dataset.

---

# 6. Available Analyses

## 6.1 Purpose

**REQUIRED**

Dataset Structure answers:

> What data do I have?

Available Analyses should answer:

> What can I do with these data?

Show analyses dynamically based on the capabilities of the selected dataset.

Do not show unsupported analyses as if they are available.

---

## 6.2 Information shown per analysis

**REQUIRED**

Each analysis branch/card should communicate:

1. analysis category,
2. example method or statistical test,
3. example output / plot type.

Example:

```text
Multi-omics
    → Microbe–metabolite associations
        → Linear / rank correlation
            Pearson
            Spearman
        → FDR correction
        → Example outputs
            correlation heatmap
            association network
            ranked positive / negative associations
```

### Example analysis families

#### Microbiome

- Alpha diversity
  - Shannon
  - Simpson
  - observed taxa/features
  - paired t-test / Wilcoxon when applicable
- Beta diversity
  - Bray-Curtis
  - Jaccard
  - PCoA
- Taxonomic composition
- Differential abundance
  - show only when a valid method is implemented

#### Metabolomics

- PCA
- Bray-Curtis PCoA
- Differential metabolites
  - paired tests when applicable
  - FDR correction
- HMDB / class enrichment

#### Multi-omics

- Microbe–metabolite associations
- Pearson correlation
- Spearman correlation
- FDR correction
- heatmap / association network outputs

#### Treatment Effects

- Strain vs community response
- Chemical similarity
- Biological similarity
- Chemical vs biological similarity

#### Mechanistic Investigation

- Candidate metabolites
- Candidate microbes
- Candidate genes
- Validation evidence

---

## 6.3 Mini-figures and icons

**REQUIRED**

Do **not** use AI-generated scientific figures, icons, or illustrations in the production app.

Prefer, in this order:

1. simple programmatically generated SVG / HTML / Plotly mini-visuals,
2. openly licensed scientific SVG/icon libraries,
3. openly licensed generic UI icon libraries.

Examples of useful mini-visuals:

- small heatmap for correlation,
- small scatter/ordination diagram for PCA/PCoA,
- small volcano plot,
- stacked composition bars,
- small network diagram,
- simple dendrogram.

These are conceptual UI illustrations, not scientific results.

### External visual resources

Every third-party asset must have traceable:

- source,
- creator where required,
- license,
- original asset reference.

Store this information in a repository file such as:

```text
assets/ATTRIBUTIONS.md
```

Do not use or cite the Pakkir Shah et al. Nature Protocols article as a visual-resource reference.

---

# 7. Explore this dataset

This section replaces the current simple preview/metadata-level workflow.

It has four sequential purposes:

1. inspect files,
2. inspect metadata,
3. define the analysis cohort,
4. confirm the data that will be passed to analysis.

---

## 7.1 Step 1 — Inspect files

**REQUIRED**

The user must be able to preview **every file in the selected dataset**, not only metadata files.

Provide a file selector whose labels retain data-type context.

Example:

```text
Metadata · Sample metadata
Metadata · Clinical metadata
Microbiome · Abundance
Microbiome · Taxonomy
Metabolomics · Abundance
Metabolomics · Feature annotations
Drug response · Drug metadata
...
```

For the selected file, display:

- human-readable role,
- filename,
- dimensions,
- preview of the first **20 rows**,
- full-file download.

Twenty rows is the preferred default. Ten rows is acceptable if page performance requires it.

The preview is for structural understanding, not full browsing.

---

# 8. Metadata summary

## 8.1 Purpose

**REQUIRED**

After general file inspection, show a dedicated metadata summary used to understand possible cohort filters.

At minimum, report:

- metadata attribute,
- levels / range,
- counts.

Example:

| Attribute | Levels | Counts |
|---|---|---|
| `sampling_stage` | Baseline, Post-T1, Post-T2 | 6 / 6 / 6 |
| `treatment` | Control, 5-FU | 9 / 9 |
| `toxicity_grade` | 0, 1, 2 | 7 / 8 / 3 |
| `sex` | Female, Male | 10 / 8 |

High-cardinality variables should be handled sensibly.

Do not produce huge level lists for:

- unique IDs,
- free text,
- near-unique timestamps,
- continuous numerical variables.

For continuous numeric values, show useful summaries/ranges instead.

---

# 9. Metadata sources used for filtering

## 9.1 Canonical metadata

**REQUIRED**

Treat `sample_metadata` as the canonical starting point for sample filtering.

The filtered cohort must always resolve to a set of `sample_id` values.

---

## 9.2 Clinical metadata

**REQUIRED**

Clinical metadata may also contribute filter variables, but only when the relationship to samples is deterministic and safe.

### Case A — Sample-level clinical variable

If `clinical_metadata` contains a unique row per `sample_id`, its eligible columns may be joined onto the analysis metadata table using `sample_id`.

Example:

```text
sample_id
sampling_stage
toxicity_grade
5FU_AUC
```

These may be directly exposed as sample filters.

### Case B — Patient-level clinical variable

If a patient-level field can be mapped through:

```text
pat_id → sample_id
```

it may be propagated to all samples belonging to that patient.

Example:

```text
pat_id = P001
sex = Female
```

All samples belonging to `P001` may inherit `sex = Female` for filtering.

### Case C — Ambiguous longitudinal/event-level clinical records

Do **not** automatically expose a clinical variable as a sample filter when:

- one sample maps to multiple clinical records,
- the temporal relationship to the sample is ambiguous,
- event records cannot be deterministically assigned to a sample,
- joining would duplicate sample rows.

Such variables may still be previewed in the file explorer.

They should not be used as cohort filters until explicit linkage logic exists.

---

## 9.3 Analysis metadata table

**PREFERRED**

Internally construct a sample-level analysis metadata table:

```text
sample_metadata
      +
safe sample-linked clinical fields
      +
safe patient-level fields propagated through pat_id
      ↓
analysis_metadata
```

This table should contain exactly one row per analysis `sample_id`.

The filtering UI should operate on this resolved table rather than independently filtering multiple metadata files.

---

# 10. Sample filtering UI

## 10.1 General behavior

**REQUIRED**

Below the metadata summary, provide:

```text
Filter samples for analysis
```

The user should be able to add multiple metadata filters.

Example:

```text
sampling_stage ∈ {Post-T1, Post-T2}
AND
treatment = 5-FU
AND
toxicity_grade ∈ {1, 2}
```

Multiple filter conditions should use **AND** logic by default.

Within a single categorical variable, selecting multiple values should use **OR** logic.

---

## 10.2 Control type

**PREFERRED**

Choose the filtering control according to variable type:

- categorical → multiselect,
- boolean → select/multiselect,
- continuous numeric → range slider or min/max inputs,
- date → date-range control,
- unique ID → normally exclude from standard filter UI,
- high-cardinality free text → normally exclude.

Do not expose every metadata column indiscriminately.

---

## 10.3 Filter feedback

**REQUIRED**

Always show the effect of filtering immediately.

Example:

```text
18 total samples
↓
8 samples selected
```

Provide a clear:

```text
Reset filters
```

control.

Prevent downstream analysis if zero samples remain.

---

# 11. Cohort state

**REQUIRED**

Store the resolved selected sample IDs centrally in `st.session_state`.

Conceptually:

```python
st.session_state["selected_project_id"]
st.session_state["selected_dataset_id"]
st.session_state["selected_sample_ids"]
st.session_state["active_sample_filters"]
```

Downstream analysis pages should use this cohort by default.

A user should not need to rebuild the same sample filters independently on every analysis page.

If an analysis page modifies the cohort locally, make the distinction visible.

---

# 12. Data selected for analysis

## 12.1 Purpose

**REQUIRED**

After filtering, show a final summary explaining exactly what will be passed into downstream analyses.

This is distinct from the original dataset summary.

Example:

```text
Data selected for analysis

8 of 18 samples selected
```

Then summarize sample availability for each relevant data layer.

Example:

| Data layer | Selected samples available | Features / attributes |
|---|---:|---:|
| Sample metadata | 8 / 8 | 14 attributes |
| Clinical metadata | 8 / 8 | 28 attributes |
| Microbiome abundance | 8 / 8 | 120 features |
| Metabolomics abundance | 7 / 8 | 250 features |

When appropriate, also report the files involved.

Example:

```text
Microbiome
2 related files available:
- abundance
- taxonomy

8 selected samples available in the abundance table
```

```text
Metabolomics
2 related files available:
- abundance
- feature annotations

7 selected samples available in the abundance table
```

---

## 12.2 Multi-omics sample intersection

**REQUIRED**

Do not assume every selected sample exists in every omics table.

For analyses requiring multiple sample-level tables, compute the actual intersection.

Example:

```text
8 metadata-filtered samples

Microbiome available: 8
Metabolomics available: 7

Shared microbiome × metabolomics samples: 7
```

Then state explicitly:

> 7 shared samples will be used for microbiome × metabolomics analysis.

This shared intersection should be what the downstream multi-omics analysis actually receives.

---

# 13. References & visual resources

## 13.1 Presentation

**REQUIRED**

Place visual-resource references inside a collapsed expander near the bottom of Data Explorer:

```python
with st.expander("References & visual resources", expanded=False):
```

Only list resources that are actually used by the interface.

Examples may include:

- BioIcons,
- Font Awesome Free,
- Plotly,
- another explicitly open scientific SVG source.

Show relevant licenses.

The full per-asset record should live in `assets/ATTRIBUTIONS.md`.

Do not add the user's Nature Protocols paper to this visual-resource section.

---

# 14. Recommended Data Explorer page order

**REQUIRED**

Use this overall order:

```text
Data Explorer

Project / Dataset selection

Dataset summary metrics

▸ About this dataset
    st.info(short description)
    Questions you can investigate

Dataset Structure
    dynamic colored hierarchy

▸ Common identifiers
    compact identifier table

Available Analyses
    analysis categories
    example methods/tests
    small non-AI scientific mini-visuals

Explore this dataset

    1. Inspect files
       file selector
       dimensions
       first 20 rows
       download

    2. Metadata summary
       attributes
       levels/ranges
       counts

    3. Filter samples for analysis
       multiple metadata filters
       total → selected count
       reset

    4. Data selected for analysis
       selected samples by layer
       feature/attribute counts
       files involved
       multi-omics shared sample intersection

▸ References & visual resources
```

---

# 15. Reusable components

**PREFERRED**

Where practical, move reusable functionality out of page-level code.

Potential components/helpers:

```text
src/components/
    dataset_summary.py
    dataset_structure.py
    analysis_capabilities.py
    file_preview.py
    metadata_summary.py
    sample_filter.py
    selected_data_summary.py
```

Exact filenames are flexible.

The important requirement is to avoid placing all rendering and data-resolution logic in one large Streamlit page file.

---

# 16. Data Explorer implementation constraints

## REQUIRED

- Do not hard-code the P1 file hierarchy.
- Do not assume every row is a sample.
- Do not assume all omics tables contain identical samples.
- Do not expose ambiguous clinical-event records as sample filters.
- Do not duplicate file inventories in `About this dataset`.
- Do not duplicate Data Explorer summary information on a separate Overview page.
- Do not use AI-generated scientific icons or figures in the app.
- Do not use third-party visual assets without attribution/license information.
- Do not silently drop samples without showing the user the resulting sample count.
- Do not run downstream analyses on a different cohort from the one reported to the user.

---

# 17. Future Data Explorer extensions

## FUTURE

Do not implement these unless explicitly requested:

- cross-project cohort construction,
- cross-project multi-omics integration,
- advanced clinical event-to-sample temporal matching,
- cohort save/load,
- named cohort presets,
- collaborative cohort sharing,
- complex Boolean filter builders with nested AND/OR groups,
- full interactive file browsers for very large tables.

The preliminary app should remain focused on clear, reproducible analysis **within a selected project/dataset**.

---

# 18. Remaining pages to specify

The following sections should be added after page-by-page design review:

- Homepage
- Upload & Explore
- Microbiome
- Metabolomics
- Treatment Effects
- Drug Response Integration
- Multi-Omics Integration
- Global download behavior
- Global error/warning/empty states
- Performance requirements
- Final code-organization rules

# 19. Global UX, interaction, and performance principles

## 19.1 Information density with low interaction cost

**REQUIRED**

Across every page, optimize for:

- fewer vertical scrolls,
- fewer clicks,
- fewer controls competing for attention,
- more useful information visible by default,
- minimal repeated user input,
- minimal full-page reruns.

The design goal is:

> Maximum useful information from a page with minimum user interaction.

This does **not** mean placing everything on screen simultaneously. Use visual hierarchy, columns, compact summaries, expanders for secondary detail, and context-sensitive controls so the user sees the most important information first.

## 19.2 Layout rules

**REQUIRED**

Where applicable, use Streamlit columns to keep related content side-by-side rather than stacking every control vertically.

Typical pattern:

```python
c1, c2, c3 = st.columns(3)
```

Good candidates include:

- manual-upload sections,
- compact metric cards,
- related filter controls,
- file-role mapping cards,
- validation summaries,
- analysis-capability summaries.

Do not force wide tables, file previews, dendrograms, networks, large plots, or complex validation messages into narrow columns. These should use the full content width when readability benefits.

## 19.3 Progressive disclosure

**REQUIRED**

Show high-value information automatically and hide secondary detail behind lightweight disclosure controls.

Use `st.expander` for content such as:

- About this dataset,
- Common identifiers,
- References & visual resources,
- detailed validation explanations,
- advanced parameters,
- optional technical details.

Do not hide information the user needs to make the next decision.

Avoid workflows where the user must repeatedly click through multiple nested panels merely to understand what data are available.

## 19.4 Avoid unnecessary widgets

**REQUIRED**

Do not create a control unless the user needs it.

Prefer:

- automatically derived file roles where confidence is high,
- automatically detected identifier candidates,
- automatically computed dataset dimensions,
- automatically detected analysis capabilities,
- automatically propagated cohort state,
- sensible defaults.

Automatic detection must remain overridable when it affects data linkage or scientific interpretation.

## 19.5 Streamlit fragments

**REQUIRED WHERE BENEFICIAL**

Use `@st.fragment` for interactive subsections that can update independently from the rest of a page.

Strong candidates include:

- sample-filter controls and selected-sample counts,
- file preview selectors,
- column-mapping controls,
- analysis parameter panels,
- lightweight analysis-result refreshes,
- upload validation sections after files have already been parsed.

The purpose is to prevent a small interaction from unnecessarily rerunning expensive page-level discovery, file loading, validation, or visualization code.

Do not fragment every function mechanically. Use fragments where a UI region has a meaningful independent rerun boundary.

## 19.6 Forms

**PREFERRED WHERE MULTIPLE INPUTS BELONG TO ONE ACTION**

Use `st.form` when several related inputs should be applied together rather than triggering a rerun after every field change.

Examples:

- dataset information during manual upload,
- final confirmation of column mappings,
- advanced analysis parameters,
- registration of an uploaded dataset.

Do not use forms for controls that should provide immediate feedback, such as interactive sample filtering when the selected-sample count should update live.

## 19.7 Session state

**REQUIRED**

Use `st.session_state` deliberately to preserve important cross-rerun and cross-page state, including where relevant:

- selected project,
- selected dataset,
- selected sample IDs,
- active metadata filters,
- confirmed file-role mappings,
- confirmed identifier mappings,
- temporary uploaded dataset manifest,
- analysis selections that should persist across pages.

Do not repeatedly reconstruct user decisions from widgets when the state has already been resolved.

Keep session-state keys organized and predictable.

## 19.8 Data caching

**REQUIRED WHERE SAFE**

Use `@st.cache_data` for deterministic data-producing operations that are expensive or repeatedly executed and whose outputs can safely be cached as data values.

Examples:

- reading registered CSV/TSV/Parquet tables,
- reading dataset YAML/manifest metadata,
- dataset discovery,
- calculating reusable metadata summaries,
- computing file dimensions,
- resolving stable sample intersections,
- deterministic preprocessing used repeatedly by several views,
- expensive statistical calculations when all relevant inputs/parameters are included in the cache key.

Use appropriate invalidation strategies such as function arguments, file modification/version information, or TTL where source data may change.

Growing consortium datasets must not remain indefinitely stale merely because they were cached.

## 19.9 Resource caching

**REQUIRED WHERE APPLICABLE**

Use `@st.cache_resource` only for shared resource-like objects that should not be recreated repeatedly, for example:

- database/service clients,
- future Nextcloud/WebDAV client connections where appropriate,
- expensive immutable model/resource initialization.

Do not use `st.cache_resource` as a substitute for `st.cache_data` for ordinary DataFrames or user-specific mutable analysis data.

Be particularly careful with mutable shared resources because they may be shared across reruns/sessions.

## 19.10 Avoid unnecessary reruns

**REQUIRED**

Do not use `st.rerun()` reflexively.

Prefer, in order where appropriate:

1. widget callbacks,
2. session state,
3. fragments,
4. forms,
5. targeted reruns only where the UI genuinely requires them.

Avoid code paths where one user action triggers repeated full-script reruns.

## 19.11 Expensive computations

**REQUIRED**

Do not run expensive analyses merely because the page rendered.

Separate:

- inexpensive automatic summaries that help the user understand the dataset,
- expensive analyses that should run only when relevant inputs are resolved.

Where an analysis is sufficiently expensive, use a clear action such as `Run analysis`, but do not add a button for trivial calculations that can appear instantly.

## 19.12 File loading and previews

**REQUIRED**

Avoid repeatedly re-reading the same uploaded or registered file during a single session/page workflow.

Parse once where practical, cache/reuse the result, and derive previews/summaries from the parsed object.

For previews, display only the requested small number of rows rather than rendering full tables.

## 19.13 Advanced Streamlit features

**PREFERRED**

Use current Streamlit capabilities where they simplify interaction or reduce reruns, rather than recreating behavior through custom hacks.

Potentially useful features include:

- `st.fragment`,
- `st.form`,
- `st.session_state`,
- widget callbacks,
- `st.cache_data`,
- `st.cache_resource`,
- `st.dialog` for genuinely modal workflows,
- `st.status` / progress UI for multi-step validation or retrieval,
- `st.empty` containers for targeted dynamic updates,
- `st.stop` for clean early termination after blocking validation failures.

Only use these features when they improve usability, clarity, or execution behavior.

## 19.14 Performance is part of UX

**REQUIRED**

Codex should treat perceived responsiveness as a design requirement.

A page should not visibly rebuild expensive sections because the user changed one unrelated selector.

Before adding new controls or calculations, consider:

- What actually needs to rerun?
- Can this operation be cached?
- Can this UI region be isolated in a fragment?
- Should inputs be batched in a form?
- Is the value already in session state?
- Can a compact automatically derived summary replace another user interaction?

The preferred architecture is a small number of stable page-level operations plus independently interactive subsections.
