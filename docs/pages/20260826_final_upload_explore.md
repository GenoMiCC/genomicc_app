# Upload & Explore Page Context

**Status:** Active page context  
**File:** `pages/2_Upload_And_Explore.py`

## Purpose

Upload & Explore is the ingestion, validation, linkage, standardization, and temporary-workspace page for user-provided **processed** datasets.

It supports:

1. **Manual upload**
2. **Prototype retrieval by Job ID**

Both routes should ultimately converge to the same standardized internal dataset representation used by Data Explorer and downstream analysis pages.

The page is not a second example-data page and must not reintroduce preloaded example-data population.

The current page should remain compact and focus on:

```text
Data source
Dataset information
Upload by data type
File Preview
File Connections
Dataset Validation
Dataset structure
Available analyses
Metadata overview
```

The latest design removes **Filter samples for analysis** and **Register dataset** from Upload & Explore.

---

## 1. Page role and design principles

The page should provide maximum useful information with minimal scrolling, clicks, visual repetition, and unnecessary reruns.

Prefer:

- compact horizontal controls;
- tabs;
- two- or three-column layouts where readable;
- one primary validation message;
- expanders for secondary validation detail;
- automatic structural detection with explicit user confirmation where semantics matter;
- persistent session-scoped upload state.

Avoid:

- large introductory cards;
- repeated headings;
- stacked success banners;
- duplicate overlap/sample summaries;
- repeated information already communicated by tab labels;
- globally shared caches as the owner of uploaded user data.

Do not use columns where they make large tables, previews, warnings, or complex visualizations cramped.

Keep:

```python
use_container_width=True
```

Do not use:

```python
width="stretch"
```

or other string-valued width settings for `st.dataframe` and similar components.

---

## 2. Data source selector

Replace the older two large source cards with one compact selector:

```python
source_mode = st.radio(
    "Data source",
    ["Manual upload", "Retrieve by Job ID"],
    horizontal=True,
)
```

Behavior:

```text
Manual upload
→ show manual ingestion workflow

Retrieve by Job ID
→ show prototype Job-ID workflow
```

Do not display both ingestion workflows simultaneously.

### 2.1 Remove example-data workflow

Do not offer:

- use preloaded example data;
- auto-fill with synthetic example files;
- download example processed files from this page;
- populate the upload page with an existing demonstration dataset.

Registered example datasets remain discoverable through Data Explorer.

---

## 3. Prototype Job-ID workflow

Job-ID retrieval remains a prototype and is not connected to external storage.

Clearly state this.

Use an opaque 32-character hexadecimal demo identifier, for example:

```text
7f83b0940d224d8b991502c6ed73bd52
```

The identifier must not encode:

- patient information;
- usernames;
- project names;
- filesystem paths;
- credentials;
- sensitive metadata.

Do not attach an existing example dataset to a fake Job ID merely to simulate successful retrieval.

### Future architecture

The intended future model is:

```text
Institutional storage / Nextcloud
        ↓
standardized dataset + manifest
        ↓
opaque Job ID
        ↓
portal retrieval
```

Conceptually:

```text
Job ID
  ↓
registered dataset / manifest
  ↓
approved processed files
```

Real Nextcloud/WebDAV retrieval, authentication, persistent registries, permissions, audit logging, and production storage are future work and should not be presented as currently implemented.

---

## 4. Dataset information

For manual upload, collect:

- Dataset name
- Project
- Producing group
- Optional description

Use a compact horizontal layout where practical.

Do not hard-code P1.

---

## 5. Manual upload hierarchy

Organize upload controls according to the biological/data hierarchy.

Primary sections:

```text
Metadata
Microbiome
Metabolomics
```

Typical roles:

```text
Metadata
- Sample metadata
- Clinical metadata

Microbiome
- Abundance table
- Taxonomy / annotations

Metabolomics
- Abundance table
- Metabolite annotations
```

Keep the interface extensible through:

```text
+ Add data type
```

Possible additional categories may include:

- Transcriptomics
- Proteomics
- Epigenomics
- Spatial
- Imaging
- Phenotype / immune
- Drug response
- Mechanistic evidence
- Microbe–metabolite experiment
- Other

Do not show every possible future modality as a permanent upload section.

---

## 6. Accepted processed file formats

Support the processed formats already supported by the upload infrastructure:

- CSV
- TSV
- Parquet

Excel may be accepted for a specialized workflow only if Excel is already supported consistently by the app's ingestion infrastructure. Do not introduce a separate inconsistent loader solely for one data type.

Do not treat raw upstream data as valid processed portal inputs.

Examples include:

```text
FASTQ
FQ
mzML
mzXML
vendor .raw
instrument-native raw files
```

---

## 7. File parsing and structural detection

For uploaded tables, attempt deterministic structural detection including:

- delimiter / file format;
- dimensions;
- wide vs tidy/long structure where relevant;
- possible identifier columns;
- duplicate rows;
- duplicate columns;
- numeric feature columns;
- missing required identifiers;
- likely annotation-table structure.

Automatic structural detection is a suggestion rather than a forced semantic interpretation.

Do not use AI for format detection or semantic-column detection.

For general omics abundance/expression data, support both:

### Wide

```text
sample_id | feature_1 | feature_2 | ... | feature_n
```

### Tidy

```text
sample_id | feature_id | value
```

Tidy tables may be converted internally to the standardized wide analysis representation after validation.

Do not silently reshape malformed data.

---

## 8. File Preview

Keep File Preview in compact tabs.

Do not repeat the file role inside the tab body when the tab label already communicates it.

Example:

```text
Tab: Sample Metadata

sample_metadata.tsv · Dimension (298, 54)

Detected: metadata table · Identifier: sample_id

▸ Preview first 10 rows
```

Each tab should show only the useful essentials:

- filename;
- compact dimensions;
- detected structure/format;
- detected identifier;
- first-10-row preview control.

Where readable, keep detected format and identifier on one line.

Do not stack every property as a separate full-width row.

Show only the first **10 rows** on this page.

For specialized canonicalization workflows, the original table and standardized representation may both be previewed where useful.

---

## 9. Identifier and file connections

Do not ask for one global “common shared ID.”

Different table relationships may use different identifiers.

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
metabolomics abundance features
metabolite annotations
```

Use a **File Connections** workflow.

### 9.1 Automatic identifier suggestions

Attempt to detect likely identifier columns.

The user must be able to:

- accept the proposed mapping;
- override the detected column;
- include/exclude an individual file from mapping;
- leave a file unconnected;
- remap later.

Automatic detection proposes; the user confirms.

### 9.2 Compact mapping layout

Keep mapping controls compact.

Preferred row:

```text
Sample metadata     [✓ Use]     [sample_id ▼]
Microbiome          [✓ Use]     [sample_id ▼]
Metabolomics        [ ] Use     [Sample ▼]
```

A practical layout may use:

```python
c1, c2, c3 = st.columns([2, 1, 2])
```

Do not show redundant normalization text when the source and canonical identifiers are identical.

Only show a note when a real rename occurs:

```text
Sample_ID → sample_id
```

Below mappings, show one compact summary such as:

```text
2/2 mapped · 298 shared samples
```

Excluding a file from mapping does not delete it. It remains uploaded, previewable, and structurally validated.

### 9.3 Canonical sample identifier

Allow differently named source columns such as:

```text
SampleID
Sample_ID
sample
sampleid
sample_id
```

to map to:

```text
sample_id
```

Preserve original source-column names in provenance/metadata where practical.

### 9.4 Feature-level connections

Support feature annotation linkage separately from sample linkage.

Examples:

```text
Microbiome features ↔ Taxonomy
Metabolomics features ↔ Metabolite annotations
```

Show matched/unmatched counts.

Partial annotation coverage should normally be a warning rather than a blocking error.

---

## 10. Dataset Validation

Use three logical validation levels:

### Valid

Dataset/table can be used for its supported purpose.

### Warning

Non-blocking limitation such as partial overlap or missing optional annotations.

### Error

Blocking problem such as no resolvable required identifier, duplicate canonical IDs, malformed abundance data, or impossible required mapping.

Blocking errors must remain immediately visible.

### 10.1 One primary status message

Do not stack multiple success/warning banners.

Prefer one primary summary, for example:

```text
✓ Dataset valid for analysis: 298 connected samples and 695 microbiome features.
Taxonomy is not supplied, so taxonomy-level analyses will be unavailable.
```

If there are multiple non-blocking limitations:

```text
✓ Dataset valid for analysis with 2 limitations
```

Put secondary detail in:

```python
with st.expander("View validation details"):
    ...
```

### 10.2 Remove standalone Sample Overlap table

Do not show a separate:

```text
Sample Overlap
```

table with file/input/connected/excluded columns.

Communicate useful connection counts compactly through File Connections, validation summaries, and relevant dataset-specific summaries.

---

## 11. Dataset structure

After validation, render the same shared **Dataset structure** component used by Data Explorer.

It should dynamically reflect the uploaded files and their roles.

Use the same:

- node styling;
- data-type colors;
- dimension labels;
- role classification;
- leaf-card format.

Do not maintain a separate upload-specific dataset-structure renderer.

---

## 12. Available analyses

Use the same shared **Available analyses** renderer as Data Explorer.

The analysis display should be a compact hierarchical tree/dendrogram rather than independent cards.

Only show branches supported by the current uploaded dataset and valid linkages.

Typical analysis-family colors:

```text
Microbiome               → green
Metabolomics              → purple
Multi-omics               → teal / cyan
Treatment effects         → orange
Mechanistic investigation → muted red / pink
```

Children use progressively lighter shades of their parent family.

Keep leaf nodes short and compact.

Use small programmatically generated scientific UI illustrations where useful. These are conceptual output previews, not scientific results.

Do not use AI-generated scientific imagery.

Both Data Explorer and Upload & Explore should call the same reusable renderer and use identical:

- hierarchy;
- node styling;
- branch colors;
- capability rules;
- method labels;
- mini-visual conventions.

---

## 13. Metadata overview

Remove the raw metadata summary table from Upload & Explore.

Move detailed/reference metadata-summary information to **Help & Data Guide**.

Replace it with a compact visual overview aligned with the current Data Explorer Metadata overview.

Do not provide per-variable Plot type dropdowns. The newer specification supersedes that older interaction model.

### 13.1 Layout

Automatically render multiple metadata visualizations at once.

Prefer approximately:

```text
3 charts per row
```

for Upload & Explore where practical.

Keep charts compact.

Do not require the user to select one metadata variable at a time.

### 13.2 Field selection

Use the same meaningful-field detection principles as Data Explorer:

- skip technical identifiers;
- skip near-unique ID-like fields;
- skip empty/constant fields;
- skip extremely high-cardinality/free-text fields where a mini-chart would be uninformative.

### 13.3 Categorical metadata

Align behavior with Data Explorer:

```text
2–5 categories → donut chart
6+ categories → horizontal bar chart
```

Represent missing categorical observations explicitly as `Missing`.

### 13.4 Numeric metadata

Align behavior with the latest Data Explorer rules:

```text
Sparse continuous measurement
    → horizontal strip/dot plot

Well-populated continuous measurement
    → horizontal box plot + individual points

Genuinely discrete/count-like numeric variable
    → compact count bar chart
```

Do not choose exact-value count bars solely because a continuous field has few unique observations.

Do not use line plots for generic numeric metadata.

A temporal line/count-over-time visualization is appropriate only when the variable is genuinely temporal and an ordered/time axis is scientifically meaningful.

### 13.5 Formatting and units

Use the same display conventions as Data Explorer:

- maximum two decimal places for displayed numeric values;
- counts remain integers;
- missing numeric values are never converted to zero;
- display reliable units where available;
- never guess scientific units;
- underlying numeric precision remains unchanged.

### 13.6 Clinical metadata

Clinical metadata may be summarized when available, but ambiguous clinical-event records must not be silently treated as deterministic sample-level metadata.

The overview is descriptive and should not add inferential statistics.

---

## 14. Remove sample filtering from Upload & Explore

Remove the entire:

```text
Filter samples for analysis
```

section.

This latest requirement supersedes the earlier Upload & Explore specifications that described a two-column filtering interface.

Therefore remove:

- filter-by controls;
- dynamic metadata filters;
- reset-filter button;
- selected-cohort feedback card tied to Upload-page filtering.

Do not preserve obsolete Upload-page filter state solely for backward compatibility.

Downstream analysis pages may manage their own scientifically appropriate subsetting.

---

## 15. Remove Register dataset from Upload & Explore

Remove the explicit:

```text
Register dataset
```

workflow from the page.

This latest requirement supersedes the older specification that required a final registration button and “Open in Data Explorer” step.

Do not require the user to confirm the same valid uploaded workspace through an additional registration action.

The upload workspace should instead persist in session state and be available to the rest of the app through the standardized temporary-dataset/session model.

Preserve any internal normalization/temporary-dataset logic still required by downstream pages, but do not expose a redundant Register dataset UI.

---

## 16. Session-scoped upload persistence

Uploaded data must survive normal Streamlit page navigation during the active session.

Expected behavior:

```text
Upload & Explore
→ upload files
→ navigate elsewhere
→ return to Upload & Explore
→ uploaded workspace remains present
```

Persist at minimum the equivalent of:

```python
st.session_state["upload_workspace"] = {
    "files": ...,
    "filenames": ...,
    "file_roles": ...,
    "identifier_mapping": ...,
    "dataset_info": ...,
}
```

Also preserve standardized/canonicalized representations and validation/mapping state where required.

Do not rely only on transient `st.file_uploader` return values or page-local variables.

### Session scope

Keep the workspace through:

- multipage navigation;
- normal widget reruns;
- returning to Upload & Explore.

Clear it when:

- the user explicitly clears the uploaded dataset; or
- the Streamlit session ends/disconnects.

Persistence across future logins or disconnected sessions is not required yet.

### Caching

Use `st.session_state` as the owner of per-session uploaded data.

`st.cache_data` may be used for deterministic transformations, but must not replace per-session ownership.

`st.cache_resource` is for long-lived shared resources such as future service clients, not DataFrames.

---

## 17. Clear uploaded dataset

Add:

```text
Clear uploaded dataset
```

near the bottom of the left sidebar.

Only show/enable it when an uploaded workspace exists.

It should clear only upload-derived temporary state, including the applicable equivalents of:

```text
upload_workspace
uploaded_files
file_role_mapping
identifier_mapping
temporary upload registration/canonicalized data
upload-specific widget state
```

Remove any corresponding session-scoped temporary dataset entry when appropriate.

Do not delete:

- repository example datasets;
- unrelated user/session settings;
- unrelated application state.

Use the minimum rerun/state transition necessary.

### Confirmation

Prefer a lightweight confirmation dialog:

```text
Clear the current uploaded dataset and its mappings?
[Cancel] [Clear]
```

Do not add a permanent confirmation checkbox.

---

# Specialized microbe–metabolite experiment support

## 18. Add Microbe–metabolite experiment

Under:

```text
+ Add data type
```

add:

```text
Microbe–metabolite experiment
```

Do not add it as a fourth permanent top-level upload card.

The specialized workflow supports:

- one microbe–metabolite measurement table;
- optional strain/sample metadata.

The measurement table may be uploaded in:

- long format;
- wide format.

Both must converge to one canonical **long-format** representation.

Do not implement the full Metabolite–Microbe Explorer page as part of this upload specification.

---

## 19. Microbe–metabolite structural detection

Use deterministic structural heuristics only.

The app may infer:

```text
likely long format
```

or:

```text
likely wide format
```

but must not claim to understand semantic column roles without user confirmation.

Allow the user to override the detected structure.

Near the mapping controls, provide concise guidance such as:

> Unsure which columns to select? See **Help & Data Guide** for examples.

---

## 20. Microbe–metabolite semantic mapping

After structural detection, require the user to confirm semantic mappings.

Use compact `st.columns()` layouts.

### 20.1 Long format

Required mappings:

- Metabolite / compound column
- Measurement value column
- Strain / species column
- Connection ID

Optional mappings:

- Replicate
- Sample / filename

Preferred layout:

```text
Row 1:
Metabolite | Measurement value | Strain/species

Row 2:
Connection ID | Replicate (optional) | Sample/file (optional)
```

### 20.2 Wide format

Ask the user to identify:

- strain/species column;
- connection column;
- replicate column — optional;
- sample/file column — optional;
- metabolite measurement columns.

After confirmation, reshape/melt the table internally to the canonical long format.

Do not require users to reshape it manually.

---

## 21. Rule-based column suggestions

Suggestions may use case-insensitive column-name matching.

Suggested candidate rules:

| Semantic role | Candidate keywords |
|---|---|
| Metabolite / compound | `metabolite`, `compound`, `feature` |
| Metabolite measurement | `concentration`, `intensity`, `value` |
| Microbial abundance | `abundance` |
| Species / strain | `species`, `strain`, `organism`, `taxon` |
| Replicate | `rep`, `replicate` |
| Sample / filename | `sample`, `filename`, `file` |
| Connection ID | `sample_id`, `index_column`, `index`, `id` |

Important behavior:

- `concentration`, `intensity`, and `value` are candidates for metabolite measurement;
- `abundance` should primarily be considered a microbial-abundance candidate rather than automatically interpreted as metabolite concentration;
- `species` should be a strong strain/species candidate;
- suggestions are never silently accepted;
- users can always change the proposed mapping;
- do not hard-code example test-file column names.

---

## 22. Canonical microbe–metabolite representation

Normalize long and wide uploads to fields equivalent to:

```text
metabolite
measurement_value
species_or_strain
connection_id
replicate
sample_name
```

Preserve original uploaded data and source column names where appropriate.

Downstream components should use the standardized representation.

Do not assume microbial abundance exists.

This dataset represents:

```text
metabolite concentration/intensity measured across microbial strains/species
```

It is not automatically a microbial-abundance correlation table.

---

## 23. Microbe–metabolite File Preview

Integrate this data type into the normal File Preview workflow.

Show:

- uploaded filename;
- original dimensions;
- detected long/wide structure;
- confirmed mappings;
- original-table preview;
- canonical long-form preview where useful.

For wide uploads, explicitly indicate that the canonical representation was reshaped internally.

---

## 24. Microbe–metabolite File Connections

Allow optional metadata to connect through a user-selected connector column.

Conceptually:

```text
Microbe–metabolite table
connection_id
        ↕
20 / 20 strains matched
        ↕
Strain metadata
connection_id
```

Primary connection information:

- file;
- selected connection column;
- matched count;
- unmatched count.

Move secondary technical detail into an expander if needed.

Metadata is optional.

The measurement table alone is sufficient for strain–metabolite exploration.

---

## 25. Microbe–metabolite validation

Use a compact primary summary such as:

```text
✓ Ready for exploration
20 strains · 10 metabolites · 40 replicate samples
20 / 20 strains connected to metadata
```

Validation details should include where applicable:

- number of unique metabolites;
- number of unique strains/species;
- replicate count;
- missing measurement values;
- non-numeric measurement values;
- duplicate measurements;
- unmatched metadata IDs;
- unexpected duplicate connection IDs;
- rows rejected or removed during reshaping.

If metadata is absent, this is not an error.

Use wording such as:

```text
Metadata not supplied. Strain–metabolite exploration remains available.
```

---

## 26. Dataset structure and analysis capability for microbe–metabolite data

When a valid microbe–metabolite dataset exists:

- include it in Dataset structure;
- expose **Metabolite–Microbe Explorer** as an available/planned analysis destination.

Do not implement the full explorer here.

Capability detection must not incorrectly require a conventional microbial-abundance table for this specialized experiment.

---

## 27. Help & Data Guide updates

Move detailed technical/reference information out of Upload & Explore where possible.

Help should include:

- detailed metadata-reference tables;
- automatic metadata visualization rules;
- microbe–metabolite data format guidance;
- long vs wide examples;
- semantic mapping guidance;
- rule-based column-suggestion rules.

### Long-format example

```text
metabolite   species       replicate   concentration_uM
Acetate      E. coli       Rep1        21.4
Acetate      B. fragilis   Rep1         8.7
Butyrate     E. coli       Rep1         3.2
```

Explain:

> In long format, each row represents one metabolite measurement for one strain/sample.

### Wide-format example

```text
species          replicate   Acetate   Butyrate   Lactate
E. coli          Rep1          21.4        3.2      12.8
B. fragilis      Rep1           8.7       10.6       4.1
A. muciniphila   Rep1           5.3        1.4       7.2
```

Explain:

> In wide format, metabolites are stored in separate columns. The app converts this internally to long format after the user confirms the mapping.

Keep the Upload page concise and direct users to Help instead of reproducing long explanations.

---

## 28. Shared internal model

All ingestion routes should converge to the same application-facing dataset model.

Conceptually:

```text
Manual upload
        │
        ├─────────────┐
        │             │
        │       Future Job ID
        │             │
        └──────┬──────┘
               ▼
        File-role mapping
               ▼
          Validation
               ▼
     Standard dataset model
               ▼
       Dataset structure
               ▼
      Available analyses
               ▼
       Metadata overview
```

Downstream pages should not need different interfaces depending on whether data originated from:

- repository datasets;
- manual upload;
- future institutional retrieval.

For microbe–metabolite measurements, long and wide input must likewise converge to one canonical representation.

---

## 29. Shared components

Reuse components between Data Explorer and Upload & Explore where practical.

Examples:

```text
dataset_structure()
render_available_analyses()
file_preview()
metadata visual overview helpers
detect_table_structure()
identifier detection/mapping helpers
validation helpers
```

Possible ingestion helpers include:

```text
detect_file_role()
detect_identifier_columns()
validate_sample_mapping()
validate_feature_mapping()
normalize_uploaded_table()
build_dataset_manifest()
```

Do not duplicate equivalent logic across pages.

Avoid a large unrelated refactor.

---

## 30. Streamlit execution/performance

Use modern Streamlit execution features where they materially improve the workflow.

### `st.fragment`

Appropriate for independently interactive sections such as:

- file-preview controls;
- mapping controls;
- validation details.

### `st.form`

Use when several related choices should be confirmed together, such as semantic mappings.

### `st.cache_data`

May be used for deterministic operations such as:

- parsing fixed uploaded content;
- structural summaries;
- sample/feature intersections;
- capability detection;
- static validation calculations.

Do not use global caching as the primary persistence/ownership mechanism for uploaded user datasets.

### `st.cache_resource`

Reserve for future service clients or other genuinely shared long-lived resources.

### `st.session_state`

Use for workflow state that must persist across reruns and pages.

### `st.rerun`

Avoid unnecessary explicit reruns. Use only for clear state transitions such as confirmed clearing.

---

## 31. Validation and acceptance criteria

### General upload workflow

Confirm:

1. Manual upload and prototype Job-ID modes are selected through one compact source selector.
2. Example-data population is absent.
3. Manual uploads accept the supported processed formats.
4. File previews are compact and tabbed.
5. Previews show only the first 10 rows.
6. Identifier detection proposes mappings without forcing them.
7. Per-file mapping can be accepted, overridden, or excluded.
8. Feature annotation mappings remain separate from sample mappings.
9. Validation uses one primary summary plus expandable secondary detail.
10. Blocking errors remain immediately visible.
11. The standalone Sample Overlap table is absent.
12. Dataset structure uses the shared renderer.
13. Available analyses uses the shared hierarchical renderer.
14. Metadata summary is visual rather than a raw table.
15. Metadata visualizations align with Data Explorer.
16. **Filter samples for analysis is absent.**
17. **Register dataset is absent.**
18. Uploaded workspace survives page navigation and normal reruns.
19. Clear uploaded dataset removes only upload-derived session state.
20. Existing Microbiome and Metabolomics upload behavior remains functional.

### Microbe–metabolite workflow

Confirm:

1. **Microbe–metabolite experiment** is available under Add data type.
2. Long-format input can be detected, mapped, canonicalized, and validated.
3. Wide-format input can be detected, mapped, reshaped, canonicalized, and validated.
4. Format detection can be overridden.
5. Semantic mappings require user confirmation.
6. Rule-based suggestions use deterministic keyword matching rather than AI.
7. Metadata is optional.
8. Optional metadata can be connected through a user-selected connector.
9. Matched and unmatched counts are shown.
10. File Preview can show original and canonicalized data.
11. Validation reports strain/metabolite/replicate information.
12. Missing metadata does not block exploration.
13. Dataset structure recognizes the specialized experiment.
14. Available analyses exposes Metabolite–Microbe Explorer as appropriate.
15. Long and wide versions of the same experiment produce equivalent canonical long-form data.

### Test data

Where available, verify using:

```text
microbe_metabolite_long_example.xlsx
microbe_metabolite_wide_example.xlsx
strain_metadata_example.xlsx
```

Expected conceptual test dataset:

```text
20 strains
10 metabolites
2 replicates per strain
```

The two measurement-table layouts should resolve to equivalent canonical data.

---

## 32. Final expected page flow

```text
Upload & Explore

Data source
[ Manual upload ] [ Retrieve by Job ID ]

        ↓

Dataset information

        ↓

Upload by data type
Metadata | Microbiome | Metabolomics | + Add data type

        ↓

File Preview
compact tabs · 10 rows · automatic structural detection

        ↓

File Connections
identifier / semantic mappings
accept · override · exclude

        ↓

Dataset Validation
one primary status
secondary details in expander

        ↓

Dataset structure

        ↓

Available analyses

        ↓

Metadata overview
```

For a microbe–metabolite experiment, format detection, semantic mapping, and canonicalization occur within the upload/connection workflow before validation.

There should be no Upload-page sample-filtering section and no explicit Register dataset button.

The uploaded standardized workspace remains temporary, session-scoped, persistent across page navigation, and removable through **Clear uploaded dataset**.
