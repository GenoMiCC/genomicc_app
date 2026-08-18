# Upload & Explore — Prescriptive Redesign Specification

> **Final consolidated version.** This file includes the complete Upload & Explore redesign plus the required corresponding style update for the existing Data Explorer page so Codex can implement both consistently.

## Purpose of this document

This file defines the required redesign of the **Upload & Explore** page in the GenoMiCC Streamlit app.

It is a **prescriptive implementation specification** for Codex. It should be treated as the target behavior and UI for this page, not as documentation of the current implementation.

### Requirement labels

- **REQUIRED** — implement unless technically impossible.
- **PREFERRED** — follow this direction while allowing implementation flexibility.
- **FUTURE** — prepare/document, but do not fully implement yet.

---

# 1. Page role

## REQUIRED

The **Upload & Explore** page should act as the ingestion, validation, linkage, and cohort-preparation page for external or user-provided processed datasets.

It should support two ingestion routes:

1. **Manual file upload**
2. **Dataset retrieval using a unique Job ID**

Both routes must eventually converge into the same standardized internal dataset representation before downstream analysis.

The page should not be a second example-data page.

---

# 2. Remove the current example-data workflow

## REQUIRED

Remove the existing option to:

- use preloaded example data,
- auto-fill the page with synthetic example files,
- download example processed files from this page,
- populate the page with the current six-sample demonstration dataset.

The registered example datasets should remain discoverable through **Data Explorer**, not through Upload & Explore.

The Upload & Explore page should focus only on bringing in new data.

---

# 3. High-level page layout

## REQUIRED

At the top, show two ingestion options side-by-side.

Example:

```text
Upload & Explore

Add processed data to the portal

┌───────────────────────────────┐   ┌───────────────────────────────┐
│ Upload files manually         │   │ Retrieve dataset              │
│                               │   │                               │
│ Add processed metadata,       │   │ Enter a GenoMiCC Job ID      │
│ microbiome, metabolomics,     │   │                               │
│ and other data files.         │   │ [_________________________]   │
│                               │   │                               │
│ [ Upload files ]              │   │ [ Retrieve ]                  │
└───────────────────────────────┘   └───────────────────────────────┘
```

Use `st.columns` so these options are visible at the same time.

Do not make the user scroll through one ingestion mode before discovering the other.

---

# 4. Global UX rule for this page

## REQUIRED

Design for:

- fewer scrolls,
- fewer clicks,
- fewer visual distractions,
- maximum useful information visible automatically,
- minimal page-wide reruns.

Use horizontal layouts wherever practical.

Examples:

```python
c1, c2, c3 = st.columns(3)
```

Use columns for:

- upload sections,
- file mapping,
- validation summaries,
- selected-data summaries,
- compact configuration controls.

Do not force full-width vertical stacking when three related items can fit comfortably side-by-side.

## REQUIRED

Do not use columns when they make content cramped.

The following should generally remain full width:

- data previews,
- large tables,
- dendrograms,
- validation result tables,
- complex warnings,
- metadata summaries.

---

# 5. Future Job-ID retrieval workflow

## 5.1 Concept

## FUTURE

The long-term workflow should allow processed GenoMiCC datasets to remain in secure institutional storage rather than being permanently stored inside the Streamlit app repository.

The intended concept is:

```text
Institutional storage / Nextcloud
            │
            │
            ▼
Dataset preparation / cleaning process
            │
            ▼
Standardized dataset + manifest
            │
            ▼
Opaque unique Job ID
            │
            ▼
Streamlit portal
            │
            ▼
Retrieve manifest and approved files
```

The Streamlit app should not depend on arbitrary user-supplied storage paths.

A Job ID should resolve to a dataset manifest or registered dataset record.

---

# 6. Job-ID format

## REQUIRED FOR PROTOTYPE

Use a dummy opaque 32-character hexadecimal identifier for the prototype.

Example:

```text
7f83b0940d224d8b991502c6ed73bd52
```

This is a 32-character hexadecimal identifier, not a 32-bit identifier.

The ID must not encode:

- patient information,
- usernames,
- project names,
- filesystem paths,
- credentials,
- sensitive metadata.

---

# 7. Prototype Job-ID mode

## REQUIRED

For the current prototype, clearly state that Job-ID retrieval is not yet connected to external storage.

Example:

```text
Retrieve dataset

Prototype only — external storage retrieval is not yet connected.

[ Generate demo Job ID ]

Job ID:
7f83b0940d224d8b991502c6ed73bd52
```

Do not attach existing example datasets to the fake Job ID merely to simulate retrieval.

The purpose is to demonstrate the planned workflow only.

---

# 8. Future dataset manifest

## FUTURE

A Job ID should eventually resolve to a standardized dataset manifest.

Conceptual example:

```yaml
dataset_id: genomicc_p1_2026_08
project_id: P1
dataset_name: CRC Drug Microbiome Dataset

files:
  sample_metadata:
    path: metadata/sample_metadata.tsv

  clinical_metadata:
    path: metadata/clinical_metadata.tsv

  microbiome:
    path: microbiome/abundance.tsv

  taxonomy:
    path: microbiome/taxonomy.tsv

  metabolomics:
    path: metabolomics/abundance.tsv

  metabolite_annotations:
    path: metabolomics/annotations.tsv
```

The exact storage implementation is flexible.

The important design principle is:

```text
Job ID
  ↓
registered dataset / manifest
  ↓
approved files
```

---

# 9. Manual upload — overall structure

## REQUIRED

Manual upload should follow the same biological/data hierarchy used in Data Explorer.

Do not present unrelated upload widgets in one long list.

Use major sections such as:

```text
Dataset information

Metadata
Microbiome
Metabolomics
Other data
```

The first version should emphasize:

- Metadata
- Microbiome
- Metabolomics

because these are the preliminary GenoMiCC analysis focus.

Additional data types should remain extensible.

---

# 10. Dataset information

## REQUIRED

Collect:

- Dataset name
- Project
- Producing group
- Optional description

Use a compact horizontal layout where practical.

Example:

```text
Dataset name      Project      Producing group
[___________]     [ P1 ▼ ]     [______________]

Description
[____________________________________________]
```

---

# 11. Manual upload sections

## REQUIRED

Use three-column layout where practical:

```text
c1 = Metadata
c2 = Microbiome
c3 = Metabolomics
```

Conceptual layout:

```text
METADATA
- Sample metadata            REQUIRED
- Clinical metadata          OPTIONAL

MICROBIOME
- Abundance table
- Taxonomy / annotations

METABOLOMICS
- Abundance table
- Metabolite annotations
```

Each section should contain only the upload controls relevant to that data type.

---

# 12. Additional data types

## REQUIRED

Provide an extensible control such as:

```text
+ Add data type
```

Possible categories:

- Transcriptomics
- Proteomics
- Epigenomics
- Spatial
- Imaging
- Phenotype / immune
- Drug response
- Mechanistic evidence
- Other

The user should then choose a file role appropriate to the selected category.

Example:

```text
Data type
[ Transcriptomics ▼ ]

File role
[ Expression matrix ▼ ]

[ Upload file ]
```

Do not show all possible future data types as permanent full upload sections.

---

# 13. Accepted processed file formats

## REQUIRED

Support:

- CSV
- TSV
- Parquet

The portal should continue to reject raw-data formats that require upstream processing.

Examples of raw inputs that should not be treated as valid processed portal tables:

- FASTQ
- FQ
- mzML
- mzXML
- vendor `.raw`
- other instrument-native raw files

---

# 14. Upload preview

## REQUIRED

Every uploaded file should immediately receive a compact status/preview card.

Example:

```text
✓ Microbiome abundance

microbiome_abundance.tsv
18 rows × 121 columns

Detected format:
Wide abundance matrix

Possible sample identifier:
sample_id

[ Preview first 10 rows ]
[ Remove file ]
```

Show only the first **10 rows** on this page.

This is sufficient for structure inspection while keeping the page compact.

The full file can later be explored in Data Explorer.

---

# 15. File structure detection

## REQUIRED

Attempt to detect:

- delimiter / format,
- wide vs tidy table,
- possible identifier columns,
- duplicate rows,
- duplicate columns,
- numeric feature columns,
- missing values in required identifiers,
- likely annotation-table structure,
- number of rows and columns.

Automatic detection is a suggestion, not a forced interpretation.

---

# 16. Wide and tidy omics support

## REQUIRED

Support processed abundance/expression tables in either:

### Wide format

```text
sample_id | feature_1 | feature_2 | ... | feature_n
```

### Tidy format

```text
sample_id | feature_id | value
```

Tidy files may be internally pivoted to the standardized wide analysis representation after validation.

Do not silently reshape malformed data.

Show the detected interpretation to the user.

---

# 17. Validation severity levels

## REQUIRED

Use three validation levels.

### Valid

Example:

```text
✓ Microbiome abundance

18 / 18 metadata samples matched.
120 numeric features detected.
```

### Warning

Does not necessarily block registration.

Example:

```text
⚠ Metabolomics abundance

17 of 18 metadata samples were found.

Missing:
S018
```

### Error

Blocks registration.

Example:

```text
✕ Sample metadata

No usable sample identifier could be resolved.
```

Do not use vague generic messages such as "Invalid file" if a more specific explanation can be shown.

---

# 18. Sample metadata

## REQUIRED

Sample metadata is the canonical starting point for cohort construction.

For manual upload, require a sample metadata table.

The table must resolve to:

- one `sample_id` per sample,
- no missing sample IDs,
- no duplicated sample IDs after mapping,
- a project identity, either from `project_id` in the table or from explicit dataset/project input.

Do not require the user's original column to literally be named `sample_id` if an equivalent column can be mapped.

---

# 19. Do not ask for only one "common shared ID"

## REQUIRED

Do not treat all files as if one identifier connects every table.

Different table relationships may require different identifiers.

Examples:

```text
sample_id
   ↓
sample metadata
microbiome abundance
metabolomics abundance
sample-level clinical metadata
```

```text
microbial_feature_id
   ↓
microbiome abundance features
taxonomy
```

```text
metabolite_feature_id
   ↓
metabolomics features
metabolite annotations
```

The page should therefore use a **File connections** workflow instead of a single global "common ID" field.

---

# 20. Automatic column mapping

## REQUIRED

Attempt to detect likely identifiers.

Example:

```text
We detected possible sample identifiers:

Sample metadata      Sample_ID
Microbiome           sample_id
Metabolomics         Sample
```

However, the user must be able to:

- accept a proposed mapping,
- override the detected column,
- exclude a file from the mapping,
- leave a file unconnected,
- remap later.

Automatic detection should propose; the user confirms.

---

# 21. Per-file mapping controls

## REQUIRED

Do not force all uploaded sample-level files to participate in the same sample mapping.

Each file should have an independent control.

Example:

| Use for sample mapping | File | Detected column | Canonical mapping |
|---|---|---|---|
| ✓ | Sample metadata | `Sample_ID` | `sample_id` |
| ✓ | Microbiome | `sample_id` | `sample_id` |
| ☐ | Metabolomics | `Sample` | — |

If the user excludes metabolomics:

- keep the file uploaded,
- keep it previewable,
- keep it structurally validated,
- do not use it in sample-level intersection,
- do not enable analyses that require sample-linked metabolomics.

Excluding a file from mapping is not the same as deleting the file.

---

# 22. Mapping layout

## PREFERRED

For a small number of files, use three columns.

Example:

```text
c1
Sample metadata
Use for sample mapping ✓
Column: Sample_ID
Maps to: sample_id

c2
Microbiome
Use for sample mapping ✓
Column: sample_id
Maps to: sample_id

c3
Metabolomics
Use for sample mapping ☐
Column: Sample
Not connected
```

Then show a compact summary below:

```text
2 of 3 sample-level files connected
18 shared sample IDs detected

[ Confirm mapping ]
```

---

# 23. Column-name normalization

## REQUIRED

Allow differently named source columns to map to the same canonical identifier.

Examples:

```text
SampleID
Sample_ID
sample
sampleid
sample_id
```

may all be mapped to:

```text
sample_id
```

Do not require users to manually edit and re-upload a file solely because their identifier uses a different naming convention.

Preserve the original source column name in provenance/metadata where practical.

---

# 24. Feature-level mapping

## REQUIRED

Support annotation-file linkage separately from sample linkage.

Examples:

```text
Microbiome abundance feature IDs
        ↕
Taxonomy microbial_feature_id
```

```text
Metabolomics abundance feature IDs
        ↕
Metabolite annotation metabolite_feature_id
```

Show feature mapping success explicitly.

Example:

```text
Taxonomy mapping

120 / 120 microbial features matched
```

```text
Metabolite annotations

244 / 250 metabolite features matched
6 unannotated features
```

A missing annotation for some features should normally be a warning, not a blocking error.

---

# 25. Dataset validation summary

## REQUIRED

After upload and mapping, provide a compact validation checkpoint.

Example:

```text
Dataset validation

✓ Sample metadata available
✓ 18 unique sample IDs
✓ Microbiome abundance valid
✓ Metabolomics abundance valid
✓ Taxonomy connected
⚠ 6 metabolite features lack annotations
```

Also show sample overlap:

```text
Metadata        18
Microbiome      18
Metabolomics    17

Shared samples  17
```

The user should understand the analysis-ready sample count before registration.

---

# 26. Dataset Structure reuse

## REQUIRED

After validation, render the same **Dataset Structure** component used in Data Explorer.

Example:

```text
Uploaded dataset
│
├── Metadata
│   ├── Sample metadata
│   └── Clinical metadata
│
├── Microbiome
│   ├── Abundance
│   └── Taxonomy
│
└── Metabolomics
    ├── Abundance
    └── Metabolite annotations
```

Use the same:

- node styling,
- colors,
- dimension labels,
- role classification,
- leaf-card format.

Do not maintain a separate upload-specific schema renderer.

---

# 27. Available Analyses — shared hierarchical tree

## REQUIRED

Run the same capability-detection logic used in Data Explorer.

### IMPORTANT STYLE CHANGE

The **Available Analyses** section must be rendered as a **compact hierarchical tree / dendrogram**, not as a grid of independent cards.

The current card-style presentation must be replaced.

This style change applies to **both**:

- `Upload & Explore`
- `Data Explorer`

Both pages must use the same shared `Available Analyses` renderer/component. Do not maintain a card layout on Data Explorer while using a tree on Upload & Explore.

### Intended hierarchy

Use a short top-to-bottom hierarchy such as:

```text
Available analyses
        │
        ├──────────────┬───────────────┬──────────────┬─────────────────┐
        │              │               │              │                 │
   Microbiome     Metabolomics     Multi-omics   Treatment effects   Mechanistic
        │              │               │              │             investigation
   ┌────┼────┐     ┌───┼────┐          │          ┌───┴────┐           │
   │    │    │     │   │    │          │          │        │           │
 Alpha Beta Comp. PCA Diff. Enrich.  Microbe–   Strain–   Drug      Candidate
                                     metabolite community similarity mechanisms
                                     association response
```

The exact branch count must be dynamic and depend on the uploaded/selected dataset capabilities.

### Parent nodes and color system

Parent nodes should contain only the analysis family name, for example:

- Microbiome
- Metabolomics
- Multi-omics
- Treatment effects
- Mechanistic investigation

**REQUIRED**

Use a clearly different color family for each major analysis branch, matching the visual language used for the Dataset Structure in Data Explorer.

Suggested default mapping:

- **Microbiome** — green
- **Metabolomics** — purple
- **Multi-omics** — teal / cyan
- **Treatment effects** — orange
- **Mechanistic investigation** — muted red / pink
- **Metadata / cohort-related analysis**, if ever shown — blue

The exact hex values may be chosen by the implementation, but they should be restrained, readable, and visually distinct.

Within each branch:

- the parent node uses the strongest version of that branch color,
- child analysis nodes use lighter shades of the same color,
- leaf nodes use the lightest shade,
- connector lines may use a muted version of the same color or a neutral gray.

Do not use one identical white/gray card style for all analysis nodes.

The user should be able to recognize the analysis family visually before reading the text.

This same color system must be used consistently in **both Data Explorer and Upload & Explore**.

### Leaf nodes

Keep leaf nodes deliberately short.

Preferred structure:

```text
Microbe–metabolite
associations

Pearson · Spearman
FDR correction

[small heatmap visual]
```

Another example:

```text
Beta diversity

Bray-Curtis · Jaccard
PCoA

[small ordination visual]
```

Do not use long explanatory sentences inside nodes.

Do not repeatedly write labels such as:

```text
Output: correlation heatmap, association network
```

The mini-visual should communicate the likely output where possible.

### Mini scientific visuals

Use small non-AI conceptual visuals where useful, for example:

- alpha diversity → tiny box/scatter representation,
- beta diversity / PCA → tiny ordination point cloud,
- composition → tiny stacked bars,
- differential metabolites → tiny volcano plot,
- enrichment → tiny enrichment/dot plot,
- microbe–metabolite association → tiny correlation heatmap,
- drug similarity → tiny similarity/network visual,
- candidate mechanisms → tiny network/relationship visual.

These visuals are UI illustrations, not scientific results.

Use programmatically generated SVG/HTML/Plotly visuals or properly licensed scientific icons according to the global visual-resource policy.

### Compactness

The entire Available Analyses hierarchy should be visually compact.

Goals:

- understand available analysis families at a glance,
- minimize scrolling,
- avoid large repeated cards,
- avoid repeating category headings within every analysis item,
- maximize information density without clutter.

Prefer the analysis hierarchy to run **top-to-bottom**, which visually distinguishes it from the Dataset Structure hierarchy.

### Capability-dependent rendering

Only render branches that are supported by the currently selected/uploaded dataset.

Examples:

```text
microbiome + sample metadata
        ↓
Microbiome analyses
```

```text
metabolomics + sample metadata
        ↓
Metabolomics analyses
```

```text
microbiome + metabolomics + shared sample mapping
        ↓
Multi-omics associations
```

Do not show an analysis as available when its required linkage or metadata are missing.

If showing an unavailable analysis is useful for explaining a missing requirement, use a subtle disabled style and a very short reason.

Example:

```text
Microbe–metabolite associations
Unavailable
Metabolomics sample mapping missing
```

Otherwise omit unsupported branches to keep the tree concise.

### Shared component requirement

The tree renderer must be reusable, conceptually for example:

```python
render_available_analyses(dataset_capabilities)
```

The same component, node styling, color system, method labels, and mini-visual logic must be used in Data Explorer and Upload & Explore.

# 28. Metadata summary

## REQUIRED

After linkage/validation, use the same metadata summary logic as Data Explorer.

Show:

- attribute,
- levels or range,
- counts.

Example:

| Attribute | Levels / range | Counts |
|---|---|---|
| treatment | Control, 5-FU | 9 / 9 |
| stage | Baseline, Post-T1 | 8 / 10 |
| sex | Female, Male | 10 / 8 |
| age | 45–78 | — |

Do not dump large lists for:

- unique IDs,
- high-cardinality values,
- timestamps,
- free-text variables.

---

# 29. Clinical metadata for filtering

## REQUIRED

Use the same rules defined for Data Explorer.

Clinical metadata may contribute filter variables only when it can be safely resolved to the sample level.

### Safe sample-level clinical variables

If `clinical_metadata` has a deterministic unique relation to `sample_id`, eligible columns may be merged into the analysis metadata.

### Safe patient-level variables

Patient-level fields may be propagated through:

```text
pat_id → sample_id
```

when the relationship is deterministic.

### Ambiguous clinical-event records

Do not automatically expose clinical variables as filters if joining would:

- duplicate samples,
- create multiple clinical records per sample,
- introduce ambiguous time relationships.

These files may still be previewed.

---

# 30. Sample filtering

## REQUIRED

Use the same filtering component as Data Explorer.

Example:

```text
Filter samples for analysis

Treatment
[ Control ] [ 5-FU ]

Sampling stage
[ Baseline ] [ Post-T1 ]

Sex
[ Female ] [ Male ]
```

Rules:

- multiple variables combine with AND,
- multiple values within one categorical variable combine with OR.

Immediately show:

```text
18 uploaded samples
↓
12 selected samples
```

Provide:

```text
Reset filters
```

---

# 31. Final analysis-ready summary

## REQUIRED

At the bottom, show exactly what will be available to downstream analyses.

Example:

```text
Data ready for analysis

12 samples selected
```

Then:

| Data layer | Selected samples available | Features / attributes |
|---|---:|---:|
| Sample metadata | 12 / 12 | 14 attributes |
| Clinical metadata | 12 / 12 | 28 attributes |
| Microbiome | 12 / 12 | 120 features |
| Metabolomics | 11 / 12 | 250 features |

For multi-omics analyses, explicitly calculate the sample intersection.

Example:

```text
Microbiome × Metabolomics

11 shared samples will be used for multi-omics analysis.
```

Do not silently drop samples.

---

# 32. Registration behavior

## REQUIRED

Only allow dataset registration when blocking validation errors are resolved.

When registration succeeds:

- create the standardized temporary dataset representation,
- store it in session state,
- preserve file-role mapping,
- preserve identifier mapping,
- preserve selected sample IDs,
- preserve active metadata filters,
- expose the dataset to Data Explorer and compatible analysis pages.

---

# 33. Post-registration workflow

## PREFERRED

After successful registration, provide a clear path to Data Explorer.

Example:

```text
✓ Dataset registered successfully

[ Open in Data Explorer ]
```

Do not require the user to rebuild:

- dataset selection,
- sample mappings,
- metadata filters,
- sample cohort.

The analysis-ready state should persist.

---

# 34. Shared internal dataset model

## REQUIRED

Both ingestion routes must converge to the same internal representation.

Conceptually:

```text
Manual upload
      │
      ├─────────────┐
      │             │
      │        Future Job ID
      │             │
      └──────┬──────┘
             ▼
      File-role mapping
             ▼
         Validation
             ▼
    Standard dataset model
             ▼
   Dataset Structure
             ▼
  Available Analyses
             ▼
    Metadata summary
             ▼
      Sample filter
             ▼
  selected_sample_ids
             ▼
 Analysis-ready dataset
```

Downstream pages should not care whether the dataset originated from:

- repository example data,
- manual upload,
- future institutional storage retrieval.

They should consume the same standardized interface.

---

# 35. Shared components

## REQUIRED

Reuse shared components between Data Explorer and Upload & Explore.

Potential helpers/components:

```text
dataset_structure()
analysis_capabilities()
file_preview()
resolve_analysis_metadata()
metadata_summary()
sample_filter()
selected_data_summary()
```

Also consider shared ingestion helpers such as:

```text
detect_file_role()
detect_identifier_columns()
validate_sample_mapping()
validate_feature_mapping()
normalize_uploaded_table()
build_dataset_manifest()
```

Do not duplicate the same logic separately across pages.

---

# 36. Session state

## REQUIRED

Persist important workflow state in `st.session_state`.

Conceptually:

```python
st.session_state["upload_dataset_info"]
st.session_state["uploaded_files"]
st.session_state["file_role_mapping"]
st.session_state["identifier_mapping"]
st.session_state["selected_sample_ids"]
st.session_state["active_sample_filters"]
st.session_state["registered_temporary_datasets"]
```

The exact keys are flexible.

The behavior is not.

---

# 37. Streamlit execution/performance rules

## REQUIRED

Avoid unnecessary full-page reruns.

Use modern Streamlit execution features where they materially improve the workflow.

### `st.fragment`

Use for independently interactive parts such as:

- file preview selectors,
- mapping controls,
- sample-filter controls,
- compact analysis parameter panels,
- independent validation summaries.

A change in one small control should not repeatedly reload all uploaded files and recompute the whole page.

### `st.form`

Use when multiple related controls should be confirmed together.

Examples:

- dataset metadata submission,
- column mapping confirmation,
- group of validation/mapping options.

### `st.cache_data`

Use for deterministic reusable data operations such as:

- parsing uploaded tables after file content is fixed,
- table summaries,
- metadata level summaries,
- sample intersections,
- capability detection,
- static validation computations.

Do not misuse caching when state-dependent data must be recomputed.

### `st.cache_resource`

Reserve for long-lived shared resources such as:

- future Nextcloud/API client,
- database connection,
- persistent service clients,
- large reusable models/resources.

Do not use it merely to store DataFrames.

### `st.session_state`

Use for workflow state and selections that must persist across reruns/pages.

### `st.rerun`

Avoid unnecessary explicit reruns.

Use only when there is a clear state-transition reason.

---

# 38. Minimize user interaction

## REQUIRED

The user should not have to click through multiple screens simply to learn whether their data are valid.

Where possible, automatically show:

- detected file type,
- dimensions,
- possible identifier,
- validation status,
- overlap counts,
- available analyses,
- selected sample counts.

Use clicks only when a user decision is genuinely required.

Examples of genuine decisions:

- confirming a mapping,
- excluding a file from linkage,
- choosing a different identifier,
- selecting metadata filters,
- registering the dataset.

---

# 39. Visual-resource rules

## REQUIRED

Use the same visual-resource policy as Data Explorer.

Do not use AI-generated:

- scientific figures,
- icons,
- illustrations.

Prefer:

1. programmatically generated mini-visuals,
2. openly licensed scientific SVG/icon sources,
3. openly licensed generic icon sources.

Record third-party asset attribution centrally.

---

# 40. Blocking vs non-blocking validation examples

## Blocking errors

Examples:

- no sample metadata,
- no resolvable sample identifier,
- duplicated canonical sample IDs,
- malformed processed table,
- no numeric features in a declared abundance matrix,
- impossible required mapping.

## Non-blocking warnings

Examples:

- partial sample overlap,
- missing taxonomy annotations,
- missing metabolite annotations,
- some samples absent from one omics layer,
- optional clinical metadata missing,
- an uploaded file intentionally excluded from linkage.

---

# 41. What Codex must not do

## REQUIRED

Do not:

- reintroduce an example-data mode,
- hard-code only amplicon/WGS/metabolomics/proteomics upload slots,
- assume all files use `sample_id` literally,
- force all uploaded files into the same sample mapping,
- delete files simply because the user excludes them from mapping,
- assume all tables share one identifier type,
- silently drop unmatched samples,
- expose ambiguous clinical event records as sample filters,
- duplicate Dataset Structure rendering,
- duplicate Available Analyses logic,
- duplicate sample filtering logic,
- rerun expensive parsing/validation on every minor widget interaction,
- use AI-generated scientific imagery.

---

# 42. Final intended page flow

```text
Upload & Explore

┌───────────────────────────────┐
│ Manual upload                 │
└───────────────────────────────┘
              OR
┌───────────────────────────────┐
│ Retrieve by Job ID            │
└───────────────────────────────┘

              ↓

Dataset information

              ↓

Upload by data type
Metadata | Microbiome | Metabolomics | Other

              ↓

10-row file previews + automatic detection

              ↓

File connections
sample mapping + feature mapping
user can accept / override / exclude

              ↓

Validation summary

              ↓

Dataset Structure

              ↓

Available Analyses

              ↓

Metadata summary

              ↓

Sample filtering

              ↓

Data ready for analysis

              ↓

Register dataset

              ↓

Open in Data Explorer / downstream analysis
```

---

# 43. Required cross-page update to Data Explorer

## REQUIRED

When implementing this Upload & Explore specification, also update the existing **Data Explorer** page so that the shared visual components remain consistent.

This is not optional cleanup; it is part of the implementation scope.

### Data Explorer — Available Analyses

Replace any existing card/grid layout such as:

```text
Alpha diversity
Beta diversity
Taxonomic composition
Global structure
Differential metabolites
Class enrichment
...
```

shown as independent rectangular cards.

Instead, Data Explorer must use the same shared compact hierarchical tree/dendrogram defined in this specification.

Conceptually:

```text
Available analyses
        │
        ├──────────────┬───────────────┬──────────────┬─────────────────┐
        │              │               │              │                 │
   Microbiome     Metabolomics     Multi-omics   Treatment effects   Mechanistic
        │              │               │              │             investigation
        ▼              ▼               ▼              ▼                 ▼
      leaves         leaves          leaves          leaves            leaves
```

### Required branch colors

Use distinct analysis-family colors consistently across the tree:

```text
Microbiome               → green
Metabolomics              → purple
Multi-omics               → teal / cyan
Treatment effects         → orange
Mechanistic investigation → muted red / pink
```

Children inherit progressively lighter shades of the parent branch.

Example:

```text
Metabolomics                    dark / medium purple
    │
    ├── Global structure        lighter purple
    ├── Differential metabolites
    └── Class enrichment        lightest purple
```

Likewise:

```text
Microbiome                     green
    │
    ├── Alpha diversity        lighter green
    ├── Beta diversity
    └── Composition            lightest green
```

Do not give every node the same border/background color.

### Shared implementation

Prefer one reusable component, conceptually:

```python
render_available_analyses(dataset_capabilities)
```

Both pages must call the same renderer.

The following should therefore remain identical across both pages:

- hierarchy,
- parent/child node styling,
- color families,
- capability rules,
- method labels,
- mini-visual conventions,
- unsupported-analysis behavior.

### Data Explorer — existing Dataset Structure

Do **not** remove the Dataset Structure color system.

The intended visual distinction is:

```text
Dataset Structure
    → different colors by DATA TYPE

Available Analyses
    → different colors by ANALYSIS FAMILY
```

The two trees may use related color families where that improves consistency.

For example:

```text
Metabolomics data       purple
Metabolomics analyses   purple family

Microbiome data         green
Microbiome analyses     green family
```

This creates a consistent visual grammar across the portal.

### Data Explorer — other approved requirements remain

Do not undo the previously approved Data Explorer redesign.

Retain:

- Project → Dataset selection,
- compact summary metrics,
- `About this dataset` inside a collapsed `st.expander` with `st.info`,
- `Common identifiers` inside a collapsed `st.expander`,
- colored Dataset Structure hierarchy,
- file inspection for every dataset file,
- metadata summary,
- metadata-driven sample filters,
- selected sample count,
- final analysis-ready data summary,
- multi-omics shared-sample intersection,
- `References & visual resources` expander,
- cohort persistence through `st.session_state`.

The Upload & Explore page should converge to the same analysis-ready dataset/cohort representation used by Data Explorer.

---

# 44. Future extensions

## FUTURE

Do not fully implement these yet unless explicitly requested:

- real Nextcloud/WebDAV retrieval,
- authentication/authorization integration,
- persistent Job-ID registry,
- server-side manifest storage,
- dataset versioning,
- scheduled data refresh,
- user/project permissions,
- audit logging,
- automatic provenance history,
- incremental longitudinal data updates,
- direct folder synchronization,
- multi-project dataset retrieval,
- production secrets management.

The current implementation should prepare the architecture for these without pretending they are already available.
