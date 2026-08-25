# Data Explorer Metadata Overview Visualization Refinement Specification

**Status:** Active  
**Scope:** Data Explorer → Metadata overview, Help-page table structure utility  
**Primary goal:** Show all meaningful metadata fields with compact, interpretable visual summaries while keeping the implementation simple and generic.

---

## 1. Objective

Refine **Data Explorer → Metadata overview** using the current functions already present in the page.

Do not perform a large refactor.

The main goals are:

1. show all meaningful metadata fields instead of limiting to a preferred first eight;
2. keep categorical mini-chart sizes visually consistent;
3. use more informative visualizations for numeric metadata;
4. keep `detect_table_structure()` for technical Help-page use rather than removing it.

The implementation must remain generic and must not be hard-coded around P1 or a fixed metadata schema.

---

## 2. Remove the artificial 8-field limit

Current code:

```python
fields = sorted(
    [*categorical_fields, *numeric_fields],
    key=metadata_column_score,
)[:8]
```

This means many valid metadata variables are never shown.

Replace it with all meaningful detected fields:

```python
fields = sorted(
    [*categorical_fields, *numeric_fields],
    key=lambda column: display_label(column).lower(),
)
```

Do not truncate with:

```python
[:8]
```

The page already lays fields out four at a time:

```python
for offset in range(0, len(fields), 4):
    columns = st.columns(4)
```

Keep that behavior.

It is acceptable for Metadata overview to contain additional rows when more useful metadata variables exist.

---

## 3. Remove metadata preference ranking if unused

The current preference mechanism:

```python
PREFERRED_METADATA_FIELDS
metadata_column_score()
```

is no longer necessary if all useful fields are shown.

If no other code depends on these objects after the change, remove them.

Before deletion, search the repository for references.

Do not leave dead code.

---

## 4. Simplify technical-column exclusion

Current logic uses broad substring matching:

```python
TECHNICAL_METADATA_HINTS = (
    "id",
    "filename",
    "file",
    "path",
    "uuid",
    "hash",
    "index",
    "url",
    "unit",
)
```

with:

```python
if any(hint in normalized for hint in TECHNICAL_METADATA_HINTS):
    continue
```

This is too broad. A short substring such as `id` may accidentally exclude legitimate variables.

Replace this with more deliberate identifier detection.

Suggested:

```python
TECHNICAL_METADATA_FIELDS = {
    "patient_id",
    "sample_id",
    "stool_sample_id",
    "donor_id",
    "pair_id",
    "experiment_id",
    "project_id",
    "dataset_id",
    "feature_id",
    "filename",
    "file_name",
    "file_path",
    "path",
    "uuid",
    "hash",
    "index",
    "url",
}
```

Then use:

```python
def useful_metadata_columns(metadata: pd.DataFrame) -> list[str]:
    useful = []

    for column in metadata.columns:
        normalized = normalize_column_name(column)

        if (
            normalized in TECHNICAL_METADATA_FIELDS
            or normalized.endswith("_id")
        ):
            continue

        series = metadata[column]
        non_missing = series.dropna()

        if non_missing.empty:
            continue

        if non_missing.nunique() <= 1:
            continue

        if pd.api.types.is_numeric_dtype(non_missing):
            useful.append(column)
            continue

        if non_missing.nunique() <= 30:
            useful.append(column)

    return useful
```

Do not exclude a column merely because its name contains a short technical substring.

---

## 5. Categorical metadata visualization

Standardize categorical mini-chart sizing.

The current donut size changes depending on legend size. For example, a field with many legend entries can produce a much smaller donut than a binary field.

Use this rule:

```text
2–5 categories → donut chart
6+ categories → horizontal bar chart
```

This avoids unreadable donuts with many small slices.

---

## 6. Suggested categorical_chart() implementation

Use the existing function and replace its internals with logic similar to:

```python
def categorical_chart(metadata: pd.DataFrame, column: str):
    values = (
        metadata[column]
        .where(metadata[column].notna(), MISSING_LABEL)
        .astype(str)
        .replace(
            {
                "": MISSING_LABEL,
                "nan": MISSING_LABEL,
                "NaT": MISSING_LABEL,
            }
        )
    )

    counts = (
        values.value_counts(dropna=False)
        .rename_axis(column)
        .reset_index(name="count")
    )

    n_categories = len(counts)

    if n_categories <= 5:
        fig = px.pie(
            counts,
            values="count",
            names=column,
            hole=0.55,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )

        fig.update_traces(
            domain={
                "x": [0.12, 0.88],
                "y": [0.24, 0.96],
            },
            textposition="inside",
            textinfo="percent",
            hovertemplate=(
                "%{label}<br>"
                "%{value:,} records<br>"
                "%{percent}"
                "<extra></extra>"
            ),
        )

        fig.update_layout(
            title={
                "text": display_label(column),
                "font": {"size": 14},
            },
            height=250,
            margin={
                "l": 4,
                "r": 4,
                "t": 42,
                "b": 70,
            },
            legend={
                "orientation": "h",
                "x": 0.5,
                "xanchor": "center",
                "y": -0.04,
                "font": {"size": 10},
            },
            showlegend=True,
        )

    else:
        counts = counts.sort_values("count", ascending=True)

        fig = px.bar(
            counts,
            x="count",
            y=column,
            orientation="h",
            color=column,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )

        fig.update_traces(
            hovertemplate=(
                "%{y}<br>"
                "%{x:,} records"
                "<extra></extra>"
            )
        )

        fig.update_layout(
            title={
                "text": display_label(column),
                "font": {"size": 14},
            },
            height=max(250, 32 * n_categories + 80),
            margin={
                "l": 8,
                "r": 8,
                "t": 44,
                "b": 24,
            },
            xaxis_title=None,
            yaxis_title=None,
            showlegend=False,
        )

    return fig
```

The important part for consistent donut sizing is the explicit domain:

```python
domain={
    "x": [0.12, 0.88],
    "y": [0.24, 0.96],
}
```

combined with fixed figure height and margins.

The legend should not substantially change the donut diameter.

---

## 7. Numeric metadata visualization

The current histogram-heavy numeric plots are not sufficiently informative in small cards, especially for sparse variables such as Drug AUC.

For Metadata overview, use:

```text
≤8 unique numeric values → count bar chart
>8 unique numeric values → horizontal box plot + individual points
```

This applies generically to:

```text
Age
BMI
Drug AUC
Drug Concentration
clinical scores
laboratory measurements
other numeric metadata
```

Do not use a generic line plot in this overview.

A line plot should only be used when there is an actual meaningful ordered/time x-axis elsewhere in the app.

---

## 8. Suggested numeric_chart() implementation

Replace the current function with logic similar to:

```python
def numeric_chart(metadata: pd.DataFrame, column: str):
    values = pd.to_numeric(
        metadata[column],
        errors="coerce",
    )

    valid = values.dropna()
    missing_count = int(values.isna().sum())

    if valid.empty:
        return None

    unique_count = valid.nunique()

    if unique_count <= 8:
        counts = (
            valid.value_counts()
            .sort_index()
            .rename_axis(column)
            .reset_index(name="count")
        )

        fig = px.bar(
            counts,
            x=column,
            y="count",
        )

        fig.update_traces(
            hovertemplate=(
                f"{display_label(column)}: %{{x}}<br>"
                "Records: %{y:,}"
                "<extra></extra>"
            )
        )

    else:
        plot_data = pd.DataFrame(
            {
                column: valid,
            }
        )

        fig = px.box(
            plot_data,
            x=column,
            points="all",
        )

        fig.update_traces(
            jitter=0.25,
            pointpos=0,
            hovertemplate=(
                f"{display_label(column)}: %{{x:g}}"
                "<extra></extra>"
            ),
        )

    title = display_label(column)

    if missing_count:
        title += (
            f"<br><sup>{missing_count:,} missing</sup>"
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

    return fig
```

Missing numeric values must never be converted to zero.

---

## 9. Handle None from numeric charts safely

Because `numeric_chart()` may return `None` for an unusable field, update the rendering loop.

Suggested:

```python
with container:
    if field in categorical_fields:
        fig = categorical_chart(
            metadata,
            field,
        )
    else:
        fig = numeric_chart(
            metadata,
            field,
        )

    if fig is not None:
        st.plotly_chart(
            fig,
            use_container_width=True,
            key=f"metadata_overview_{role}_{field}",
        )
```

Keep:

```python
use_container_width=True
```

Do not replace it with:

```python
width="stretch"
```

---

## 10. Simplify render_metadata_visual_overview()

The final function should remain straightforward.

Suggested:

```python
def render_metadata_visual_overview(
    row: pd.Series,
) -> None:
    tables = metadata_role_tables(row)

    if not tables:
        st.info(
            "No clinical or sample metadata file "
            "is available for this dataset."
        )
        return

    for role, label, metadata in tables:
        useful_columns = useful_metadata_columns(
            metadata
        )

        if not useful_columns:
            continue

        subset = metadata[useful_columns]

        categorical_fields = (
            categorical_metadata_columns(
                subset,
                max_unique=30,
            )
        )

        numeric_fields = numeric_metadata_columns(
            subset
        )

        fields = sorted(
            [
                *categorical_fields,
                *numeric_fields,
            ],
            key=lambda field: (
                display_label(field).lower()
            ),
        )

        if not fields:
            continue

        st.markdown(f"**{label}**")

        for offset in range(
            0,
            len(fields),
            4,
        ):
            containers = st.columns(4)

            for container, field in zip(
                containers,
                fields[offset : offset + 4],
            ):
                with container:
                    if field in categorical_fields:
                        fig = categorical_chart(
                            metadata,
                            field,
                        )
                    else:
                        fig = numeric_chart(
                            metadata,
                            field,
                        )

                    if fig is not None:
                        st.plotly_chart(
                            fig,
                            use_container_width=True,
                            key=(
                                "metadata_overview_"
                                f"{role}_{field}"
                            ),
                        )
```

---

## 11. Keep Clinical and Sample metadata visually separate

Preserve the section label:

```python
st.markdown(f"**{label}**")
```

The layout should remain:

```text
Clinical metadata

<visual summaries>

Sample metadata

<visual summaries>
```

Do not merge the two metadata tables for this Data Explorer overview.

The purpose here is simply to summarize each metadata source visually.

---

## 12. detect_table_structure()

Keep:

```python
detect_table_structure(...)
```

This function is not part of Metadata overview.

Its purpose is to infer the broad structural type of a loaded table.

It currently distinguishes:

```text
Annotation / lookup table
Tidy sample-feature-value table
Wide abundance / feature matrix
Sample-level metadata table
General processed table
```

and identifies common sample/feature identifiers where available.

This functionality belongs to:

```text
Help & Data Guide
→ Dataset contents & previews
```

Do not delete it if the moved Help-page preview functionality uses it.

Do not show this technical classification prominently on the simplified Data Explorer page.

---

## 13. Expected result

The Data Explorer Metadata overview should approximately become:

```text
Metadata overview

Clinical metadata

[Sex donut]
[Disease Stage donut]
[Diagnosis Subtype donut]
[Cancer Location donut/bar]

[Age box + points]
[BMI box + points]
[Drug AUC bar/box]
[Drug Concentration box + points]

...

Sample metadata

[Treatment Group donut]
[Treatment Status donut]
[Sample Type donut]
[Sampling Stage donut/bar]

...
```

All meaningful metadata fields should appear instead of only the first eight.

Categorical charts should remain visually comparable in size.

Variables with many categories should use horizontal bars rather than tiny donut slices.

Numeric variables should use compact count bars or box plots with individual points rather than uninformative tiny histograms.

Missing values must remain explicit.

Do not hard-code P1-specific fields.

---

## 14. Validation

Test at minimum:

- binary categorical field;
- 3–5 category field;
- >5 category field;
- categorical field with missing values;
- sparse numeric field such as Drug AUC;
- continuous numeric field such as BMI/Age;
- discrete numeric field;
- numeric field with missing values;
- clinical metadata;
- sample metadata;
- dataset with few metadata variables;
- dataset with many metadata variables.

Confirm:

- no useful field is hidden because of the old `[:8]` limit;
- technical IDs are not visualized;
- donut sizes are broadly consistent;
- legends do not make one donut dramatically smaller than another;
- numeric plots are readable;
- `detect_table_structure()` remains available for Help-page dataset inspection;
- no unrelated Data Explorer functionality changes.
