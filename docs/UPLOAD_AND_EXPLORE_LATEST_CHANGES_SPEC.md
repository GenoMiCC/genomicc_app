# Upload & Explore — Latest UI and Session-State Updates

## Purpose

This file contains **only the latest approved changes** for the current Upload & Explore implementation.

Apply these changes on top of the existing full Upload & Explore specification.

---

# 1. Replace the two large source cards

## REQUIRED

Remove the two large introductory cards:

- Upload files manually
- Retrieve dataset

Replace them with one compact source selector.

Preferred implementation:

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
→ show "Upload by data type"

Retrieve by Job ID
→ show Job-ID controls / prototype retrieval information
```

Do not show both ingestion workflows at the same time.

The existing "Upload files manually" card should be removed because it duplicates the real upload section below and performs no action.

---

# 2. File previews — compact tabs

## REQUIRED

Keep file previews in tabs.

Do not repeat the file role inside the tab content when the tab itself already communicates it.

Example:

```text
Tab: Sample Metadata

genomicc_microbiome_sample_metadata.tsv · Dimension (298, 54)

Detected: metadata table · Identifier: sample_id

▸ Preview first 10 rows
```

Do not repeat:

```text
✓ Sample metadata
```

inside the Sample Metadata tab.

Each file-preview tab should show only:

- filename,
- dimensions using compact notation such as `Dimension (298, 54)`,
- detected table type / format,
- detected identifier,
- first-10-row preview control.

Where readable, keep detected format and identifier on one line.

Avoid stacking filename, dimensions, format, and identifier as four separate full-width rows.

---

# 3. File connections — compact mapping rows

## REQUIRED

Keep the current mapping functionality:

- per-file inclusion/exclusion,
- automatic identifier detection,
- identifier-column selector,
- manual override.

Reduce the vertical size of the mapping area.

Preferred layout:

```text
Sample metadata     [✓ Use]     [sample_id ▼]
Microbiome          [✓ Use]     [sample_id ▼]
Metabolomics        [ ] Use     [Sample ▼]
```

A practical implementation may use:

```python
c1, c2, c3 = st.columns([2, 1, 2])
```

for each mapping row.

Do not show redundant text such as:

```text
Maps to canonical sample_id from sample_id.
```

when the original and canonical identifiers are already identical.

Only show a normalization note when a real rename occurs.

Example:

```text
Sample_ID → sample_id
```

Below all mappings, show one compact summary such as:

```text
2/2 mapped · 298 shared samples
```

---

# 4. Dataset validation — one useful status message

## REQUIRED

Replace multiple stacked success/warning banners with one primary validation summary.

For example, replace:

```text
⚠ Taxonomy not supplied...
✓ 298 unique metadata samples
✓ microbiome: 298 samples...
✓ 298 samples are connected...
```

with:

```text
✓ Dataset valid for analysis: 298 connected samples and 695 microbiome features. Taxonomy is not supplied, so taxonomy-level analyses will be unavailable.
```

If there are several non-blocking limitations, show one summary:

```text
✓ Dataset valid for analysis with 2 limitations
```

and place secondary details inside:

```python
with st.expander("View validation details"):
    ...
```

Blocking errors must remain immediately visible and must not be hidden inside an expander.

---

# 5. Remove the Sample Overlap table

## REQUIRED

Remove the standalone:

```text
Sample Overlap
```

table from Dataset validation.

Do not show:

```text
File | Input samples | Connected samples | Excluded
```

here.

This information is redundant because the later:

```text
Data ready for analysis
```

section already communicates the analysis-ready sample counts and omics-layer availability.

---

# 6. Filter samples for analysis — two-column layout

## REQUIRED

Render:

```text
Filter samples for analysis
```

using two Streamlit columns.

Preferred structure:

```python
filter_col, cohort_col = st.columns([2, 1])
```

## 6.1 Left column — filter controls

Place all interactive filters in the left column.

Example:

```text
Filter by
[ date_stool_sample × ]

date_stool_sample
[ 2023/12/07 — 2026/03/18 ]

[ Reset filters ]
```

Move `Reset filters` into this column.

Do not leave it as a large standalone button above the entire section.

If multiple metadata fields are selected, render their controls below within the same left column.

## 6.2 Right column — selected cohort

Replace the current full-width message:

```text
298 uploaded samples → 298 selected samples.
```

with a compact summary card.

Example:

```text
Selected cohort

298 / 298 samples

100% retained
```

Where useful, optionally show:

```text
Microbiome       298
Metabolomics      —
Shared samples   298
```

Do not duplicate the full `Data ready for analysis` table here.

This card is only for immediate feedback while the user changes filters.

---

# 7. Persist uploaded data across app-page navigation

## REQUIRED

Uploaded data must **not disappear simply because the user navigates to another Streamlit page and later returns to Upload & Explore**.

Persist the current upload workspace in `st.session_state`.

At minimum, preserve:

```python
st.session_state["upload_workspace"] = {
    "files": ...,
    "filenames": ...,
    "file_roles": ...,
    "identifier_mapping": ...,
    "dataset_info": ...,
    "active_filters": ...,
    "selected_sample_ids": ...,
}
```

The exact structure and key names may differ, but the behavior is required.

The following should survive ordinary multipage navigation during the active Streamlit session:

- uploaded files / parsed tables,
- filenames,
- assigned file roles,
- identifier mappings,
- validation state where practical,
- dataset information,
- metadata filters,
- selected sample IDs.

Expected behavior:

```text
Upload & Explore
→ upload files
→ navigate to Data Explorer / Microbiome / another page
→ return to Upload & Explore
→ uploaded workspace is still present
```

Do not rely only on transient `st.file_uploader` return values or page-local Python variables.

Prefer storing parsed tables and the required file metadata in session state.

---

# 8. Session scope

## REQUIRED

For the current prototype, the uploaded workspace should remain temporary and session-scoped.

Intended behavior:

```text
Navigate between app pages
→ KEEP uploaded workspace

Normal widget reruns
→ KEEP uploaded workspace

Return to Upload & Explore
→ KEEP uploaded workspace

User explicitly clears dataset
→ REMOVE uploaded workspace

New/disconnected Streamlit session
→ workspace may be cleared
```

Persistent storage across browser refreshes, disconnected sessions, or future logins is not required by this change.

That can later be handled through the Job-ID / institutional-storage workflow.

---

# 9. Clear uploaded dataset — left sidebar

## REQUIRED

Add a:

```text
Clear uploaded dataset
```

button near the **bottom of the left sidebar**.

It should be visually separated from the main navigation and placed near other lower-level/help controls rather than in the middle of page navigation.

Only show or enable this control when an uploaded workspace currently exists.

Conceptual placement:

```text
ANALYSIS
  Microbiome
  Metabolomics
  Treatment Effects
  Drug Response Integration
  Multi-Omics Integration


[ Clear uploaded dataset ]


Help & Documentation
About
```

The exact placement may adapt to the existing sidebar structure, but it should remain toward the bottom.

---

# 10. Clear-button behavior

## REQUIRED

When the user activates:

```text
Clear uploaded dataset
```

clear only the temporary uploaded-dataset workspace and related upload-derived state.

For example:

```python
for key in [
    "upload_workspace",
    "uploaded_files",
    "file_role_mapping",
    "identifier_mapping",
    "active_sample_filters",
    "selected_sample_ids",
]:
    st.session_state.pop(key, None)
```

Use the actual application keys rather than blindly duplicating this example.

Also remove the corresponding temporary dataset registration from the current session if one exists.

Do **not** delete repository example datasets or unrelated user/session settings.

After clearing, perform only the minimum rerun/state transition required to return the app to a clean upload state.

---

# 11. Optional clear confirmation

## PREFERRED

Because clearing removes all uploaded files, mappings, and filtering state for the session, use a lightweight confirmation before destructive clearing.

Prefer a compact confirmation dialog such as `st.dialog` rather than adding another permanent confirmation checkbox to the sidebar.

Example flow:

```text
Clear uploaded dataset
        ↓
Clear the current uploaded dataset and its filters?
[Cancel] [Clear]
```

Avoid unnecessary extra clicks elsewhere in the normal workflow.

---

# 12. Caching and uploaded user data

## REQUIRED

Do not use a globally shared cache as the primary persistence mechanism for user-uploaded datasets.

Use:

```text
st.session_state
```

for per-session ownership and persistence.

`st.cache_data` may still be used carefully for deterministic transformations where appropriate, but it should not replace the per-session uploaded-workspace state.

---

# 13. Compactness rule

## REQUIRED

Continue applying the global UI principle:

> Maximum useful information with minimal scrolling, minimal clicks, and minimal unnecessary reruns.

For this page, prefer:

- tabs,
- compact one-line summaries,
- horizontal controls,
- two- or three-column layouts where readable,
- one primary validation message,
- expanders for secondary detail.

Avoid:

- repeated headings,
- large blank cards,
- stacked success banners,
- duplicate overlap/sample summaries,
- information repeated by tab labels or later sections.
