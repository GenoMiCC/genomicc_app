# GenoMiCC Metabolite--Microbe Explorer --- Prototype Spec

## Scope

Create a new Streamlit analysis page:

**Metabolite--Microbe Explorer**

This is a prototype page for exploring metabolite measurements generated
across microbial strains/species, for example:

-   20--60 microbial strains;
-   10--30 quantified metabolites;
-   replicate measurements per strain;
-   optional connected strain/sample metadata.

The Upload & Explore workflow already accepts long- and wide-format
microbe--metabolite tables and converts them to a canonical long-format
representation. This page should use that standardized internal
representation.

This is an exploratory visualization page. Do not assume microbial
abundance values are available.

------------------------------------------------------------------------

## 1. Page purpose

The page should allow users to quickly explore:

-   how one metabolite varies across strains/species;
-   the metabolite profile of one strain/species;
-   experiment-wide metabolite--strain patterns;
-   which strains or metabolites have the highest measurements;
-   replicate variability.

If no compatible microbe--metabolite dataset is loaded, direct the user
to **Upload & Explore**.

------------------------------------------------------------------------

## 2. Input data

Use the canonical long-format representation produced during upload,
with fields equivalent to:

``` text
metabolite
measurement_value
species_or_strain
connection_id
replicate
sample_name
```

Use the confirmed mappings from Upload & Explore rather than
re-detecting the uploaded format.

Connected metadata is optional.

Do not hard-code example column names.

------------------------------------------------------------------------

## 3. Filter samples for analysis

At the top of the page, include **Filter samples for analysis**,
following the same general pattern used in the Microbiome and
Metabolomics pages.

If connected metadata exists:

-   allow filtering using metadata columns;
-   allow multiple metadata filters;
-   apply filters to all downstream tabs.

If metadata is absent:

-   core visualizations must still work;
-   do not show an error simply because metadata is unavailable.

------------------------------------------------------------------------

## 4. Analysis cohort

After filtering, show a compact summary such as:

> **Analysis cohort: 20 strains · 10 metabolites · 40 replicate
> samples**

Update these counts dynamically after filtering.

If filtering leaves no usable observations, show a clear message and
stop rendering downstream plots.

------------------------------------------------------------------------

## 5. Visualization tabs

Create five tabs:

1.  **Metabolite across strains**
2.  **Strain metabolite profile**
3.  **Heatmap**
4.  **Rankings**
5.  **Replicate variability**

Keep controls local to each tab.

------------------------------------------------------------------------

# Tab 1 --- Metabolite across strains

## Goal

Select one metabolite and inspect its concentration/intensity across
strains/species.

## Controls

Keep the controls compact:

-   **Metabolite**
-   **Strains:** All / Selected / Top N
-   **Sort:** name/original order, measurement ascending, measurement
    descending
-   strain selection or Top N value only when relevant

Add a horizontal-orientation option only if needed to keep many strain
labels readable.

## Plot

Default:

-   strain/species on x-axis;
-   measurement on y-axis;
-   one boxplot per strain/species;
-   individual replicate/sample points overlaid.

Replicate points must remain visible.

If only one valid observation exists for a strain, show the point rather
than requiring a boxplot.

For approximately 60 or more strains, keep the plot usable through
Selected/Top N, sorting, and readable label handling.

------------------------------------------------------------------------

# Tab 2 --- Strain metabolite profile

## Goal

Select one strain/species and inspect its measured metabolites.

## Controls

Keep controls minimal:

-   **Strain/species**
-   **Metabolites:** All / Selected / Top N
-   sorting where useful

## Plot

Show metabolites against their measurement values.

Keep replicate-level observations visible rather than displaying means
alone.

Use boxplots + points where multiple replicates exist, or an equivalent
compact representation.

Use horizontal orientation when metabolite labels become difficult to
read.

------------------------------------------------------------------------

# Tab 3 --- Heatmap

## Goal

Show the overall metabolite × strain measurement pattern.

## Matrix

Construct:

-   rows = metabolites;
-   columns = strains/species;
-   values = replicate-aggregated measurement.

Default replicate aggregation:

**Mean**

For the prototype, keep aggregation simple. A Mean/Median selector may
be included if straightforward.

## Display options

Provide:

-   **Raw**
-   **Log-transformed**
-   **Metabolite-wise scaled**

Metabolite-wise scaling should scale each metabolite independently
across strains so patterns can be compared despite different measurement
ranges.

Clearly distinguish transformed/scaled values from raw measurements.

Do not modify the underlying canonical data.

## Clustering

Keep hierarchical clustering within the Heatmap tab.

Provide simple controls:

-   **Cluster strains** on/off
-   **Cluster metabolites** on/off

Clustering changes ordering only.

Missing values must remain missing and must not be silently converted to
zero.

------------------------------------------------------------------------

# Tab 4 --- Rankings

## Goal

Provide a simple ranked view.

Support two modes:

### Metabolite → strains

Select a metabolite and rank strains/species by aggregated measurement.

### Strain → metabolites

Select a strain/species and rank metabolites by aggregated measurement.

## Controls

Keep controls compact:

-   direction/mode;
-   metabolite or strain selector depending on mode;
-   Top N;
-   ascending/descending.

Use median as the default ranking summary.

## Plot

Use a readable horizontal ranked bar or point plot.

Show replicate count in hover/details where practical.

Do not imply statistical significance from ranking.

------------------------------------------------------------------------

# Tab 5 --- Replicate variability

## Goal

Quickly identify strains with more or less replicate variability for a
selected metabolite.

## Controls

Use only two controls:

-   **Metabolite**
-   **Variability metric:** CV / SD

Do not add additional variability metrics for the prototype.

## Metrics

Support:

-   **Coefficient of variation (CV)**
-   **Standard deviation (SD)**

CV should only be calculated when mathematically appropriate. Avoid
misleading CV values when the mean is zero or near zero.

If fewer than two valid replicate measurements exist for a strain,
report the variability as unavailable.

## Plot

For the selected metabolite:

-   strains/species on the x-axis;
-   selected variability metric on the y-axis;
-   one bar or point per strain;
-   sort from lowest to highest variability;
-   show replicate count in hover/details.

Keep this tab intentionally simple. Do not add a variability heatmap,
replicate-range metric, or complex QC controls in the prototype.

------------------------------------------------------------------------

## 6. Species and strain identity

Do not assume that species name and strain identity are equivalent.

Use the user-confirmed strain/species mapping from Upload & Explore as
the primary grouping variable.

If both strain ID and species annotation are available, preserve both
and use a readable combined display label where useful, for example:

``` text
Bac_02 — E. coli
```

Do not automatically collapse multiple strains belonging to the same
species.

------------------------------------------------------------------------

## 7. Metadata

Metadata is optional.

When connected, use it primarily for **Filter samples for analysis** and
contextual information.

Do not make metadata mandatory for any of the five visualization tabs.

Do not add statistical comparisons between metadata groups in this
prototype.

------------------------------------------------------------------------

## 8. Measurement terminology

Do not assume every measurement is a concentration.

Values may represent:

-   concentration;
-   normalized intensity;
-   peak area;
-   another quantitative metabolite measurement.

Use the mapped measurement label/unit when available.

Otherwise use:

**Measurement value**

Do not describe these values as microbial abundance.

------------------------------------------------------------------------

## 9. Downloads

Provide a compact download for the data underlying each visualization
where straightforward.

Examples:

-   selected metabolite across strains;
-   selected strain metabolite profile;
-   heatmap matrix;
-   ranking table;
-   replicate variability table.

Downloads must respect the current metadata filters and tab selections.

Clearly distinguish raw, transformed, and scaled outputs.

------------------------------------------------------------------------

## 10. Prototype edge cases

Handle the main expected cases without overengineering:

-   no connected metadata;
-   one replicate;
-   missing replicate labels;
-   missing measurements;
-   unequal replicate numbers;
-   one strain after filtering;
-   one metabolite;
-   filtering removes all observations;
-   long strain/species labels.

Do not crash when a boxplot or variability metric cannot be calculated.

------------------------------------------------------------------------

## 11. Visual consistency

Follow the existing GenoMiCC app structure and styling.

-   Keep controls compact.
-   Avoid unnecessary scrolling.
-   Keep controls close to their corresponding plots.
-   Use readable strain/species labels.
-   Prevent legends from overlapping plots.
-   Keep the page consistent with the existing Microbiome and
    Metabolomics analysis pages.
-   Use `use_container_width=True` where appropriate for Streamlit
    tables/components.
-   Do not use `width="stretch"` or string-valued width settings for
    `st.dataframe` or similar components.

------------------------------------------------------------------------

## 12. Out of scope for the prototype

Do not add:

-   microbe--metabolite correlation analysis;
-   SparCC;
-   Joint-RPCA;
-   PERMANOVA;
-   differential analysis;
-   significance testing;
-   network analysis;
-   microbial abundance inference.

Keep this page focused on descriptive visualization and simple replicate
QC.

------------------------------------------------------------------------

## 13. Acceptance criteria

The prototype is complete when:

1.  **Metabolite--Microbe Explorer** exists as a separate analysis page.
2.  It uses the canonical long-form data produced by Upload & Explore.
3.  Originally long and originally wide uploads behave equivalently
    downstream.
4.  Metadata filtering works when metadata exists.
5.  The page works without metadata.
6.  Analysis-cohort counts update after filtering.
7.  A selected metabolite can be shown across strains using boxplots
    plus replicate points.
8.  A selected strain can be explored across metabolites.
9.  A metabolite × strain heatmap is available with Raw,
    Log-transformed, and Metabolite-wise scaled views.
10. Heatmap clustering can be toggled for strains and metabolites.
11. Rankings work in both directions.
12. Replicate variability provides only CV and SD for a selected
    metabolite.
13. Variability is unavailable when fewer than two valid replicates
    exist.
14. Missing values are not silently converted to zero.
15. Existing GenoMiCC pages and upload behavior are not broken.
