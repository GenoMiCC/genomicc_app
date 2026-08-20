# GenoMiCC Metabolomics Page — Prototype Specification

## Status

Prototype specification for the GenoMiCC multi-omics application.

This specification is intentionally implementation-oriented but still provisional. The prototype will be reviewed and modified after the first implementation.

The FBMN-STATS Git repository will also be provided to the implementation model. It may be used as a statistical and implementation reference, especially for differential/univariate analysis, but the GenoMiCC metabolomics page must not inherit FBMN-specific assumptions or AI-related functionality.

---

# 1. Purpose

Create a general-purpose **Metabolomics** analysis page for the GenoMiCC multi-omics application.

The page must support metabolomics datasets originating from:

- GC-MS
- LC-MS
- LC-MS/MS

and must be adaptable to:

- targeted metabolomics
- semi-targeted metabolomics
- untargeted metabolomics

The implementation must not assume that metabolomics means LC-MS/MS, GNPS, FBMN, or untargeted feature tables.

The minimum usable input should be a quantitative feature matrix connected to sample metadata through a common sample identifier.

Optional metabolite/feature annotations may enrich the interface when available, but they must never be mandatory for core statistical analysis.

---

# 2. Page Structure

Use the following primary page sections/tabs:

`Overview | Preprocessing | Ordination | Differential analysis | Heatmap | Feature explorer`

Within **Ordination**, use:

`PCA | PCoA`

The page should visually and functionally follow the existing GenoMiCC application, especially the current **Microbiome** page.

Where the same functionality already exists in the Microbiome page, reuse or adapt the existing implementation rather than creating a completely separate parallel workflow.

Examples include:

- metadata category selectors
- sample cohort handling
- ordination plot styling
- PERMANOVA behaviour
- FDR controls
- Box + points plots
- Violin + points plots
- download/export helpers
- session-state/result persistence

---

# 3. General Data Principles

## 3.1 Platform agnostic

The metabolomics page must work for:

- targeted GC-MS concentrations
- semi-targeted metabolomics panels
- untargeted GC-MS feature tables
- LC-MS feature tables
- LC-MS/MS feature tables

The page must not require:

- m/z
- retention time
- MS/MS spectra
- GNPS IDs
- molecular networking results
- spectral-library matches
- HMDB IDs
- KEGG IDs
- InChIKeys

If these annotations exist, use them where useful in:

- feature labels
- search
- tables
- feature explorer
- downloads

If they do not exist, analysis must still work using feature IDs alone.

---

# 4. Overview

## 4.1 Purpose

The Overview section defines the **sample cohort used throughout the Metabolomics page**.

The dataset itself should already be registered through the existing Upload & Explore / Data Explorer workflow.

Do not duplicate the entire Dataset Explorer interface.

---

## 4.2 Metadata filtering

Reuse the sample-metadata filtering behaviour already used in Data Explorer / Upload & Explore.

Allow users to filter samples using Sample metadata.

### Categorical fields

Allow selection of one or multiple values.

Filtering logic:

- OR within values of the same metadata field
- AND across different metadata fields

Example:

`Disease = CRC OR Control`

AND

`Sex = Female`

### Numeric fields

Use appropriate numeric range controls/sliders.

### Controls

Include:

- metadata filters
- reset filters

---

## 4.3 Cohort summary

Show a compact summary such as:

> **Analysis cohort**  
> 42 / 46 samples · 1,842 metabolite features

Where useful, report:

- total samples
- selected samples
- metabolomics samples available
- number of metabolite/features
- number of samples excluded by filtering

Avoid another large full-dataset preview.

---

## 4.4 Cohort propagation

The selected cohort must propagate to:

- Preprocessing
- PCA
- PCoA
- Differential analysis
- Heatmap
- Feature explorer

If the cohort changes, downstream results that depend on the previous cohort should be invalidated or recomputed appropriately.

---

# 5. Preprocessing

## 5.1 Purpose

Preprocessing creates a series of reproducible metabolomics matrices.

**Store the data after every preprocessing stage.**

Do not overwrite previous stages.

The user should be able to retain and access the output from each stage.

---

# 5.2 Required preprocessing sequence

Use this exact logical order:

```text
Raw data
    ↓
Blank feature removal
    ↓
Prevalence / variance filtering
    ↓
Missing-value handling
    ↓
Normalization
    ↓
Transformation
```

**STORE DATA AFTER EACH STAGE.**

Conceptually:

```text
Raw data
    ↓
STORE RAW DATA
    ↓
Blank feature removal
    ↓
STORE BLANK-FILTERED DATA
    ↓
Prevalence / variance filtering
    ↓
STORE FEATURE-FILTERED DATA
    ↓
Missing-value handling
    ↓
STORE IMPUTED / MISSINGNESS-HANDLED DATA
    ↓
Normalization
    ↓
STORE NORMALIZED DATA
    ↓
Transformation
    ↓
STORE TRANSFORMED DATA
```

Exact internal variable names should follow the existing application architecture.

The requirement is the presence of distinct stored stages, not literal variable names.

---

# 5.3 Raw data

Store the raw quantitative metabolomics matrix before preprocessing.

The raw dataset must never be overwritten.

The page-level sample cohort may define which sample rows are currently active, but the underlying registered raw dataset must remain intact.

---

# 5.4 Blank feature removal

Blank filtering should only be available when sample metadata contain a suitable category identifying blank/QC versus biological samples.

Do not assume a fixed column name such as `sample_type`.

Possible controls:

- metadata field identifying sample class
- blank category
- biological sample category
- blank/sample intensity threshold

Blank filtering must be optional.

If no suitable blank group exists, display a concise informational message such as:

> No blank samples are available for blank filtering.

Do not show irrelevant controls.

The FBMN-STATS repository may be used as conceptual inspiration for blank-removal logic, but do not transfer FBMN-specific input assumptions.

After this stage:

**STORE THE BLANK-FILTERED MATRIX.**

---

# 5.5 Prevalence / variance filtering

Keep this prototype-level and interpretable.

## Prevalence

Allow the user to define a minimum proportion of samples in which a feature must be present.

Example:

> Keep features present in at least 20% of samples.

## Variance

Provide:

- remove zero-variance features
- optional minimum variance threshold

Avoid complex feature-selection algorithms at this stage.

After this stage:

**STORE THE FEATURE-FILTERED MATRIX.**

---

# 5.6 Missing-value handling

Provide prototype options:

- None
- Half minimum
- Feature-wise half minimum
- Median

Default:

**None**

Do not silently impute missing values.

Clearly distinguish:

- missing / NA
- numerical zero

Do not automatically interpret all numerical zeros as missing values.

Where useful, show:

> Missing values: 6.2% → 1.4%

after the selected operation.

After this stage:

**STORE THE MISSINGNESS-HANDLED / IMPUTED MATRIX.**

This stage is especially important because the PCA workflow should use this matrix by default.

---

# 5.7 Normalization

Provide:

- None
- Total-sum / TIC normalization
- Median normalization

Default:

**None**

Do not assume normalization is always appropriate.

This is important because incoming GenoMiCC data may already contain:

- absolute concentrations
- normalized concentrations
- processed targeted measurements
- externally normalized intensities

Internal-standard normalization can be added later once the required input format is explicitly defined.

After this stage:

**STORE THE NORMALIZED MATRIX.**

---

# 5.8 Transformation

Prototype options:

- None
- log2
- log10

Transformation must be transparent.

Do not silently introduce an arbitrary pseudocount.

If zeros or invalid values prevent the selected transformation:

- explain the issue
- tell the user what must be handled
- do not silently alter the matrix

After this stage:

**STORE THE TRANSFORMED MATRIX.**

---

# 5.9 Preprocessing summary

At the bottom of Preprocessing, show a concise summary.

Example:

> **Current preprocessing result**  
> 42 samples × 1,716 features  
> 126 features removed · 2.1% values imputed · median normalized · log2 transformed

Where useful, show the active operations and the matrix dimensions after each stage.

---

# 5.10 Downloads

Allow download of relevant preprocessing outputs.

At minimum:

- raw matrix CSV
- blank-filtered matrix CSV
- feature-filtered matrix CSV
- missingness-handled / imputed matrix CSV
- normalized matrix CSV
- transformed matrix CSV
- preprocessing/settings YAML

The UI does not need to show all download buttons simultaneously if that becomes visually cluttered. They may be presented compactly, but the stored intermediate matrices should remain accessible.

---

# 6. Ordination

Create:

`PCA | PCoA`

The Ordination section should follow the **same overall design, plotting conventions, result handling, metadata colouring, downloads, and PERMANOVA patterns as the existing Microbiome page**.

Do not unnecessarily redesign ordination for metabolomics.

---

# 6.1 PCA — Input Matrix

For PCA, use the **stored metabolomics matrix immediately after missing-value handling / imputation by default**.

In other words:

```text
Raw
→ blank filtering
→ prevalence/variance filtering
→ missing-value handling
→ PCA default input
```

Do **not** use the normalized or transformed matrix as the automatic PCA input.

The reason is that PCA-specific scaling should be applied locally within the PCA workflow.

The user may later be given an explicit option to choose a different stored preprocessing stage if useful, but the prototype default should be the missingness-handled / imputed matrix.

---

# 6.2 PCA — Missing values and zeros

PCA requires a numerically valid matrix.

Before running PCA, inspect the selected PCA input.

If unresolved missing values are present:

- do not silently impute them
- display an appropriate `st.warning` or `st.error`
- tell the user to return to Preprocessing and handle the missing values before running PCA

Example:

> PCA cannot be calculated because the selected matrix still contains missing values. Handle missing values in Preprocessing first.

For zeros:

- do not treat zeros as missing automatically
- zeros by themselves are not necessarily invalid for ordinary PCA
- however, if the selected PCA preprocessing/scaling/transformation requires strictly positive values, warn appropriately
- do not silently replace zeros

The implementation should use scientifically appropriate validation rather than a blanket assumption that every zero is invalid.

---

# 6.3 PCA-specific scaling

Scaling must remain **local to PCA**.

It must **not modify any stored preprocessing matrix**.

Provide:

- None
- Mean centered
- Autoscaled / unit variance
- Pareto

The selected scaling should be clearly visible to the user.

The PCA output must be calculated from:

```text
stored post-missing-value matrix
        ↓
PCA-local scaling
        ↓
PCA
```

not by overwriting the stored metabolomics data.

---

# 6.4 PCA scores plot

Follow the Microbiome ordination page.

Provide:

- PC1 vs PC2 by default
- selectable X component
- selectable Y component
- color by sample metadata
- same metadata selector behaviour as Microbiome
- same export conventions as Microbiome

Axis labels must include explained variance.

Example:

`PC1 (31.4%)`

`PC2 (18.7%)`

---

# 6.5 PCA explained variance

Provide an explained-variance bar plot.

Initially display approximately:

- PC1–PC10

or all available components if fewer than 10 exist.

The explained-variance data must also be stored and downloadable.

---

# 6.6 PCA scores table

Provide scores for approximately PC1–PC10.

Retain the sample identifier as a normal column.

Avoid the previous issue where `sample_id` exists simultaneously as both index and column.

Provide CSV download.

The PCA scores must also be stored in a reusable structured object for later cross-omics use.

---

# 6.7 PCA loadings

Loadings must be calculated and retained.

Allow component selection:

- PC1
- PC2
- ...
- up to the available components

Display:

- feature identifier
- loading
- absolute loading

Allow sorting/ranking by absolute loading.

Provide CSV download.

Optional prototype visualization:

- top loading features bar plot

Loadings must be generated from the same PCA model used for the displayed scores.

---

# 6.8 PCoA

The PCoA page should follow the current Microbiome page as closely as scientifically reasonable.

Potential initial distance metrics:

- Euclidean
- Bray–Curtis
- Manhattan

Avoid adding many obscure metrics.

Provide:

- PCoA scores plot
- selectable dimensions
- explained variance where available
- metadata colouring
- scores table
- CSV download

PCoA scores should be stored in reusable structured form.

---

# 6.9 PERMANOVA

Follow the current Microbiome PERMANOVA implementation and UI.

Allow selection of suitable metadata factor(s).

Report concise results:

- factor
- pseudo-F
- R²
- p-value
- permutations

Use the same conventions and terminology as the Microbiome page.

---

# 7. Differential Analysis

## 7.1 Purpose

Provide common, interpretable univariate metabolomics comparisons.

The implementation model will also receive the **FBMN-STATS Git repository**.

The Differential analysis section may take strong inspiration from FBMN-STATS, especially for:

- t-test workflows
- ANOVA
- Tukey post-hoc analysis
- Kruskal–Wallis
- Dunn post-hoc analysis
- feature-level result handling
- result-table generation

However:

- do not copy the FBMN-STATS UI directly
- do not bring over AI content
- do not assume LC-MS/MS
- do not assume FBMN
- do not require m/z or RT
- do not require GNPS-specific files or identifiers
- adapt the logic to the GenoMiCC data model and application structure

Treat FBMN-STATS as a **reference implementation**, not as the GenoMiCC page architecture.

---

# 7.2 Differential-analysis input

The differential analysis should allow the user to choose an appropriate stored preprocessing stage.

Prototype input options should include at minimum:

- missingness-handled / imputed data
- normalized data
- transformed data

The default should be selected sensibly based on the current preprocessing workflow, but the app should not hide which matrix is being analysed.

Do not apply general autoscaling/z-scoring before univariate hypothesis testing.

Scaling belongs primarily to ordination and visualization.

If the user selects the imputed matrix and wants a local transformation for the differential analysis, it may provide:

- None
- log2
- log10

Any local transformation must not overwrite the stored matrix.

---

# 7.3 Metadata group selection

The user selects a categorical sample-metadata variable.

Determine whether the selected analysis contains:

- two groups
- more than two groups

Allow explicit group selection when the metadata field contains additional categories.

Use only samples in the current Overview cohort.

---

# 7.4 Two-group tests

Provide the important prototype methods:

- Welch's t-test
- Mann–Whitney U

If paired analysis is supported and a valid pairing structure can be defined through metadata:

- Paired t-test
- Wilcoxon signed-rank

Do not display paired tests when a valid paired design has not been defined.

---

# 7.5 Multiple-group tests

Provide:

- One-way ANOVA
- Kruskal–Wallis

Post-hoc:

- Tukey after ANOVA
- Dunn after Kruskal–Wallis

The FBMN-STATS implementation may be inspected and adapted for this logic.

---

# 7.6 Multiple-testing correction

Follow the same FDR approach as the Microbiome page.

Provide:

- Benjamini–Hochberg — default
- Benjamini–Yekutieli — optional

Use consistent labels and defaults across pages.

---

# 7.7 Two-group result table

Return a concise feature-level results table.

Important columns:

| Feature | Group 1 | Group 2 | log2FC | p-value | adjusted p-value |

Append available metabolite annotations where useful.

Do not require annotations.

Feature ID alone must be sufficient.

Provide CSV download.

---

# 7.8 Volcano plot

Show for two-group analyses.

Use:

- X = log2 fold change
- Y = −log10 adjusted p-value

Keep controls minimal:

- FDR threshold
- optional fold-change threshold
- optional number of labels / top labelled features

Do not overload the plot with unnecessary options.

---

# 7.9 Two-group feature visualization

After running a two-group differential analysis, allow selection of a metabolite/feature from the results.

Provide:

- Box + points
- Violin + points

Follow the same point/jitter/opacity behaviour as the Microbiome page.

Individual observations should be visible.

---

# 7.10 Multiple-group visualization

For ANOVA / Kruskal–Wallis workflows:

- show Box + points
- do not show a volcano plot
- do not require violin plots in the prototype

Allow the user to select a significant metabolite and inspect its distribution across groups.

---

# 7.11 Differential result persistence

Store the full differential-analysis result in structured data.

Also store a reusable significant-metabolite subset based on the currently selected FDR threshold.

These results should be accessible to:

- Heatmap
- future cross-omics analyses

Do not store only a Plotly figure.

---

# 8. Heatmap

## 8.1 Purpose

Provide a metabolomics heatmap with optional hierarchical clustering.

Do not create a separate standalone hierarchical-clustering module in the prototype.

Clustering should be integrated into the heatmap.

---

# 8.2 Feature source

Allow:

- Top variable metabolites/features
- Significant metabolites from Differential analysis
- Manually selected metabolites

Potential later addition:

- Top PCA loading features

This is not required for the first prototype.

---

# 8.3 Differential-result integration

If differential results exist, allow the user to select:

**Significant metabolites**

Use the stored differential-analysis output rather than recomputing statistics.

Display concise context such as:

> Treatment A vs Treatment B · FDR < 0.05 · 23 significant features

If no differential result exists:

> Run Differential analysis first to use significant metabolites.

---

# 8.4 Heatmap controls

Keep controls focused.

Provide:

- number of features for top-variable mode
- cluster metabolites/features On/Off
- cluster samples On/Off
- metadata annotation
- visualization scaling:
  - None
  - Row z-score

Row z-score must be visualization-only.

It must not alter any stored metabolomics matrix.

---

# 9. Feature Explorer

## 9.1 Purpose

Allow investigation of one metabolite/feature without requiring a differential analysis.

---

# 9.2 Feature selection

Support searching using whichever identifiers are available.

Possible fields:

- metabolite name
- feature ID
- m/z
- retention time
- HMDB
- KEGG
- other annotation columns

No annotation field other than the actual feature identifier should be mandatory.

---

# 9.3 Feature information

Show only available fields.

Do not render empty annotation rows.

Examples:

Targeted GC-MS:

> **Butyrate**  
> Feature: Butyrate

Untargeted LC-MS:

> **Feature 1843**  
> m/z 287.092 · RT 4.82 min

LC-MS/MS with annotation:

> **Indole-3-lactic acid**  
> Feature: 1843 · m/z 287.092 · RT 4.82 min · HMDB: ...

---

# 9.4 Distribution plot

Allow selection of a sample-metadata category.

Provide:

- Box + points
- Violin + points

Use the same visual conventions as the Microbiome page.

Provide concise descriptive statistics where useful.

Do not recreate the complete Differential analysis workflow inside Feature explorer.

---

# 9.5 Cross-omics readiness

Store the currently selected metabolite/feature in reusable state.

This can later support workflows such as:

- selected metabolite vs microbiome features
- selected metabolite vs genes
- selected metabolite vs clinical variables
- selected metabolite vs other omics layers

Cross-omics analysis itself does not need to be implemented on this page in the prototype.

---

# 10. Required Data Flow

The page should behave as one connected workflow.

```text
Registered metabolomics dataset
        │
        ▼
Overview metadata filtering
        │
        ▼
RAW DATA
        │
        ├── STORE
        ▼
Blank feature removal
        │
        ├── STORE
        ▼
Prevalence / variance filtering
        │
        ├── STORE
        ▼
Missing-value handling
        │
        ├── STORE
        │
        ├──────────────► PCA default input
        │
        ▼
Normalization
        │
        ├── STORE
        ▼
Transformation
        │
        ├── STORE
        ▼
Available downstream matrices
```

Downstream analyses should consume an explicitly selected or defined stored preprocessing stage.

Analysis-specific operations must remain local.

Examples:

```text
Post-missing-value matrix
        ↓
PCA-local scaling
        ↓
PCA
```

and:

```text
Heatmap input
        ↓
optional row z-score
        ↓
Heatmap visualization
```

Neither PCA scaling nor heatmap z-scoring should overwrite stored preprocessing data.

---

# 11. Cross-Omics Reusability

The prototype does not yet need to perform metabolomics–microbiome integration on this page.

However, important outputs must be stored in reusable structured form.

At minimum retain:

- active metabolomics cohort/sample IDs
- raw metabolomics matrix
- blank-filtered matrix
- feature-filtered matrix
- missingness-handled / imputed matrix
- normalized matrix
- transformed matrix
- PCA scores
- PCA explained variance
- PCA loadings
- PCoA scores
- differential-analysis results
- significant metabolite list
- currently selected metabolite/feature

This enables later cross-omics workflows without rerunning analyses or extracting data from figures.

---

# 12. Prototype Exclusions

Do not implement in this iteration:

- AI interpretation
- AI-generated statistical explanation
- GNPS molecular networking
- FBMN network visualization
- Random Forest
- PLS-DA
- pathway enrichment
- sophisticated batch correction
- KNN imputation
- advanced internal-standard workflows
- automated biomarker claims

These can be revisited later.

---

# 13. UI and UX Requirements

The Metabolomics page should feel like part of the existing GenoMiCC application.

Follow existing conventions wherever possible.

In particular:

- reuse metadata selectors
- reuse FDR controls
- reuse Box + points components
- reuse Violin + points components
- reuse PERMANOVA implementation where suitable
- reuse figure/export helpers
- reuse session-state conventions
- retain analysis results when switching tabs
- avoid excessive vertical scrolling
- avoid redundant explanatory text
- avoid duplicate controls across tabs
- keep important settings visible
- keep advanced options minimal in the prototype

The page should not visually resemble a copied FBMN-STATS application.

---

# 14. Error and Validation Behaviour

Use concise Streamlit feedback.

Prefer:

- `st.info` for normal contextual information
- `st.warning` when user action is needed but the page remains usable
- `st.error` when the selected analysis cannot proceed

Examples:

### PCA with unresolved missing values

> PCA cannot be calculated because the selected matrix contains missing values. Handle missing values in Preprocessing first.

### No blank samples

> No blank samples are available for blank filtering.

### Heatmap using differential results before analysis

> Run Differential analysis first to use significant metabolites.

Do not produce long warning blocks.

Do not silently alter the data to make an analysis run.

---

# 15. FBMN-STATS Repository Instruction

The implementation model will be provided with the FBMN-STATS Git repository.

Before implementing **Differential analysis**, inspect the repository for useful existing statistical logic.

Potentially reusable/adaptable areas include:

- two-group tests
- ANOVA
- Tukey post-hoc
- Kruskal–Wallis
- Dunn post-hoc
- feature-level result tables
- volcano-style result logic where relevant
- metabolomics-specific data validation

However:

- do not import AI functionality
- do not import LC-MS/MS-only assumptions
- do not require FBMN input format
- do not require GNPS files
- do not make m/z/RT mandatory
- do not redesign GenoMiCC around FBMN-STATS
- reuse only what fits the GenoMiCC architecture

FBMN-STATS is a reference implementation, not the application template.

---

# 16. Important Implementation Constraints

1. Do not change the overall GenoMiCC application concept.
2. Do not redesign unrelated pages while implementing Metabolomics.
3. Reuse existing functions/components where this reduces duplication and preserves consistency.
4. Do not overwrite registered raw datasets.
5. Store the matrix after every preprocessing stage.
6. PCA scaling must remain local to PCA.
7. Heatmap z-scoring must remain local to visualization.
8. Core analyses must work without metabolite annotations.
9. The page must support targeted, semi-targeted, and untargeted datasets.
10. The page must support GC-MS, LC-MS, and LC-MS/MS data.
11. Do not assume FBMN.
12. Do not include AI content from FBMN-STATS.
13. Persist important result tables in structured state for future cross-omics use.
14. Maintain the same general ordination and statistical UI patterns as the existing Microbiome page.
15. This is a prototype. Prefer a reliable, understandable implementation over adding more methods.

---

# 17. Prototype Completion Criteria

The prototype is complete when a user can:

1. Select a metabolomics dataset already registered in GenoMiCC.
2. Filter the active cohort using sample metadata.
3. Run the preprocessing workflow.
4. Access the stored matrix after every preprocessing stage.
5. Run PCA using the post-missing-value matrix by default.
6. Apply PCA-specific scaling without altering stored preprocessing data.
7. View PCA scores, explained variance, and loadings.
8. Run PCoA/PERMANOVA using the same general workflow as Microbiome.
9. Run two-group or multi-group differential analyses.
10. Apply BH/BY FDR correction.
11. View/download differential result tables.
12. View a volcano plot for two-group analyses.
13. Inspect significant features using Box + points or Violin + points where appropriate.
14. Generate a heatmap from variable, manually selected, or differential-significant metabolites.
15. Explore an individual metabolite/feature.
16. Download important tables and preprocessing outputs.
17. Retain reusable PCA, PCoA, differential, and selected-feature outputs for future cross-omics integration.

