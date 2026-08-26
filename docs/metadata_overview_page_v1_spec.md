# Patient Timeline Metadata Visualization Specification

**Status: Active**

## Purpose

Refine **Metadata Overview → Patient timeline** with three coordinated changes:

1. Remove the extra horizontal separator lines between grouped patient categories.
2. Let the user choose whether visualization attributes come from **Clinical metadata**, **Sample metadata**, or **Both**.
3. Make `Size by` work consistently and interpretably for all suitable numeric metadata fields.

The implementation must remain generic across datasets/projects and must not be hard-coded around P1, BMI, disease stage, sex, or any other specific variable.

---

## 1. Remove horizontal separator lines

Remove explicit group-boundary separator lines between categories such as Stage II, Stage III, Stage IV, Female/Male, etc.

Grouping should instead be communicated through:

- visible category/group labels;
- contiguous ordering of patients within a category;
- a small vertical gap between groups.

Keep ordinary subtle patient-row guide/grid lines if useful. Do not add large shaded category blocks.

---

## 2. Metadata source selector

Add above the Patient timeline:

```text
Metadata source
[ Both ▼ ]
```

Options:

```text
Clinical metadata
Sample metadata
Both
```

Default:

```text
Both
```

This selector determines which metadata columns are available to:

```text
Group patients by
Color by
Size by
```

The timeline itself remains sample-level and longitudinal.

---

## 3. Main controls

Keep the main controls in one row:

```text
Display | Group patients by | Color by | Size by
```

The `Metadata source` selector should remain above this row.

Preserve:

```python
use_container_width=True
```

Do not replace it with:

```python
width="stretch"
```

---

## 4. Column detection

Do not create an unnecessarily complex metadata registry.

Simply inspect the columns present in the selected metadata dataframe and populate the relevant `st.selectbox` options.

Conceptually:

```python
categorical_cols = [...]
numeric_cols = [...]

group_by = st.selectbox(...)
color_by = st.selectbox(...)
size_by = st.selectbox(...)
```

Use actual available columns after appropriate type filtering and excluding identifiers/unusable fields.

---

## 5. Clinical metadata mode

When:

```text
Metadata source = Clinical metadata
```

use actual columns from clinical metadata.

Suitable categorical columns populate:

```text
Group patients by
Color by
```

Suitable numeric columns populate:

```text
Size by
```

Examples may include sex, age, BMI, disease stage, diagnosis subtype, cancer location, treatment group, response, clinical scores, laboratory measurements, and drug-related variables. These are examples only.

Clinical metadata should be attached to the longitudinal sample records using the appropriate patient/entity identifier.

Typical relationship:

```text
Clinical metadata
one patient
    │
 patient_id
    │
    ▼
Sample metadata
many biological samples
```

The join must preserve one row per biological sample.

If there are 55 biological-sample rows before joining patient-level clinical metadata, there should normally still be 55 rows afterward.

If clinical metadata has multiple rows per patient, do not blindly merge on `patient_id`. Inspect whether visit/date/timepoint/sample-level keys are needed.

---

## 6. Sample metadata mode

When:

```text
Metadata source = Sample metadata
```

use actual sample metadata columns directly.

Suitable categorical fields populate:

```text
Group patients by
Color by
```

Suitable numeric fields populate:

```text
Size by
```

Sample metadata remains the source of:

```text
patient/entity ID
sample ID
collection date
```

---

## 7. Both mode

When:

```text
Metadata source = Both
```

use sample metadata as the base dataframe because the timeline is sample-level, then attach relevant clinical metadata through the appropriate patient/entity key.

Preserve one row per biological sample.

### Suffix convention

Do not expose pandas-generated suffixes such as:

```text
sex_x
sex_y
```

Use:

```text
<column>_clinical_md
<column>_sample_md
```

Examples:

```text
sex_clinical_md
sex_sample_md

treatment_group_clinical_md
treatment_group_sample_md
```

User-facing labels should be human-readable:

```text
Sex (Clinical metadata)
Sex (Sample metadata)
```

For consistency, it is acceptable in `Both` mode to suffix all metadata-derived visualization columns:

```text
bmi_clinical_md
disease_stage_clinical_md
sample_type_sample_md
sampling_stage_sample_md
```

Do not silently harmonize same-named fields. If harmonization is needed later, treat it as a separate explicit step.

---

## 8. Group patients by

Populate this selector from suitable categorical columns in the selected metadata source.

When a grouping variable is selected:

- keep patients from the same category together;
- show the category label once;
- add a small vertical gap between groups;
- do not draw horizontal separator lines;
- represent missing values as `Missing`.

If `Group patients by = None`, use normal deterministic patient ordering.

For continuous values such as age, do not create one category per exact value. Prefer an existing categorical version such as `age_group`.

---

## 9. Color by

Populate from suitable categorical columns in the selected metadata source.

Include:

```text
None
```

Keep `Color by` independent from `Group patients by`.

Example:

```text
Metadata source = Both
Group patients by = Disease Stage (Clinical metadata)
Color by = Treatment Status (Sample metadata)
Size by = BMI (Clinical metadata)
```

must work.

---

## 10. Size by: generic numeric handling

`Size by` must work for all meaningful numeric metadata fields from the selected source.

BMI is only an example.

Potential variables include:

```text
age
BMI
drug_concentration
drug_auc
clinical scores
laboratory measurements
days_from_treatment_start
other numeric metadata
```

Do not use raw numeric values directly as Plotly marker pixel sizes.

---

## 11. Numeric-field detection

For candidate numeric columns:

```python
numeric = pd.to_numeric(series, errors="coerce")
```

This allows numeric columns containing `NA`/`NaN` to remain usable.

Exclude:

- IDs;
- entirely missing fields;
- columns with no usable numeric observations;
- constant/effectively constant columns;
- other identifier-like numeric fields.

Do not exclude a useful numeric column merely because some values are missing.

---

## 12. Marker-size scaling

Whenever:

```text
Size by != None
```

retain the original numeric value and calculate a separate visual marker size.

Use approximately:

```text
minimum marker size = 8 px
maximum marker size = 28 px
```

The same visual range should adapt automatically to different numeric ranges such as:

```text
BMI = 18–35
Age = 30–85
Drug concentration = 0.01–500
Drug AUC = 100–20000
Clinical score = 0–10
```

Do not modify the underlying metadata.

---

## 13. Robust scaling

Simple min-max scaling can fail when outliers dominate.

Where appropriate:

1. inspect valid values in the active plotted cohort;
2. use approximately the 5th and 95th percentiles as visual scaling bounds;
3. clip only the visual size calculation to those bounds;
4. scale to approximately 8–28 px.

The original measurement must remain unchanged in the dataframe and tooltip.

---

## 14. Missing numeric values

If a selected size variable contains missing values:

- retain those samples;
- do not convert missing values to zero;
- assign a small/default marker size;
- show `Missing` or `NA` in the tooltip.

---

## 15. Dynamic size legend

Whenever:

```text
Size by != None
```

show a compact dynamic marker-size legend with approximately 3–4 representative values from the original selected variable.

Example:

```text
BMI

● 20
● 25
● 30
● 35
```

or:

```text
Drug AUC

● 500
● 2,500
● 7,500
● 15,000
```

Legend dot sizes must correspond to the same scaling used in the plot.

Legend labels must show original numeric values, not pixel sizes.

Format values appropriately using integer, decimal, or scientific notation as needed.

If `Size by = None`, do not show a size legend.

---

## 16. Do not automatically categorize continuous Size by variables

Do not convert continuous values into arbitrary categories such as Low/Medium/High.

Preferred behavior:

```text
continuous numeric value
        ↓
normalized marker size
        ↓
interpretable size legend
```

If clinically meaningful categorical fields such as BMI category or age group already exist, they can be used separately for grouping or coloring.

---

## 17. Tooltip behavior

Show original values in human-readable form.

Examples:

```text
BMI: 27.4
Drug concentration: 3.82
```

Do not expose internal helper fields such as:

```text
_marker_size
_marker_size_value
%{marker.size}
```

In `Both` mode, make provenance clear where useful:

```text
BMI (Clinical metadata): 27.4
Treatment status (Sample metadata): Post-chemo
```

---

## 18. Preserve patient-level vs sample-level semantics

Clinical metadata may contain patient-level values that repeat across all sample points for a patient.

Sample metadata can vary by collection date.

Do not merge or aggregate in a way that changes those meanings.

If clinical metadata contains repeated longitudinal observations, inspect the relevant keys before joining.

---

## 19. Preserve timeline behavior

Keep:

```text
X-axis = actual collection date
Y-axis = patient/entity
```

`Dots + line` must connect only observations belonging to the same patient/entity and must sort observations chronologically.

`Dots` should remove connecting lines.

Irregular calendar spacing must remain real.

Grouping, coloring, and sizing must operate independently.

---

## 20. Missing metadata sources

The page must adapt to other datasets.

If only clinical metadata exists, expose only supported modes.

If only sample metadata exists, expose only supported modes.

If both exist, provide all three source choices.

Do not crash when one source is unavailable.

Show a concise `st.info()` message when the timeline cannot be constructed because required entity/date information is absent.

---

## 21. Target interface

```text
Patient timeline

Metadata source
[ Both ▼ ]

Display          Group patients by       Color by                    Size by
[Dots + line]    [Disease Stage ▼]       [Diagnosis Subtype ▼]       [BMI ▼]

<patient timeline>
```

In `Both` mode, labels should clearly indicate metadata provenance when useful.

---

## 22. Validation

Test at least:

### Clinical metadata

```text
Metadata source = Clinical metadata
Group patients by = Disease Stage
Color by = Diagnosis Subtype
Size by = BMI or another numeric clinical field
```

### Sample metadata

```text
Metadata source = Sample metadata
Group patients by = an available categorical sample field
Color by = another categorical sample field
Size by = an available numeric sample field
```

### Both

```text
Metadata source = Both
Group patients by = clinical field
Color by = sample field
Size by = clinical numeric field
```

Verify:

- biological sample row count is preserved;
- no `_x` / `_y` columns are exposed;
- `_clinical_md` / `_sample_md` suffixes are used;
- marker sizes visibly differ;
- size legend is interpretable;
- missing values remain safe;
- no extra group separator lines appear;
- dots/dots+line behavior remains correct.

---

## 23. Documentation

After implementation, update the relevant Metadata Overview page documentation to record:

- Clinical metadata / Sample metadata / Both selector;
- `_clinical_md` / `_sample_md` provenance convention;
- direct column-based selectbox population;
- normalized/robust numeric marker sizing;
- dynamic size legends;
- intentional removal of group separator lines.

Do not modify unrelated documentation.
