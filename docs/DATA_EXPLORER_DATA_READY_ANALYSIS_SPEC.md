# Data Explorer — Improve “Data ready for analysis”

## Goal

Make the **Data ready for analysis** section easier to scan and make it immediately clear which tables are directly sample-linked versus supporting/reference tables.

---

# 1. Simplify the top summary

## REQUIRED

Replace the large separate metric:

```text
Samples selected
232
```

with a more compact summary such as:

```text
Selected cohort: 232 samples
```

Optionally show the most relevant analysis-specific overlap immediately below:

```text
Microbiome × Metabolomics: 232 shared samples
```

Do not add several large metric cards here.

---

# 2. Reorder the summary table

## REQUIRED

Sort the table so that **sample-level analysis tables appear first**, followed by supporting/reference tables.

Preferred order:

1. Sample metadata
2. Microbiome abundance
3. Metabolomics abundance
4. Clinical metadata
5. Taxonomy / feature annotations
6. Metabolite annotations
7. Drug metadata
8. Candidate / validation / assay tables
9. Other non-sample-level tables

The order should still adapt dynamically to whichever files exist.

---

# 3. Highlight rows by analysis relevance

## REQUIRED

Use subtle row background colors.

### Sample-level table with full selected-cohort coverage

Use a **very light blue** background.

Example:

```text
232 / 232
```

Meaning:

> This table directly participates in sample-level analysis and contains all selected samples.

### Sample-level table with partial selected-cohort coverage

Use a **very light amber/yellow** background.

Example:

```text
18 / 232
```

Meaning:

> This table is sample-linked but only contains part of the selected cohort.

### Non-sample-level supporting/reference table

Keep the row white or very light gray.

Examples:

- taxonomy,
- metabolite annotations,
- drug metadata,
- candidate genes,
- assay metadata.

Do not use strong saturated row colors.

The highlighting should be semantic, subtle, and readable in both light and dark themes where possible.

---

# 4. Replace “not sample-level”

## REQUIRED

Do not repeatedly display:

```text
not sample-level
```

in the `Samples available` column.

Use:

```text
Reference table
```

or:

```text
—
```

Prefer `Reference table` when the distinction is useful to the user.

Example:

| Data layer | File role | Samples available |
|---|---|---|
| Microbiome | Taxonomy annotation | Reference table |
| Metabolomics | Metabolite annotation | Reference table |
| Drug response | Drug metadata | Reference table |

---

# 5. Keep the table columns compact

## REQUIRED

Preferred columns:

```text
Data layer
File role
Samples available
Features / attributes
File
```

Rename:

```text
Selected samples available
```

to:

```text
Samples available
```

because the section heading already establishes that this is the selected cohort.

---

# 6. Do not calculate one misleading global intersection across every sample-level file

## REQUIRED

Remove captions such as:

```text
18 selected samples are shared across all 4 sample-level files.
```

if this intersection includes optional tables such as clinical metadata.

A table being sample-level does not mean it is required for every analysis.

Instead, calculate intersections according to the actual layers needed for an analysis.

For example:

```text
Microbiome: 232 samples
Metabolomics: 232 samples
Microbiome × Metabolomics: 232 shared samples
Clinical-linked analyses: 18 samples
```

Only show the relevant analysis-specific summaries.

---

# 7. Keep the multi-omics intersection

## REQUIRED

Retain a concise caption such as:

```text
Microbiome × Metabolomics: 232 shared samples will be used for multi-omics analysis.
```

Show this only when both layers are available.

This count must use:

```text
selected_sample_ids
∩ microbiome sample IDs
∩ metabolomics sample IDs
```

---

# 8. Remove redundant registration behavior in Data Explorer

## REQUIRED

If Data Explorer already updates:

```python
st.session_state["selected_project_id"]
st.session_state["selected_dataset_id"]
st.session_state["selected_sample_ids"]
st.session_state["active_sample_filters"]
```

immediately after filtering, remove:

```text
Register selected dataset for analysis
```

from Data Explorer.

The filtered cohort should already be the active cohort.

Do not require the user to confirm the same selection a second time.

If explicit registration is still required elsewhere in the architecture, then do not update the active analysis state before the button is clicked. Use only one model consistently.

For the current Data Explorer design, prefer **automatic cohort activation** and remove the registration button.

---

# Preferred visual result

```text
Data ready for analysis

Selected cohort: 232 samples

┌──────────────────────────────────────────────────────────────────┐
│ Metadata      Sample metadata      232 / 232     40     ...      │ ← light blue
│ Microbiome    Abundance table      232 / 232     40     ...      │ ← light blue
│ Metabolomics  Feature table        232 / 232     300    ...      │ ← light blue
│ Metadata      Clinical metadata     18 / 232     32     ...      │ ← light amber
│ Microbiome    Taxonomy              Reference     3     ...       │
│ Metabolomics  Metabolite annotation Reference    10     ...      │
│ Drug response Drug metadata         Reference     7     ...       │
└──────────────────────────────────────────────────────────────────┘

Microbiome × Metabolomics: 232 shared samples will be used for multi-omics analysis.
```

---

# Design principle

Use row color to communicate **sample-level analysis readiness**, not merely data type.

The user should be able to distinguish at a glance:

- directly analysis-ready sample-level data,
- partially overlapping sample-level data,
- supporting/reference tables.
