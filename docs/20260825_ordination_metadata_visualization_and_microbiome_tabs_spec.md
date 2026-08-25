# Ordination Metadata Visualization and Microbiome Tab Alignment Specification

**Status:** Active  
**Scope:** Microbiome ordination, Metabolomics ordination, Microbiome page tab structure  
**Primary goal:** Keep all ordination scores visible regardless of metadata completeness, improve metadata coloring, and align Microbiome page structure with the current Metabolomics workflow.

---

## 1. Core ordination principle

PCA/PCoA ordination is unsupervised.

The metadata column selected for visualization should normally be used only to annotate/color the already-computed sample scores.

Changing the selected metadata variable must **not** itself subset the ordination cohort.

If the active ordination contains 57 samples, selecting a metadata field available for only 30 samples must still display all 57 ordination points.

Example:

```text
Ordination cohort: 57 samples · 40 microbial features

Color by: Diagnosis subtype
Metadata available: 30 / 57 samples
```

Expected behavior:

```text
57 / 57 ordination scores remain visible
30 samples receive Diagnosis subtype colors
27 samples remain visible as Missing / neutral gray
```

Likewise, for Metabolomics:

```text
Ordination cohort: 57 samples

Color by: Drug AUC
Metadata available: 7 / 57 samples
```

Expected behavior:

```text
57 / 57 ordination scores remain visible
7 samples use the continuous Drug AUC color scale
50 samples remain visible in neutral gray
```

---

## 2. Do not drop samples because annotation metadata are missing

Inspect both Microbiome and Metabolomics ordination plotting logic for behavior equivalent to:

```python
plot_df = plot_df.dropna(
    subset=[selected_metadata]
)
```

or any filtering applied after joining the selected `Color by` field.

Do not drop score rows solely because the selected metadata value is unavailable.

Use the ordination score table as the authoritative plotting cohort.

Join metadata onto that table while retaining all score rows.

A left join from score rows to metadata is generally appropriate where identifiers are unique and compatible.

---

## 3. Distinguish three different sample counts

Keep these concepts separate.

### Ordination cohort

Samples actually used to calculate PCA/PCoA.

Example:

```text
Ordination cohort: 57 samples · 40 microbial features
```

### Metadata availability

How many ordination samples have a valid value for the selected annotation variable.

Example:

```text
Diagnosis subtype available for 30 / 57 samples
```

or:

```text
Drug AUC available for 7 / 57 samples
```

### Metadata-dependent statistical cohort

Statistical tests such as PERMANOVA may legitimately use only samples that have valid metadata for the chosen grouping variable.

Example:

```text
PERMANOVA sample size: 30
```

Do not report the full ordination cohort as the PERMANOVA sample size if only a subset has usable grouping metadata.

---

## 4. Replace misleading sample-count wording

Avoid wording such as:

```text
30 of 57 samples selected
```

when those 30 samples are merely the ones with available metadata.

Also avoid:

```text
Plotting: 7 / 57 samples with available metadata
```

if all 57 scores are actually plotted.

Prefer:

```text
Ordination cohort: 57 samples · 40 microbial features
```

and separately:

```text
Diagnosis subtype available for 30 / 57 samples
```

or:

```text
Drug AUC available for 7 / 57 samples
```

The wording must make clear that metadata completeness and ordination inclusion are different concepts.

---

## 5. Categorical metadata coloring

For categorical `Color by` variables:

- display all ordination samples;
- samples with valid metadata receive the normal categorical colors;
- samples without valid metadata remain visible;
- missing metadata should use a neutral gray;
- missing metadata must not consume one of the standard category colors.

Example:

```text
Diagnosis subtype

Subtype A
Subtype B
Subtype C
Missing
```

The `Missing` category should use a consistent neutral color.

Suggested:

```python
MISSING_COLOR = "#B8B8B8"
```

Do not use a continuous color gradient for categorical variables.

---

## 6. Continuous metadata coloring

For continuous metadata such as:

```text
Drug AUC
Drug concentration
BMI
Age
clinical measurements
```

show all ordination samples.

Samples with valid numeric metadata should use the continuous color scale.

Samples without valid metadata must:

- remain visible;
- use a separate neutral-gray trace;
- not receive an artificial numeric value;
- not be included in the continuous color normalization.

Recommended plotting strategy:

```text
trace 1
samples with valid numeric metadata
→ continuous color scale

trace 2
samples with missing metadata
→ neutral gray
```

Do not convert missing continuous metadata to zero.

---

## 7. Standardize categorical color palettes

The current categorical palettes are not sufficiently clear.

Use a stronger qualitative palette consistently across both Microbiome and Metabolomics ordination plots.

Preferred default:

```python
px.colors.qualitative.Bold
```

or another tested high-contrast qualitative Plotly palette if Bold is unsuitable in the installed version.

Requirements:

- categories must be visually distinct;
- avoid very pale colors;
- avoid several visually similar adjacent shades;
- keep category assignment stable within the same figure;
- missing metadata always use neutral gray.

If there are more categories than the base palette supports cleanly, use an appropriate larger qualitative palette or a deliberate extension rather than generating nearly indistinguishable shades.

---

## 8. Standardize continuous color scales

Use the same continuous scale in both Microbiome and Metabolomics ordination plots.

Preferred default:

```python
color_continuous_scale="Viridis"
```

Viridis should be used consistently for ordinary continuous metadata unless there is an explicit reason to use a diverging scale.

Missing values must not appear inside Viridis.

They remain on a separate gray trace.

---

## 9. Continuous color bar

When continuous metadata are selected, show a proper color bar with the metadata variable as its title.

Example:

```text
Drug AUC
```

If a reliable unit is available, include it:

```text
Drug AUC (mg·h/L)
```

Do not guess units.

Use units only when they are available from existing metadata/schema/unit mappings.

Keep displayed color-bar numeric values to a maximum of two decimal places where practical.

---

## 10. Categorical legend

For categorical metadata, use the selected variable as the legend title.

Example:

```text
Diagnosis subtype

Subtype A
Subtype B
Subtype C
Missing
```

Keep the legend compact and readable.

---

## 11. Ordination point styling

Use a consistent point style across Microbiome and Metabolomics.

Suggested valid-metadata point style:

```python
marker=dict(
    size=9,
    line=dict(
        width=0.7,
        color="white",
    ),
)
```

Suggested missing-metadata point style:

```python
marker=dict(
    color=MISSING_COLOR,
    size=8,
    opacity=0.65,
)
```

Missing samples should be visually secondary but still clearly visible.

Do not make them so faint that users may think they were removed.

---

## 12. Metadata coloring must remain visual only

Changing:

```text
Color by
```

must not change which samples exist in the ordination scores plot.

The expected model is:

```text
active ordination cohort
        ↓
all scores plotted
        ↓
selected metadata added as annotation
        ↓
valid values colored
missing values gray
```

Metadata coloring is an annotation layer.

It is not an implicit sample filter.

---

## 13. Explicit filtering remains valid

If the user has explicitly subsetted the dataset through a real analysis/filtering control elsewhere, the ordination should respect that active cohort.

The rule in this specification is specifically:

> Changing the metadata annotation / `Color by` field must not itself change the ordination cohort.

---

## 14. PERMANOVA behavior

PERMANOVA is metadata-dependent and is therefore different from displaying ordination scores.

If:

```text
Ordination cohort = 57 samples
```

but:

```text
Diagnosis subtype available = 30 samples
```

then:

```text
Scores plot = 57 samples
PERMANOVA = 30 usable samples
```

is valid.

The PERMANOVA table/sample size must reflect the subset actually used by PERMANOVA.

Do not silently drop the other 27 scores from the visualization.

---

## 15. Apply consistently to Microbiome and Metabolomics

The same rules must apply to both pages:

```text
Microbiome → Beta diversity / ordination
Metabolomics → Ordination
```

Users should not encounter different semantics between the two pages.

Reuse shared plotting/helper logic where appropriate.

Do not create two divergent implementations if an existing common helper can safely support both.

---

# Microbiome page tab alignment

## 16. Current change required

The Microbiome page currently has top-level sections/tabs such as:

```text
Alpha diversity
Beta diversity
Taxonomic composition
```

Add two new tabs at the beginning:

```text
Overview
Preprocessing
```

Final tab order:

```text
Overview
Preprocessing
Alpha diversity
Beta diversity
Taxonomic composition
```

Preserve all existing Alpha diversity, Beta diversity, and Taxonomic composition functionality.

---

## 17. Microbiome Overview tab

Add an **Overview** tab analogous in purpose to the existing Metabolomics Overview tab.

The content must be adapted to microbiome data rather than copied blindly.

The tab should provide a concise summary of the active microbiome dataset.

Useful information may include:

```text
number of samples
number of microbial features
available taxonomy/feature annotation
active dataset/data version
basic data availability/context
```

Reuse existing app conventions where appropriate.

Do not introduce unrelated statistical analyses into Overview.

Do not make it P1-specific.

---

## 18. Microbiome Preprocessing tab

Add:

```text
Preprocessing
```

as a placeholder tab for now.

A simple message is sufficient, for example:

```text
Microbiome preprocessing options will be available here.
```

Do not implement a new preprocessing pipeline as part of this task.

The placeholder exists to establish the intended page architecture.

---

## 19. Preserve current Microbiome analyses

Do not alter the analytical meaning of existing:

```text
Alpha diversity
Beta diversity
Taxonomic composition
```

merely because they are now located after Overview and Preprocessing.

Existing controls, plots, statistics, and downloads should continue to work.

---

# Implementation guidance

## 20. Suggested categorical plotting model

For a categorical metadata field, the implementation can conceptually use:

```python
with_metadata = plot_df[
    plot_df[color_col].notna()
].copy()

without_metadata = plot_df[
    plot_df[color_col].isna()
].copy()
```

Plot the valid categories using the chosen qualitative palette.

Then add missing observations as a separate gray trace.

Alternatively, an explicit `Missing` categorical level is acceptable if it remains guaranteed gray and all samples stay visible.

---

## 21. Suggested continuous plotting model

For continuous metadata, explicitly separate valid and missing observations:

```python
numeric_color = pd.to_numeric(
    plot_df[color_col],
    errors="coerce",
)

with_metadata = plot_df[
    numeric_color.notna()
].copy()

without_metadata = plot_df[
    numeric_color.isna()
].copy()
```

Plot `with_metadata` using:

```python
color=color_col
color_continuous_scale="Viridis"
```

Then add `without_metadata` as a separate `go.Scatter` gray trace.

Do not normalize missing values into the continuous color range.

---

## 22. Metadata type detection

Use the actual selected metadata column to determine whether it is categorical or numeric.

Where needed:

```python
numeric = pd.to_numeric(
    series,
    errors="coerce",
)
```

Do not misclassify a categorical string field as continuous.

Do not treat numeric-looking identifiers as continuous metadata if existing helper logic marks them as identifiers.

Reuse existing metadata helper functions where appropriate.

---

## 23. Hover information

All plotted points, including missing-metadata points, should retain useful hover information such as:

```text
Sample
Patient/entity if available
PC1 / PC2 or PCoA coordinates
selected metadata value
```

For missing metadata, show:

```text
Diagnosis subtype: Missing
```

or:

```text
Drug AUC: NA
```

Do not expose internal helper fields.

---

## 24. Numeric formatting

For continuous metadata shown in:

```text
hover
color bar
annotations
```

use a maximum of two decimal places where practical.

Do not change the underlying stored values.

Counts remain integers.

---

## 25. Streamlit compatibility

Preserve:

```python
use_container_width=True
```

for Plotly charts and dataframe components where currently used.

Do not replace it with:

```python
width="stretch"
```

because that has produced compatibility errors in the current environment.

---

# Validation

## 26. Microbiome ordination tests

Test at least:

### Complete categorical metadata

```text
Color by = field available for all ordination samples
```

Confirm all points are present and properly colored.

### Incomplete categorical metadata

Example:

```text
Diagnosis subtype available for 30 / 57
```

Confirm:

- all 57 scores remain visible;
- 30 receive category colors;
- 27 are gray/Missing;
- metadata availability text says `30 / 57`;
- PERMANOVA uses only valid samples where appropriate.

---

## 27. Metabolomics ordination tests

Test continuous metadata with heavy missingness.

Example:

```text
Drug AUC available for 7 / 57
```

Confirm:

- all 57 scores remain visible;
- 7 use Viridis;
- 50 appear as gray points;
- gray points do not affect continuous color scaling;
- color bar title is correct;
- unit is included only if reliably known;
- numeric display uses at most two decimals.

---

## 28. Color consistency tests

Confirm that:

```text
categorical → high-contrast qualitative palette
continuous → Viridis
missing → neutral gray
```

is used consistently on both pages.

Confirm that changing `Color by` never reduces the number of plotted ordination scores.

---

## 29. Microbiome tab tests

Confirm final tab order:

```text
Overview
Preprocessing
Alpha diversity
Beta diversity
Taxonomic composition
```

Confirm:

- Overview renders meaningful microbiome dataset context;
- Preprocessing is placeholder-only;
- existing Alpha/Beta/Taxonomic functionality still works;
- no unrelated functionality is removed.

---

## 30. Documentation update

After implementation, update the relevant durable documentation/spec context for:

```text
Microbiome
Metabolomics
```

Record:

- metadata annotation does not subset ordination scores;
- metadata availability and ordination cohort are reported separately;
- PERMANOVA may use a smaller metadata-complete cohort;
- categorical colors use the standardized qualitative palette;
- continuous colors use Viridis;
- missing metadata are plotted in gray;
- Microbiome now contains Overview and Preprocessing tabs.

Do not rewrite unrelated documentation.
