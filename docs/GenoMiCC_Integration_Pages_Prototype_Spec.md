# GenoMiCC Integration Pages — Prototype Specification

## Purpose

Add two new integration pages to the GenoMiCC Streamlit app:

1. **Cross-Data Repository**
2. **Patient-Specific Integration**

These pages must work with:

- the example datasets already available in the repository across different GenoMiCC projects;
- datasets added later through the existing upload workflow;
- any supported omics type, as long as the uploaded dataset is assigned to a project and contains the identifiers/metadata needed for the relevant integration view.

The implementation must be **data-driven**. Do not hard-code specific projects, omics types, metadata columns, metabolites, genes, microbes, patients, sample IDs, conditions, or units.

The new pages are integration views. Existing single-omics analysis pages remain responsible for detailed microbiome-, metabolomics-, transcriptomics-, proteomics-, etc. analyses.

---

# 1. Shared Integration Requirements

## 1.1 Dynamic dataset discovery

Both pages must use the same dataset catalogue / data registration system already used elsewhere in the app.

At runtime, discover:

- project ID;
- dataset name;
- data type / omics type;
- dataset role;
- sample identifier;
- patient identifier, when available;
- feature identifier / feature name, when available;
- measurement column, when applicable;
- measurement unit, when available;
- linked sample metadata;
- linked clinical metadata;
- timepoint / sampling information, when available.

This must include both:

- repository example datasets;
- datasets added during the current Streamlit session through Upload & Explore.

No integration page should depend on a fixed list such as `P1`, `P2`, `P3`, etc.

---

## 1.2 Uploaded datasets must become immediately available

When a user uploads and registers a new dataset under a project, the integration pages should use it without requiring code changes.

Example:

- user uploads a metabolomics table;
- assigns it to Project P4;
- maps Sample ID and metabolite / measurement columns;
- connects it to sample metadata;
- Leucine is present in the uploaded table.

After registration, searching for **Leucine** in Cross-Data Repository should include P4 automatically.

Similarly, if the uploaded data contain Patient ID `CRC_101`, Patient-Specific Integration should include P4 when that patient is selected.

---

## 1.3 Preserve project context

Do not assume measurements from different projects are directly comparable.

Always retain:

- project;
- data type;
- source dataset;
- sample;
- patient, when available;
- measurement;
- unit;
- metadata;
- timepoint.

Never silently merge measurements from different units or measurement systems.

---

# 2. Feature Identity / Cross-Dataset Linking

Cross-Data Repository requires a way to recognize that the same biological feature appears in different datasets.

## 2.1 Prototype linking strategy

Use a lightweight canonical feature mapping layer.

For each feature, preserve:

- `feature_name_original`
- `feature_name_canonical`
- `feature_type`
- `feature_id`, when available
- `source_dataset`
- `project_id`

Examples:

- `L-Leucine` → `Leucine`
- `leucine` → `Leucine`
- `HMDB0000687` → `Leucine`

For the prototype, matching priority should be:

1. explicit standard identifier, when present;
2. existing canonical mapping;
3. normalized exact feature name;
4. otherwise keep features separate.

Do **not** introduce aggressive fuzzy matching automatically.

If two names may refer to the same feature but cannot be linked confidently, treat them as separate until a canonical mapping is supplied.

---

## 2.2 Feature types

The architecture should support:

- metabolites;
- microbial taxa;
- genes;
- transcripts;
- proteins;
- other future molecular features.

The prototype may initially have stronger support for data types already represented in the repository, but the implementation should not be metabolite-specific.

---

# 3. Page: Cross-Data Repository

## 3.1 Goal

Answer:

> Where does this biological feature occur across the repository, in which projects and samples, and how does its measurement behave within each project?

This page is feature-centric rather than patient-centric.

---

## 3.2 Header / Search

Use a compact top row.

Controls / information:

- **Feature search**
- optional feature type filter
- canonical feature name
- standard identifier, when available
- number of projects containing the feature
- number of samples containing the feature

Example:

`Leucine · HMDB0000687 · Found in 4 projects · 73 samples`

Search results must come from currently registered datasets.

---

## 3.3 Where found

Use a compact repository overview.

Preferred conceptual flow:

`Feature → Project`

Each project node/card should show:

- Project ID
- number of matched samples
- data type
- source dataset

Avoid a fixed Sankey hierarchy such as:

`Model → Sample type → Omics → Timepoint → Project`

because metadata structures differ across projects.

Sample-level details may be accessible through:

- click;
- expander;
- hover/details panel;
- small sample table.

Do not permanently draw every sample as a Sankey node when this makes the visualization unnecessarily large.

---

## 3.4 Repository filters

Allow users to narrow matched records using metadata that actually exist in the selected results.

Possible dynamic filters include:

- project;
- omics type;
- sample type;
- model;
- timepoint / sampling stage;
- treatment;
- disease stage;
- diagnosis;
- response;
- other available categorical metadata.

Only show filters that are available in the current matched data.

Do not hard-code specific metadata fields as mandatory.

Treatment-related controls are optional and must be discovered from the
metadata columns actually available for the selected dataset/project. Supported
prototype aliases include, but are not limited to:

- `treatment_id`;
- `treatment`;
- `treatment_group`;
- `therapy_regimen`;
- `treatment_status`;
- `drug_id`;
- `drug`.

If no suitable treatment/therapy field exists, hide or disable that control and
continue rendering the page with all connected samples. Apply the same defensive
handling to other optional metadata controls such as donor, patient, subject,
timepoint, diagnosis, response, and sample type fields.

---

# 4. Cross-Project Measurement View

## 4.1 Separate plots — default

Display one compact plot per project.

Each project card should show:

- project;
- sample count;
- measurement unit;
- source dataset;
- **Group by** selector.

Example:

`P1 · n=24 · µM    Group by [Treatment group ▼]`

---

## 4.2 Dynamic Group by

The Group by selector must be populated independently for each project from metadata linked to the matched samples.

Examples might include:

- treatment group;
- sex;
- disease stage;
- diagnosis;
- response group;
- cancer location;
- sampling stage;
- sample type;
- therapy regimen;
- antibiotic use;
- age;
- BMI.

These are examples only.

Project P1 and Project P2 do not need to expose the same metadata choices.

Include:

- `None / All samples`
- categorical metadata
- suitable numeric metadata where meaningful

For numeric metadata, use an appropriate numeric encoding rather than forcing categories unless the app already has a consistent binning rule.

---

## 4.3 Plot type

For concentration / abundance-like measurements, default to a compact distribution view such as:

- box plot + individual points; or
- violin/box + points where useful.

Do not use bar plots as the primary representation when raw replicate/sample-level measurements are available.

Axis:

- x = selected metadata category
- y = measurement value

The y-axis label should include the project-specific unit when available.

---

## 4.4 Combined plot

Provide:

`Separate plots | Combined plot`

Combined view is optional and secondary.

Rules:

### Same compatible unit

If all selected projects use the same compatible unit / measurement definition:

- allow raw values to be plotted together.

### Different units or measurement systems

If units differ:

- do not silently place raw values on the same numeric axis;
- default to project-separated views;
- combined view may use explicitly standardized values, such as:
  - within-project z-score; or
  - another clearly labelled within-project scaling.

Display a clear label such as:

`Values standardized within project for cross-project visualization.`

Preserve access to raw project-specific values.

---

# 5. Page: Patient-Specific Integration

## 5.1 Goal

Answer:

> What multi-omics information is available for this patient across projects, samples and time, and how do the molecular layers relate to one another?

This page is patient-centric.

---

# 6. Patient Header

## 6.1 Patient selection

Provide patient search / selector using the canonical Patient ID.

After selection, show a compact patient summary.

Example:

- Patient ID
- diagnosis / cancer type, when available
- relevant clinical summary
- number of projects
- number of samples
- number of timepoints

---

## 6.2 Projects containing this patient

Explicitly show which projects contain the same Patient ID.

Example:

`Projects: P1 · P3 · P6`

This must be derived dynamically from registered datasets / metadata.

If useful, project badges can act as filters:

- All projects
- P1
- P3
- P6

Changing the project filter should update the patient timeline and available integration analyses.

Do not infer that similar IDs belong to the same patient unless the repository's patient linking rules say so.

---

# 7. Available Multi-Omics Data

Show which data types are available for the selected patient.

Examples:

- Microbiome
- Metabolomics
- Transcriptomics
- Proteomics
- Genomics
- Clinical metadata

Prefer a compact presence/absence summary.

Optionally show counts, for example:

`Metabolomics · 3 samples`

`Microbiome · 3 samples`

Do not show unavailable omics as if they were present.

---

# 8. Patient Timeline

Show a longitudinal timeline using available sample/time metadata.

Possible events:

- baseline;
- treatment start;
- sampling timepoints;
- follow-up;
- surgery;
- therapy cycles.

The timeline should combine samples from all selected projects when they refer to the same patient.

Each sample/event should retain:

- project;
- sample ID;
- sample type;
- omics available;
- date/timepoint;
- relevant treatment context.

If true dates are unavailable, use the available ordered timepoint labels.

Do not fabricate chronological ordering from arbitrary categorical labels.

---

# 9. Integrated Molecular View

## Core rule

Analyses on this page must connect **two or more omics layers**.

If an analysis can be performed entirely within a single omics layer, it belongs on the corresponding omics analysis page instead.

Therefore, do not include:

- ordinary metabolomics PCA;
- ordinary microbiome PCoA;
- single-omics differential abundance;
- single-omics differential expression;
- alpha/beta diversity;
- single-omics heatmaps;
- ordinary feature plots already present elsewhere.

A genuinely joint multi-omics method may be added later.

---

# 10. Multi-Omics Analysis Tabs

For the prototype, use three compact tabs.

## Tab 1 — Cross-Omics Associations

Purpose:

Identify relationships between features from different omics layers.

Example pairings:

- Microbiome ↔ Metabolomics
- Transcriptomics ↔ Proteomics
- Transcriptomics ↔ Metabolomics
- Microbiome ↔ Transcriptomics

Controls:

- Omics pair
- association method
- significance threshold / FDR
- selected feature pair

Prototype methods:

- Spearman correlation
- Pearson correlation where appropriate

Results:

- ranked association table
- effect / correlation coefficient
- raw p-value
- FDR-adjusted p-value
- paired sample count

Plot:

- scatter plot for selected feature pair;
- project/timepoint/sample context available in tooltip or metadata.

Important:

Correlation requires matched measurements across samples/timepoints.

If there are too few paired observations, show an informative message instead of calculating a misleading result.

---

## Tab 2 — Cross-Omics Trajectories

Purpose:

Show how selected features from different omics layers change together over the patient's time course.

Example:

- Butyrate — Metabolomics
- *F. prausnitzii* — Microbiome
- IL6 — Transcriptomics
- Protein X — Proteomics

Because units differ, default display should be:

- standardized within feature; or
- percent change from baseline, when a valid baseline exists.

Controls:

- select features from ≥2 omics layers
- display mode:
  - standardized within feature
  - percent change from baseline
- project filter
- optional timepoint range

Do not show a trajectory if the feature has no meaningful repeated measurements.

---

## Tab 3 — Cross-Omics Association Network

Purpose:

Provide a compact network of significant relationships across molecular layers.

Nodes:

- molecular features

Node grouping/color:

- omics type

Edges:

- significant cross-omics associations

Controls:

- omics layers included
- FDR threshold
- minimum absolute association strength
- top N edges / associations

Default prototype behaviour:

- only show edges connecting different omics types;
- avoid dense unreadable networks;
- cap the default number of displayed edges;
- allow users to inspect the full association table separately.

Optional edge encoding:

- edge width = association strength;
- edge style / sign = positive vs negative association.

Do not include same-omics edges by default.

---

# 11. Optional Future Multi-Omics Methods

Do not implement these in the first prototype unless already supported elsewhere.

Possible future additions:

- Joint-RPCA where biologically and technically appropriate;
- multi-block / multi-omics factor analysis;
- DIABLO / sparse multi-block integration;
- pathway-level multi-omics aggregation;
- patient-specific molecular network;
- cross-omics module detection.

These should be considered later and must not block the initial implementation.

---

# 12. Data Compatibility and Graceful Degradation

Both pages must adapt to the available data.

## Example A — only metabolomics across projects

Cross-Data Repository:

- works normally for metabolites.

Patient-Specific Integration:

- patient summary and timeline may still work;
- integrated molecular analyses should state that at least two omics layers are required.

## Example B — microbiome + metabolomics available

Patient-Specific Integration should enable:

- microbiome ↔ metabolomics associations;
- cross-omics trajectories;
- microbiome/metabolomics network.

Do not show unavailable transcriptomics/proteomics combinations.

## Example C — newly uploaded transcriptomics dataset

If linked to a project and valid patient/sample metadata:

- immediately include it in the Patient-Specific Integration availability summary;
- expose new valid cross-omics combinations;
- include its features in trajectory/network selectors.

---

# 13. Required Identifier Checks

Before including a dataset in an integration analysis, validate the required identifiers.

## Cross-Data Repository

Need:

- project ID
- feature identifier/name
- sample ID
- measurement value, when plotting quantitative data

Helpful:

- unit
- feature standard ID
- linked metadata

## Patient-Specific Integration

Need:

- patient ID
- sample ID
- project ID

For longitudinal views:

- date or ordered timepoint

For cross-omics associations:

- at least two omics datasets with matchable sample/timepoint observations.

If requirements are not satisfied, exclude only the affected analysis and explain why.

Do not fail the entire page.

---

# 14. Handling Sample Matching Across Omics

Do not assume identical row order means identical samples.

Match using registered identifiers.

Preferred matching logic:

1. canonical Sample ID;
2. Patient ID + timepoint + sample type where explicitly supported by repository mapping;
3. otherwise do not automatically match.

Always report the number of paired observations used in cross-omics analyses.

---

# 15. Layout / Scroll Reduction

Keep both pages compact.

## Cross-Data Repository

Preferred vertical order:

1. compact search + feature summary
2. compact `Feature → Projects` overview
3. repository filters
4. `Separate | Combined` measurement section

Project plots:

- 3 per row on wide screens where practical;
- approximately 180–230 px chart height;
- controls in the same header row where possible.

Avoid large explanatory text blocks.

Use small `st.expander()` help sections instead.

---

## Patient-Specific Integration

Preferred vertical order:

1. patient summary + available omics
2. compact patient timeline
3. integrated molecular view with tabs

Do not place all three multi-omics plots vertically on the page simultaneously.

Use tabs:

- Associations
- Trajectories
- Network

This keeps the page significantly less scrollable.

---

# 16. Help / Explanatory Text

Keep user-facing explanations minimal.

Suggested expanders:

### Cross-Data Repository

`How are features linked across datasets?`

Explain briefly:

- standard IDs preferred;
- canonical names used when available;
- uncertain matches are not merged automatically.

### Patient-Specific Integration

`How are multi-omics measurements linked?`

Explain briefly:

- analyses use matched patient/sample/timepoint identifiers;
- measurements from unrelated samples are not paired;
- association does not imply causation.

---

# 17. Prototype Acceptance Criteria

## Cross-Data Repository

The implementation is acceptable when:

- [ ] feature search works across the repository example datasets;
- [ ] newly uploaded/registered datasets appear without code edits;
- [ ] feature matches show all projects containing that feature;
- [ ] matched sample count is shown;
- [ ] each project retains its own unit;
- [ ] each project has its own dynamic Group by selector;
- [ ] Group by options come from metadata available for that project;
- [ ] project-specific plots work independently;
- [ ] combined view does not silently combine incompatible units;
- [ ] missing metadata does not crash the page.

## Patient-Specific Integration

The implementation is acceptable when:

- [ ] users can select a patient;
- [ ] all projects containing that Patient ID are shown;
- [ ] newly uploaded data belonging to the patient are included dynamically;
- [ ] available omics are detected dynamically;
- [ ] timeline uses available sample/timepoint metadata;
- [ ] only valid cross-omics combinations are offered;
- [ ] association analysis reports paired sample count;
- [ ] FDR-adjusted association results are available;
- [ ] cross-omics trajectory supports ≥2 omics layers;
- [ ] network only uses cross-omics edges by default;
- [ ] single-omics PCA/PCoA and other single-omics analyses are absent;
- [ ] insufficient data produce informative empty states instead of errors.

---

# 18. Implementation Constraint

Do not redesign the existing individual omics pages as part of this task.

The new integration pages should consume the existing registered datasets, mappings and metadata connections wherever possible rather than introducing an entirely separate upload/data-management system.

The prototype should prioritize:

1. dynamic discovery;
2. correct identifier linking;
3. clear provenance;
4. project-specific context;
5. simple, interpretable visualizations.

Avoid adding complex multi-omics frameworks until the basic cross-project and patient-level integration workflow is stable.
