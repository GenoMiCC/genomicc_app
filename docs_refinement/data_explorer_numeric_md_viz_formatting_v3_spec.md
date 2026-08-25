# Data Explorer Numeric Metadata Visualization and Formatting Specification

**Status:** Active  
**Scope:** Data Explorer → Metadata overview → numeric metadata mini-plots  
**Primary goal:** Make numeric metadata summaries descriptive, interpretable, unit-aware, and visually concise.

---

## 1. Purpose

Refine the numeric metadata visualizations in **Data Explorer → Metadata overview**.

This specification adds three related changes:

1. sparse continuous measurements such as Drug AUC should no longer use exact-value count bars;
2. units should be displayed wherever a reliable unit is available;
3. displayed numeric values should use a maximum of two decimal places.

These requirements apply generically to numeric metadata. Drug AUC is only an example.

Do not alter the underlying stored numeric precision. All formatting changes are display-only.

---

## 2. Problem with the current Drug AUC plot

The existing logic may use:

```python
if unique_count <= 8:
    # count bar chart
```

for numeric metadata.

For a continuous measurement such as Drug AUC, this creates a bar for each exact observed value.

The Y-axis then represents:

```text
number of records having exactly that numeric value
```

For sparse continuous measurements, most exact values occur once, so the Y-axis is typically `1` and the visualization provides little useful information.

Do not choose the chart type only from the number of unique numeric values.

---

## 3. Numeric visualization strategy

Use the following general behavior:

```text
Sparse continuous numeric measurement
    → horizontal strip/dot plot

Well-populated continuous numeric measurement
    → horizontal box plot + individual points

Genuinely discrete/count-like numeric variable
    → count bar chart
```

Do not use a line plot for generic metadata distributions.

A line plot should only be used when there is a meaningful ordered/time x-axis.

Examples of continuous measurements include:

```text
Drug AUC
Drug concentration
BMI
Age
laboratory measurements
clinical measurements
continuous clinical scores
```

These should not become exact-value count bars merely because only a few observations are available.

---

## 4. Sparse continuous numeric data

For sparse continuous measurements, show the original observed values directly.

A simple implementation can use a horizontal strip plot:

```python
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

```python
fig.update_traces(
    jitter=0.15,
    marker={"size": 8},
)
```

The Y-axis has no scientific meaning in this plot, so hide it:

```python
fig.update_yaxes(
    showticklabels=False,
    title=None,
)
```

The X-axis represents the actual measurement.

For example:

```text
Drug AUC

        ●
  ●          ●
             ●     ●
────────────────────────────
        actual AUC value
```

Each point represents an observed metadata record.

---

## 5. Continuous numeric data with sufficient observations

For a continuous variable with enough observations to summarize a distribution, use a horizontal box plot with individual points.

Suggested:

```python
plot_data = pd.DataFrame({column: valid})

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

This should provide:

- the distribution;
- median;
- spread;
- individual measurements;
- potential extreme observations.

Keep the plot compact because this is a metadata overview rather than a statistical-analysis page.

---

## 6. Discrete numeric variables

A bar chart may still be used when the numeric values genuinely represent discrete categories/count-like states.

Do not infer that a numeric variable is discrete solely because:

```text
unique_count <= 8
```

Where the distinction cannot be inferred safely, prefer showing the observed numeric distribution rather than an exact-value count chart.

Do not hard-code Drug AUC specifically.

---

## 7. Missing numeric metadata

Continue handling missing data explicitly.

Calculate:

```python
missing_count = int(values.isna().sum())
```

Do not convert missing metadata to zero.

When missing records exist, show a concise subtitle such as:

```text
Drug AUC
50 missing
```

Missing records do not need to appear as artificial zero-valued points.

---

## 8. Show units wherever reliably available

Numeric figures should display the associated measurement unit wherever the app has a reliable source for that unit.

Preferred display examples:

```text
Drug AUC (mg·h/L)
Drug Concentration (mg/L)
BMI (kg/m²)
Age (years)
```

The unit can appear in the figure title or numeric axis label.

Prefer a compact title such as:

```text
Drug AUC (mg·h/L)
```

where practical.

### Important

Do not guess scientific units.

Use units only if they are available from:

- metadata/schema information;
- an existing unit mapping already maintained by the application;
- a reliable column/annotation associated with the metadata variable.

If no reliable unit exists, show only:

```text
Drug AUC
```

rather than inventing one.

Reuse an existing unit/annotation utility if the app already has one.

---

## 9. Suggested display-label helper

A helper may be added if useful:

```python
def metadata_display_label(
    column: str,
    unit: str | None = None,
) -> str:
    label = display_label(column)

    if unit:
        return f"{label} ({unit})"

    return label
```

Do not create a second competing unit system if unit handling already exists elsewhere in the app.

---

## 10. Maximum two decimal places

All **displayed** numeric metadata values in this overview should use a maximum of two decimal places.

This applies to:

- hover values;
- x-axis/y-axis numeric ticks;
- numeric point values where displayed;
- bar labels if shown;
- legends;
- annotations;
- numeric summary text.

Examples:

```text
27.42817 → 27.43
4.00000  → 4
12.5000  → 12.5
0.12677  → 0.13
```

Do not force trailing zeros unnecessarily.

Counts remain integers:

```text
42 records
50 missing
```

Do not display:

```text
42.00 records
50.00 missing
```

---

## 11. Suggested number-format helper

Use a common formatting helper rather than implementing decimal formatting differently in each chart.

Suggested:

```python
def format_metadata_number(value) -> str:
    if pd.isna(value):
        return "NA"

    value = float(value)

    if value.is_integer():
        return f"{value:.0f}"

    return f"{value:.2f}".rstrip("0").rstrip(".")
```

This is display formatting only.

Do not round or overwrite the dataframe values.

---

## 12. Hover formatting

Do not rely on raw Plotly formatting if it exposes excessive precision.

For strip/box plots, create a display value where useful:

```python
plot_data["_display_value"] = plot_data[column].map(
    format_metadata_number
)
```

Then use this value in `custom_data`.

Example:

```python
fig.update_traces(
    customdata=plot_data[["_display_value"]],
    hovertemplate=(
        f"{metadata_display_label(column, unit)}: "
        "%{customdata[0]}"
        "<extra></extra>"
    ),
)
```

Expected hover:

```text
Drug AUC (mg·h/L): 27.43
```

rather than:

```text
Drug AUC: 27.428173827
```

If no unit is available:

```text
Drug AUC: 27.43
```

---

## 13. Numeric axis formatting

Restrict numeric axis labels to at most two decimals.

Where supported by the installed Plotly version, use:

```python
fig.update_xaxes(
    tickformat=".2~f",
)
```

If this formatting syntax is not compatible with the installed Plotly version, use another tested Plotly formatting approach that achieves the same visual result.

Do not change the underlying data values merely to format the axis.

---

## 14. Categorical percentages

The same concise formatting principle applies to categorical metadata summaries.

Counts must remain integers.

Percentage labels in donut charts should not display unnecessary precision.

Use at most two decimal places for percentages if custom formatting is needed.

Examples:

```text
52%
52.6%
52.63%
```

Avoid excessive output such as:

```text
52.6315789%
```

If Plotly's current default percentage formatting is already concise and readable, it can remain unchanged.

---

## 15. Suggested numeric_chart() direction

Refactor the existing `numeric_chart()` toward the following structure.

The exact sparse/continuous decision can reuse the existing data characteristics, but avoid treating every small-unique-count variable as discrete.

Suggested implementation pattern:

```python
def numeric_chart(
    metadata: pd.DataFrame,
    column: str,
    unit: str | None = None,
):
    values = pd.to_numeric(
        metadata[column],
        errors="coerce",
    )

    valid = values.dropna()
    missing_count = int(values.isna().sum())

    if valid.empty:
        return None

    label = metadata_display_label(
        column,
        unit,
    )

    n_valid = len(valid)

    # Sparse numeric measurements:
    # show actual observations rather than exact-value counts.
    if n_valid <= 12:
        plot_data = pd.DataFrame(
            {
                column: valid,
                "_row": "",
            }
        )

        plot_data["_display_value"] = (
            plot_data[column]
            .map(format_metadata_number)
        )

        fig = px.strip(
            plot_data,
            x=column,
            y="_row",
        )

        fig.update_traces(
            jitter=0.15,
            marker={"size": 8},
            customdata=plot_data[
                ["_display_value"]
            ],
            hovertemplate=(
                f"{label}: "
                "%{customdata[0]}"
                "<extra></extra>"
            ),
        )

        fig.update_yaxes(
            showticklabels=False,
            title=None,
        )

    else:
        plot_data = pd.DataFrame(
            {
                column: valid,
            }
        )

        plot_data["_display_value"] = (
            plot_data[column]
            .map(format_metadata_number)
        )

        fig = px.box(
            plot_data,
            x=column,
            points="all",
        )

        # Preserve concise hover formatting.
        fig.update_traces(
            jitter=0.25,
            pointpos=0,
        )

    title = label

    if missing_count:
        title += (
            f"<br><sup>"
            f"{missing_count:,} missing"
            "</sup>"
        )

    fig.update_layout(
        title={
            "text": title,
            "font": {"size": 14},
        },
        height=230,
        margin={
            "l": 8,
            "r": 8,
            "t": 52,
            "b": 28,
        },
        xaxis_title=None,
        yaxis_title=None,
        showlegend=False,
    )

    fig.update_xaxes(
        tickformat=".2~f",
    )

    return fig
```

Codex may adjust the exact Plotly implementation if required to preserve correct custom hover behavior across box/strip traces.

The required behavior matters more than matching this snippet exactly.

---

## 16. Do not over-interpret the metadata overview

This section is descriptive.

Do not add statistical testing, confidence intervals, regression, or other inferential analysis.

The Metadata overview should communicate:

```text
category composition
record counts
missing counts
numeric distributions
observed measurements
measurement units where available
```

Keep it concise.

---

## 17. Apply these rules generically

Do not create special plotting code only for:

```text
drug_auc
```

The same logic should work for suitable numeric metadata from clinical or sample metadata.

Examples:

```text
BMI
Age
Drug AUC
Drug concentration
clinical scores
laboratory values
other continuous metadata
```

The chart-selection and formatting behavior should be determined by the nature/availability of the numeric data, not by one hard-coded column name.

---

## 18. Preserve existing Metadata overview behavior

Do not undo the previous Metadata overview refinements.

Continue to preserve:

- all meaningful metadata fields rather than only the first eight;
- technical-ID exclusion;
- Clinical metadata and Sample metadata as separate visual sections;
- compact responsive layout;
- donut charts for suitable low-cardinality categorical variables;
- horizontal bars for higher-cardinality categorical variables;
- explicit missing categories/counts;
- `use_container_width=True`.

Do not use:

```python
width="stretch"
```

---

## 19. Validation

Test the numeric overview with at least:

### Sparse continuous field

Example:

```text
Drug AUC
```

Confirm:

- no meaningless count Y-axis;
- individual observed values are visible;
- missing count is shown;
- unit appears if reliably available;
- hover values use at most two decimals.

### Well-populated continuous field

Example:

```text
BMI
Age
Drug concentration
```

Confirm:

- distribution is understandable;
- individual observations remain visible where appropriate;
- axis values use at most two decimals;
- unit appears where available.

### Missing values

Confirm:

- missing values are not converted to zero;
- missing counts remain integer counts.

### Decimal formatting

Verify examples such as:

```text
27.42817 → 27.43
12.5000 → 12.5
4.0000 → 4
```

### Units

Verify:

- known units are displayed;
- unknown units are not guessed.

### Categorical charts

Confirm:

- counts remain integers;
- percentages remain concise;
- no unnecessary long decimal percentages appear.

---

## 20. Final expected behavior

A sparse continuous field should resemble:

```text
Drug AUC (unit if available)
50 missing

       ●
 ●          ●
           ●       ●
──────────────────────────
      measured value
```

There should be no meaningless record-count Y-axis.

A populated continuous field should use a compact distribution/box + point representation.

Across the Metadata overview:

- measurement values show a maximum of two decimals;
- counts remain integers;
- reliable units are displayed;
- missing values remain explicit;
- underlying data precision is unchanged.
