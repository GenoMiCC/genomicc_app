# Data Explorer Simplification and Help Page Specification

**Status:** Active\
**Scope:** Data Explorer, new Help & Data Guide page, related
documentation

## Purpose

Simplify **Data Explorer** into a concise, clinically readable overview
of the active dataset. Move technical inspection, detailed metadata
reference information, dataframe previews, identifiers, and
implementation notes to a new **Help & Data Guide** page.

The Data Explorer should primarily answer:

-   What data are available?
-   What metadata are present?
-   What analyses are available?

Do not unnecessarily change dataset discovery or downstream analysis
logic.

## 1. Remove sample filtering

Remove the entire **Filter samples for analysis** section from Data
Explorer.

Data Explorer should no longer be responsible for downstream sample
subsetting. If this UI currently writes session state used elsewhere,
inspect dependencies and remove the page-specific filtering behavior
without breaking unrelated analysis pages.

## 2. Target Data Explorer structure

The main page should contain:

``` text
Dataset structure
Available analyses
Metadata overview
```

Keep essential active-project/dataset context. Avoid technical dataframe
previews, schema/debug information, and long tables.

## 3. Dataset structure

Preserve the existing dynamic Dataset structure visualization.

-   Derive it from the active dataset.
-   Show only relevant available data/files.
-   Preserve dynamic repository/dataset discovery.
-   Do not hard-code P1.
-   Do not move this section to Help.

## 4. Available analyses

Preserve the existing Available analyses section/tree.

It should continue to reflect analyses supported by modalities actually
available in the active dataset. Do not move it to Help.

## 5. Replace Metadata summary table with visual Metadata overview

Remove the current table-based Metadata summary from Data Explorer.

Replace it with:

``` text
Metadata overview
```

The section should dynamically summarize available **Clinical metadata**
and **Sample metadata**.

### Categorical metadata

For suitable categorical columns, use compact pie/donut charts.

Examples only:

``` text
Sex
Disease stage
Diagnosis subtype
Cancer location
Treatment group
Sample type
Sampling stage
```

Each mini-chart should show the metadata field name, category
composition, counts and/or proportions, and missingness where relevant.

Arrange charts in a responsive grid, approximately 3--4 per row on wide
screens where practical. Keep charts compact.

### Numeric metadata

Do not use pie charts for continuous numeric variables.

Prefer:

-   continuous numeric → histogram/distribution;
-   small discrete numeric → compact bar chart;
-   genuinely temporal/ordered variable → line plot only when
    scientifically meaningful.

Examples:

``` text
Age → histogram
BMI → histogram
Drug AUC → histogram
Clinical score → histogram/bar distribution
```

Do not use line plots merely because a variable is numeric.

### Excluded metadata fields

Do not visualize technical or uninformative fields such as:

``` text
patient/sample/stool IDs
experiment/pair/project/dataset IDs
filenames
join keys
internal helper/index fields
constant or effectively constant columns
```

Reuse existing categorical/numeric metadata helper logic where
appropriate.

### Missing values

For categorical metadata, represent missing observations as `Missing`
where appropriate.

For numeric metadata, never convert missing values to zero. Exclude them
from the distribution if needed and show a concise missing-count caption
such as `3 missing`.

## 6. Keep Data Explorer compact

Preferred page flow:

``` text
Dataset structure
        ↓
Available analyses
        ↓
Metadata overview
```

Reduce unnecessary scrolling. Detailed technical information should
remain accessible through Help rather than being deleted.

## 7. Add Help & Data Guide

Add a new Streamlit page as the **last page in app navigation**.

Preferred title:

``` text
Help & Data Guide
```

`Help` is acceptable only if it better fits the existing navigation
convention.

Suggested structure:

``` text
Help & Data Guide

About the data structure
Metadata reference
Dataset contents & previews
Common identifiers
Technical notes
```

The page must remain generic across GenoMiCC datasets.

## 8. Move detailed Metadata summary to Help

Move the existing detailed/table-based Metadata summary content to Help
under a heading such as:

``` text
Metadata reference
```

or:

``` text
Metadata fields and structure
```

Do not duplicate the full detailed summary on Data Explorer. Data
Explorer gets the new visual overview; Help gets the technical
reference.

## 9. Move "Explore this dataset" to Help

Remove the entire **Explore this dataset** section from Data Explorer
and relocate its useful functionality to Help.

This includes:

-   dataframe/file head previews;
-   dataframe preview tabs;
-   dimensions/file information;
-   common identifier expander;
-   related technical dataset-inspection content.

Use a Help heading such as:

``` text
Dataset contents & previews
```

Preserve useful functionality.

For dataframe previews, keep:

``` python
use_container_width=True
```

Do not replace it with:

``` python
width="stretch"
```

## 10. Common identifiers

Move the existing common-identifier functionality to Help, either within
Dataset contents & previews or under:

``` text
Common identifiers
```

Continue generating it dynamically from the active dataset.

## 11. Move References & visual resources to Help

Remove **References & visual resources** from Data Explorer.

Move useful content to Help under a low-prominence section such as
**Technical notes**.

Shorten the current statement to something like:

> Dataset structure visualizations are generated dynamically from the
> active dataset metadata using app-local components.

Do not give this note excessive prominence.

## 12. Reuse existing functionality

Do not duplicate substantial Data Explorer implementation inside Help.

Where practical, reuse/extract shared rendering helpers for:

-   dataframe previews;
-   metadata reference tables;
-   common identifier summaries;
-   other dataset-inspection components.

Avoid an unrelated large refactor.

## 13. Generic cross-dataset behavior

Do not make either page P1-specific.

Support:

-   clinical + sample metadata;
-   clinical metadata only;
-   sample metadata only;
-   absent metadata sources;
-   microbiome + metabolomics;
-   `NA`/`NaN`.

Only show information supported by the active dataset. Do not show
placeholder modalities that are absent.

## 14. Navigation

Add **Help & Data Guide** as the final page.

Do not otherwise reorder existing pages unless technically required.

## 15. Documentation

After implementation, update at minimum:

``` text
docs/CURRENT_APP_STATE.md
docs/SPEC_INDEX.md
```

Update the Data Explorer page documentation under `docs/pages/` and
create a Help & Data Guide page-context document.

Record that:

-   Data Explorer is now a concise dataset overview;
-   sample filtering was removed from Data Explorer;
-   metadata are summarized visually;
-   detailed metadata reference moved to Help;
-   dataframe previews and common identifiers moved to Help;
-   technical Data Explorer notes moved to Help.

Do not modify unrelated documentation.

## 16. Validation

### Data Explorer

Confirm it no longer contains:

``` text
Filter samples for analysis
Explore this dataset
References & visual resources
```

Confirm its principal sections are:

``` text
Dataset structure
Available analyses
Metadata overview
```

### Metadata overview

Test:

-   two-level categorical metadata;
-   multi-level categorical metadata;
-   missing categorical metadata;
-   continuous numeric metadata;
-   discrete numeric metadata;
-   missing numeric metadata;
-   constant/uninformative columns;
-   identifier columns that should be excluded.

Confirm charts remain compact and readable.

### Help & Data Guide

Verify:

-   dataframe previews still work;
-   previews use `use_container_width=True`;
-   common identifiers remain available;
-   detailed metadata reference remains available;
-   technical notes are present but unobtrusive;
-   content responds to the active dataset.

### Cross-dataset behavior

Test:

-   clinical + sample metadata;
-   only one metadata type;
-   microbiome + metabolomics;
-   datasets containing `NA`/`NaN`.

### Navigation

Confirm Help & Data Guide is the final page.

## 17. Final division of responsibility

### Data Explorer

**What is in this dataset?**

Provide a concise, visual, clinically readable overview.

### Help & Data Guide

**How is this dataset structured, and how can I inspect it in detail?**

Provide technical/reference information, dataframe previews, metadata
details, identifiers, and implementation notes.

Do not remove useful technical functionality merely to simplify Data
Explorer; relocate it to Help.
