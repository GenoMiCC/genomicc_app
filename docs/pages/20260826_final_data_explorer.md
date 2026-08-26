# Data Explorer Page Context

**Status:** Active page context\
**File:** `pages/1_Data_Explorer.py`

## Purpose

Data Explorer is the concise, visual overview of the active GenoMiCC
dataset.

It should primarily answer:

-   What data are available?
-   What metadata are present?
-   What analyses are available?

The page remains catalogue-driven and generic across datasets. It should
preserve the active project/dataset context required by downstream
pages, but it should no longer act as the main technical inspection or
sample-filtering page.

Detailed metadata reference information, dataframe previews,
identifiers, table-structure information, and implementation notes
belong in **Help & Data Guide**.

------------------------------------------------------------------------

## 1. Target page structure

The principal Data Explorer sections should be:

``` text
Dataset structure
Available analyses
Metadata overview
```

Keep essential active-project/dataset selection context above these
sections where required.

Avoid technical dataframe previews, schema/debug information, long
reference tables, and downstream sample-filtering controls on this page.

Preferred flow:

``` text
Active project / dataset
        ↓
Dataset structure
        ↓
Available analyses
        ↓
Metadata overview
```

------------------------------------------------------------------------

## 2. Data discovery and active dataset context

Preserve the existing dynamic dataset-discovery behavior.

-   Discover registered/example datasets through the existing catalogue
    logic.
-   Continue reading file roles from dataset YAML manifests.
-   Keep project and dataset selection dynamic.
-   Do not hard-code P1 or any fixed project.
-   Only show information supported by the active dataset.
-   Do not show placeholder modalities or metadata sources that are
    absent.
-   Preserve the active project and dataset session-state context needed
    by downstream pages.

Relevant identifiers include:

``` text
dataset_id
project_id
```

The page should remain compatible with datasets containing:

-   clinical + sample metadata;
-   clinical metadata only;
-   sample metadata only;
-   microbiome + metabolomics;
-   other registered modalities;
-   `NA` / `NaN`.

------------------------------------------------------------------------

## 3. Dataset structure

Preserve the existing dynamic **Dataset structure** visualization.

Requirements:

-   derive the structure from the active dataset;
-   show only available/relevant files and data types;
-   preserve dynamic repository/dataset discovery;
-   do not hard-code P1;
-   keep the visualization on Data Explorer;
-   do not move this section to Help.

The visualization should continue using the existing app-local
dataset-structure components.

------------------------------------------------------------------------

## 4. Available analyses

Preserve the existing **Available analyses** section/tree.

It should dynamically reflect analyses supported by the modalities
actually present in the active dataset.

Requirements:

-   keep it on Data Explorer;
-   do not hard-code analyses around P1;
-   do not show analyses requiring absent data layers;
-   preserve the existing analysis-tree/component behavior unless a
    small adjustment is needed for the simplified page.

------------------------------------------------------------------------

## 5. Metadata overview

Replace the old table-based Metadata summary on Data Explorer with a
visual:

``` text
Metadata overview
```

The overview should summarize available **Clinical metadata** and
**Sample metadata** separately.

Expected structure:

``` text
Metadata overview

Clinical metadata

[mini-chart] [mini-chart] [mini-chart] [mini-chart]
[mini-chart] [mini-chart] [mini-chart] [mini-chart]
...

Sample metadata

[mini-chart] [mini-chart] [mini-chart] [mini-chart]
...
```

Use a responsive four-column layout where practical.

Keep:

``` python
use_container_width=True
```

Do not use:

``` python
width="stretch"
```

### 5.1 Show all meaningful metadata fields

Do not limit the overview to a preferred first eight fields.

Show all meaningful detected metadata fields.

Conceptually:

``` python
fields = sorted(
    [*categorical_fields, *numeric_fields],
    key=lambda column: display_label(column).lower(),
)
```

Do not truncate with:

``` python
[:8]
```

It is acceptable for the Metadata overview to contain multiple rows when
many useful metadata variables exist.

If the old `PREFERRED_METADATA_FIELDS` / `metadata_column_score()`
mechanism becomes unused, search for other dependencies and remove dead
code.

### 5.2 Technical and uninformative fields

Do not visualize identifiers, filenames, join keys, helper/index fields,
or constant/effectively constant columns.

Use deliberate identifier detection rather than broad substring
matching.

Examples of fields normally excluded:

``` text
patient_id
sample_id
stool_sample_id
donor_id
pair_id
experiment_id
project_id
dataset_id
feature_id
filename
file_name
file_path
path
uuid
hash
index
url
```

Also exclude normalized names ending in:

``` text
_id
```

Do not exclude legitimate metadata merely because its name contains a
short substring such as `id`.

Skip:

-   entirely missing columns;
-   constant columns;
-   effectively uninformative columns.

For nonnumeric categorical candidates, a reasonable upper bound such as
30 unique non-missing values may be used to prevent identifier-like
free-text fields from becoming mini-charts.

------------------------------------------------------------------------

## 6. Categorical metadata visualization

Use compact categorical summaries.

### Chart selection

``` text
2–5 categories → donut chart
6+ categories → horizontal bar chart
```

Do not force high-cardinality categorical variables into unreadable
donut charts.

### Donut charts

Use a consistent figure size and explicit donut domain so legends do not
substantially change the donut diameter between metadata fields.

A suitable implementation direction is:

``` python
fig.update_traces(
    domain={
        "x": [0.12, 0.88],
        "y": [0.24, 0.96],
    },
    textposition="inside",
    textinfo="percent",
)
```

Keep figures compact, approximately:

``` text
height ≈ 250 px
```

A horizontal legend below the donut is preferred where practical.

Each chart should communicate:

-   metadata field name;
-   category composition;
-   counts and/or proportions;
-   missingness.

### Higher-cardinality categorical variables

For 6 or more categories, use a horizontal bar chart.

Sort categories in a readable order and allow the figure height to grow
modestly with the number of categories.

Do not show a redundant legend when category labels are already present
on the axis.

### Missing categorical metadata

Represent missing categorical observations explicitly as:

``` text
Missing
```

Handle values such as actual nulls, empty strings, `nan`, and `NaT`
consistently.

### Percentage formatting

Keep percentages concise.

Use no more than two decimal places when custom percentage formatting is
needed.

Examples:

``` text
52%
52.6%
52.63%
```

Avoid:

``` text
52.6315789%
```

Counts remain integers.

------------------------------------------------------------------------

## 7. Numeric metadata visualization

Numeric metadata must be treated according to the nature and amount of
the data, not merely the number of unique values.

Do **not** use the older rule:

``` python
if unique_count <= 8:
    # exact-value count bar
```

for all numeric metadata.

A sparse continuous measurement such as Drug AUC should not become a
count bar merely because only a few observations exist.

### General strategy

``` text
Sparse continuous numeric measurement
    → horizontal strip/dot plot

Well-populated continuous numeric measurement
    → horizontal box plot + individual points

Genuinely discrete/count-like numeric variable
    → compact count bar chart
```

Do not use a generic line plot.

A line plot is appropriate only when there is a scientifically
meaningful ordered/time x-axis.

Examples of continuous measurements include:

``` text
Age
BMI
Drug AUC
Drug concentration
laboratory measurements
clinical measurements
continuous clinical scores
```

### Sparse continuous fields

For sparse continuous measurements, show the original observations
directly.

A horizontal strip plot is suitable:

``` python
plot_data = pd.DataFrame(
    {
        column: valid,
        "_row": "",
    }
)

fig = px.strip(
    plot_data,
    x=column,
    y="_row",
)
```

Suggested styling:

``` python
fig.update_traces(
    jitter=0.15,
    marker={"size": 8},
)

fig.update_yaxes(
    showticklabels=False,
    title=None,
)
```

The y-axis has no scientific meaning and should be hidden.

### Populated continuous fields

For continuous variables with enough observations to summarize a
distribution, use a horizontal box plot with individual points.

For example:

``` python
fig = px.box(
    plot_data,
    x=column,
    points="all",
)

fig.update_traces(
    jitter=0.25,
    pointpos=0,
)
```

The mini-chart should communicate:

-   distribution;
-   median;
-   spread;
-   individual measurements;
-   potential extreme observations.

Keep it descriptive rather than inferential.

### Discrete numeric fields

A count bar chart remains appropriate when the numeric values genuinely
represent discrete/count-like states.

Do not infer discreteness solely from low unique count.

If the distinction cannot be inferred safely, prefer showing the
observed numeric distribution rather than exact-value counts.

Do not hard-code Drug AUC or any other individual field.

------------------------------------------------------------------------

## 8. Numeric units

Display measurement units wherever the application has a reliable source
for them.

Examples:

``` text
Drug AUC (mg·h/L)
Drug Concentration (mg/L)
BMI (kg/m²)
Age (years)
```

Units may appear in the chart title or numeric axis label.

Do not guess units.

Use units only when available from:

-   metadata/schema information;
-   an existing application unit mapping;
-   a reliable annotation associated with the metadata variable.

If no reliable unit exists, show only the field label.

Reuse an existing unit/annotation utility if available. Do not create a
second competing unit system.

A helper may be used if needed:

``` python
def metadata_display_label(
    column: str,
    unit: str | None = None,
) -> str:
    label = display_label(column)

    if unit:
        return f"{label} ({unit})"

    return label
```

------------------------------------------------------------------------

## 9. Numeric display formatting

All **displayed** numeric metadata values in Metadata overview should
use a maximum of two decimal places.

This applies to:

-   hover values;
-   numeric axis ticks;
-   displayed point values;
-   bar labels where used;
-   legends;
-   annotations;
-   numeric summary text.

Examples:

``` text
27.42817 → 27.43
4.00000  → 4
12.5000  → 12.5
0.12677  → 0.13
```

Do not force unnecessary trailing zeros.

Counts remain integers:

``` text
42 records
50 missing
```

Do not modify or round the stored dataframe values. Formatting is
display-only.

A shared helper is preferred:

``` python
def format_metadata_number(value) -> str:
    if pd.isna(value):
        return "NA"

    value = float(value)

    if value.is_integer():
        return f"{value:.0f}"

    return f"{value:.2f}".rstrip("0").rstrip(".")
```

### Hover formatting

Do not expose excessive raw precision through Plotly hover.

Where useful, create a display-only value and pass it through
`custom_data`.

Expected hover:

``` text
Drug AUC (mg·h/L): 27.43
```

not:

``` text
Drug AUC: 27.428173827
```

### Axis formatting

Restrict numeric axis labels to at most two decimals.

Where compatible with the installed Plotly version:

``` python
fig.update_xaxes(
    tickformat=".2~f",
)
```

If unsupported, use another tested Plotly formatting approach with
equivalent visual behavior.

------------------------------------------------------------------------

## 10. Missing numeric metadata

Never convert missing numeric metadata to zero.

Calculate missingness explicitly:

``` python
missing_count = int(values.isna().sum())
```

Exclude missing observations from the numeric distribution and show a
concise subtitle/caption when missing values exist.

Example:

``` text
Drug AUC
50 missing
```

Missing records should not appear as artificial zero-valued
observations.

------------------------------------------------------------------------

## 11. Clinical and Sample metadata remain separate

Do not merge Clinical metadata and Sample metadata for the visual
overview.

Render them as separate subsections:

``` text
Clinical metadata
<visual summaries>

Sample metadata
<visual summaries>
```

This separation is intentional even if the two tables can be linked
elsewhere for analysis.

------------------------------------------------------------------------

## 12. Remove sample filtering from Data Explorer

Remove the entire:

``` text
Filter samples for analysis
```

section from Data Explorer.

Data Explorer should no longer be responsible for downstream sample
subsetting.

If the current filtering UI writes session state used by downstream
pages, inspect those dependencies and remove the Data-Explorer-specific
filtering behavior without breaking unrelated analysis pages.

The simplified Data Explorer should therefore no longer expose the old
filtering controls such as:

-   dynamic metadata filter rows;
-   filter-column selectors;
-   filter-value sliders/multiselects;
-   reset-filter controls.

Do not retain obsolete filtering state merely because it existed in the
earlier page design.

------------------------------------------------------------------------

## 13. Data ready for analysis

Earlier Data Explorer versions included a **Data ready for analysis**
section with selected-cohort coverage, sample-level/reference-table
classification, and multi-omics intersections.

The latest simplified Data Explorer design removes this section from the
principal page structure.

Therefore, do **not** retain **Data ready for analysis** as a main Data
Explorer section.

The earlier requirements for:

-   selected-cohort summary;
-   row highlighting by sample coverage;
-   sample-level vs reference-table classification;
-   analysis-specific overlap summaries;
-   automatic cohort registration;

are superseded for this simplified Data Explorer page.

If any of this information remains technically necessary elsewhere in
the application, preserve or reuse the underlying helper logic where
needed rather than keeping the old Data Explorer UI.

Do not reintroduce sample filtering solely to support this retired
section.

------------------------------------------------------------------------

## 14. Move detailed inspection to Help & Data Guide

Add a new Streamlit page as the **last page in app navigation**.

Preferred title:

``` text
Help & Data Guide
```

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

### Metadata reference

Move the existing detailed/table-based Metadata summary from Data
Explorer to Help.

Do not duplicate the full technical metadata table on Data Explorer.

### Dataset contents & previews

Remove the old:

``` text
Explore this dataset
```

section from Data Explorer and relocate its useful functionality to
Help.

This includes:

-   dataframe/file head previews;
-   dataframe preview tabs;
-   dimensions/file information;
-   related technical dataset-inspection content.

For dataframe previews, keep:

``` python
use_container_width=True
```

Do not use:

``` python
width="stretch"
```

### Common identifiers

Move the existing common-identifier functionality to Help.

Continue generating it dynamically from the active dataset.

### Table structure detection

Keep:

``` python
detect_table_structure(...)
```

for technical Help-page use.

It may continue distinguishing broad structures such as:

``` text
Annotation / lookup table
Tidy sample-feature-value table
Wide abundance / feature matrix
Sample-level metadata table
General processed table
```

and identifying common sample/feature identifiers where available.

Do not show this technical classification prominently on the simplified
Data Explorer page.

### Technical notes

Remove **References & visual resources** from Data Explorer.

Move useful content to a low-prominence Help section such as **Technical
notes**.

A concise statement is sufficient:

> Dataset structure visualizations are generated dynamically from the
> active dataset metadata using app-local components.

------------------------------------------------------------------------

## 15. Reuse existing functionality

Do not duplicate substantial Data Explorer implementation inside Help.

Where practical, reuse or extract shared rendering helpers for:

-   dataframe previews;
-   metadata reference tables;
-   common identifier summaries;
-   table-structure detection;
-   other dataset-inspection components.

Avoid a large unrelated refactor.

------------------------------------------------------------------------

## 16. Session state

Preserve session state required to propagate the active project and
dataset.

At minimum, retain the appropriate active context such as:

``` text
selected_project_id
selected_dataset_id
```

The previous Data Explorer context also wrote filtering/cohort state
such as:

``` text
selected_sample_ids
active_sample_filters
analysis_filter_rows
analysis_filter_column_*
analysis_filter_value_*
```

Because sample filtering is now removed from Data Explorer, audit these
states rather than preserving them automatically.

Requirements:

-   remove Data-Explorer-specific filter state if it is no longer
    needed;
-   do not break downstream pages that legitimately manage their own
    cohort/subsetting;
-   avoid maintaining two competing models of cohort activation.

------------------------------------------------------------------------

## 17. Generic cross-dataset behavior

Do not make Data Explorer or Help P1-specific.

Support gracefully:

-   clinical + sample metadata;
-   clinical metadata only;
-   sample metadata only;
-   absent metadata sources;
-   microbiome + metabolomics;
-   other registered data layers;
-   `NA` / `NaN`;
-   datasets with few metadata variables;
-   datasets with many metadata variables.

Only render sections and information supported by the active dataset.

------------------------------------------------------------------------

## 18. Design principles

### Data Explorer

Data Explorer answers:

> **What is in this dataset?**

It should be concise, visual, clinically readable, and focused on:

``` text
dataset structure
available analyses
metadata composition
```

### Help & Data Guide

Help answers:

> **How is this dataset structured, and how can I inspect it in
> detail?**

It contains:

``` text
technical/reference metadata
dataframe previews
identifiers
table structure
implementation notes
```

Do not delete useful technical functionality merely to simplify Data
Explorer; relocate it to Help where appropriate.

### Metadata overview

The overview is descriptive.

Communicate:

``` text
category composition
record counts
missing counts
numeric distributions
observed measurements
measurement units where available
```

Do not add:

-   statistical tests;
-   confidence intervals;
-   regression;
-   inferential analysis.

------------------------------------------------------------------------

## 19. Documentation updates

After implementation, update at minimum:

``` text
docs/CURRENT_APP_STATE.md
docs/SPEC_INDEX.md
```

Update the Data Explorer page documentation under `docs/pages/` and
create/update a Help & Data Guide page-context document.

Record that:

-   Data Explorer is now a concise dataset overview;
-   sample filtering was removed from Data Explorer;
-   metadata are summarized visually;
-   all meaningful metadata fields are shown;
-   detailed metadata reference moved to Help;
-   dataframe previews and common identifiers moved to Help;
-   table-structure detection is retained for Help;
-   technical Data Explorer notes moved to Help.

Do not modify unrelated documentation.

------------------------------------------------------------------------

## 20. Validation

### Data Explorer structure

Confirm Data Explorer contains the principal sections:

``` text
Dataset structure
Available analyses
Metadata overview
```

Confirm it no longer contains:

``` text
Filter samples for analysis
Explore this dataset
References & visual resources
Data ready for analysis
```

### Metadata field selection

Confirm:

-   all meaningful metadata fields appear;
-   the old `[:8]` limit is gone;
-   technical IDs are excluded;
-   legitimate fields are not excluded merely because their names
    contain `id`;
-   constant and empty columns are omitted.

### Categorical metadata

Test:

-   binary categorical field;

-   3--5 category field;

-   5 category field;

-   missing categorical values.

Confirm:

-   2--5 categories use compact donuts;
-   6+ categories use horizontal bars;
-   donut sizes remain broadly consistent;
-   legends do not dramatically shrink one donut relative to another;
-   missing values remain explicit;
-   counts are integers;
-   percentages are concise.

### Sparse continuous numeric field

Test a sparse continuous field such as Drug AUC.

Confirm:

-   it does not become a meaningless exact-value count chart;
-   individual observed values are visible;
-   there is no meaningless record-count y-axis;
-   missing count is shown;
-   unit appears only if reliably available;
-   hover values use at most two decimals.

### Populated continuous numeric field

Test fields such as:

``` text
Age
BMI
Drug concentration
```

Confirm:

-   the distribution is understandable;
-   box + individual points are shown where appropriate;
-   axis and hover values use at most two decimals;
-   units appear where reliably available.

### Discrete numeric field

Confirm genuinely discrete/count-like numeric variables can still use a
compact count bar chart.

### Missing numeric data

Confirm:

-   missing values are not converted to zero;
-   missing counts remain integer counts.

### Numeric formatting

Verify examples such as:

``` text
27.42817 → 27.43
12.5000  → 12.5
4.0000   → 4
```

Confirm underlying dataframe precision remains unchanged.

### Help & Data Guide

Verify:

-   dataframe previews still work;
-   previews use `use_container_width=True`;
-   common identifiers remain available;
-   detailed metadata reference remains available;
-   `detect_table_structure()` remains available for dataset inspection;
-   technical notes are present but unobtrusive;
-   content responds dynamically to the active dataset.

### Cross-dataset behavior

Test:

-   clinical + sample metadata;
-   clinical metadata only;
-   sample metadata only;
-   microbiome + metabolomics;
-   datasets containing `NA` / `NaN`;
-   datasets with many metadata fields.

### Navigation

Confirm **Help & Data Guide** is the final page.

------------------------------------------------------------------------

## 21. Final expected Data Explorer

The page should approximately read:

``` text
Data Explorer

[Project / Dataset context]

Dataset structure
<dynamic dataset structure visualization>

Available analyses
<dynamic analysis tree>

Metadata overview

Clinical metadata
[donut] [donut] [bar] [box/points]
[donut] [strip] [box/points] [...]

Sample metadata
[donut] [donut] [bar] [donut]
[box/points] [...]
```

The result should remain dynamic, compact, and generic across GenoMiCC
datasets while providing substantially better visual metadata summaries
and moving technical inspection to **Help & Data Guide**.
