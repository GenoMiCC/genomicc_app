# patient_overview.spec

## Purpose

Extend the Example drug-microbiome dataset and the GenoMiCC app so that longitudinal stool-sample availability and patient-specific measurements can be visualized across real collection dates.

The first implementation should add a reusable Patient-wise / Longitudinal Overview visualization. The implementation should preserve the current overall app behavior and existing analyses while adapting the relevant example-dataset metadata to support longitudinal data.

This is an initial implementation specification. Keep the implementation modular and easy to revise later.

---

## 1. Example drug-microbiome dataset changes

Update the relevant metadata and example data files for the Example drug-microbiome dataset.

The current example appears to use approximately three stool-sampling stages for a patient, such as:

- baseline
- post_therapy_T1
- post_therapy_T2

Expand the example dataset so that the longitudinal structure is more realistic.

### Sampling design

Allow up to approximately 7 conceptual sampling timepoints across the dataset, but DO NOT require every patient to have all 7 timepoints.

Create irregular patient-specific longitudinal sampling patterns.

Examples:

- some patients may have only 2-3 stool samples
- some may have 4-5 samples
- some may have 6-7 samples
- some patients may have all samples within 2024
- some may span 2024-2025
- some may span 2024-2026
- some may have no baseline / pre-treatment sample
- some may have multiple pre-treatment samples
- some may only have post-treatment samples
- control patients should also have longitudinal samples
- collection dates should differ between patients rather than using identical dates/timepoints

Example:

Patient_01:
- 2024-02-17
- 2024-07-08
- 2025-03-23
- 2025-11-14
- 2026-06-06

Other patients should have different dates and different numbers of samples.

Do not artificially force a balanced longitudinal study design.

---

## 2. Metadata additions and restructuring

Adapt the relevant metadata categories so longitudinal information is explicit and machine-readable.

Where appropriate, add or standardize fields such as:

- patient_id
- sample_id
- collection_date
- relative_timepoint
- sampling_stage
- treatment_group
- treatment_status
- sample_type
- drug_auc

Recommended meanings:

### patient_id
Patient / participant identifier.

Example:
Patient_01

### sample_id
Unique biological sample identifier.

Example:
P01_S03

Each stool sample must have a unique sample_id.

### collection_date
Actual calendar collection date.

Use ISO format:

YYYY-MM-DD

Example:
2025-03-23

This should be the primary variable for calendar-time visualization.

### relative_timepoint
Optional time relative to a treatment/intervention.

Examples:
- Day_-14
- Day_0
- Day_30
- Day_90

This must remain separate from the calendar collection date.

### sampling_stage
Human-readable biological/clinical stage.

Suggested values may include:

- Pre-treatment
- During-treatment
- Post-treatment
- Follow-up
- Control

Do not use sampling_stage as a substitute for collection_date.

### treatment_group
Patient-level treatment grouping.

Examples:

- Chemotherapy
- Control

If other relevant treatment groups already exist in the dataset, preserve or adapt them rather than unnecessarily replacing them.

### treatment_status
Sample-level treatment relationship.

Suggested values:

- Pre-chemo
- During-chemo
- Post-chemo
- Control

A chemotherapy patient may therefore have both Pre-chemo and Post-chemo stool samples.

Control patients should not be incorrectly assigned chemotherapy statuses.

### sample_type
Example:

Stool

Keep this field extensible for possible future sample types.

### drug_auc
Numeric drug AUC value where available.

This field can later be used for color or marker-size encoding.

Do not invent a drug AUC value where it would not reasonably exist.

---

## 3. Missing-data handling

Because the metadata structure is being modified, explicitly introduce missing values where scientifically or logically appropriate.

Use NA / NaN consistently according to the data type and current project conventions.

Examples where missing values may be appropriate:

- drug_auc for control patients
- drug_auc when the measurement was not performed
- relative_timepoint if no intervention-relative time exists
- treatment timing fields for controls
- measurements unavailable for individual samples
- optional clinical variables not collected for every patient
- metadata that genuinely does not apply

Do NOT replace scientifically meaningful missing values with arbitrary zeros.

Do NOT assign fake categories simply to avoid missing data.

The example dataset should intentionally contain a reasonable amount of missing metadata so that the app is tested against realistic incomplete datasets.

Ensure all app components that consume the modified metadata handle NA / NaN gracefully.

Missing values must not cause:

- page crashes
- plotting errors
- invalid sorting
- filter failures
- broken group comparisons
- incorrect patient counts
- incorrect sample counts

When a field is used for coloring/grouping, the UI may either:

1. show missing values as an explicit "Missing" / "NA" category, or
2. omit those samples from that particular encoding

Choose the behavior that best matches the existing app conventions, but do not silently alter the underlying metadata.

---

## 4. New visualization: Patient-wise longitudinal overview

Add a patient-level longitudinal timeline plot.

Suggested section title:

Patient overview

or

Longitudinal overview

The underlying implementation should preferably remain generic enough to be reused for other entities/datasets later.

### Default plot structure

Y-axis:
patient_id

X-axis:
collection_date

Each stool sample is represented by a point.

Example conceptual structure:

Patient_01    ●──────●────────────●────────●──────●
Patient_02       ●────────●──●
Patient_03    ●──────────────●───────────────●
Patient_04             ●────●──────●────────────●

              2024          2025             2026

The x-axis must reflect the actual calendar spacing between dates.

Do not convert irregular sampling dates into equally spaced categorical timepoints.

---

## 5. Visualization modes

Provide at least two display options:

### Dots
Show individual sample points only.

### Dots + line
Show sample points and connect chronologically adjacent samples from the SAME patient.

Requirements:

- sort samples by collection_date before drawing lines
- never connect samples belonging to different patients
- lines represent repeated observations, not continuous biological measurements
- missing collection dates should not crash the plot

Suggested UI:

Display
- Dots
- Dots + line

---

## 6. Color encoding

Initially provide a metadata-based `Color by` selector.

At minimum support:

- None
- treatment_status
- treatment_group
- sampling_stage

Where available and appropriate, also allow other categorical metadata columns from the dataset.

Example:

Color by:
Treatment status

Possible categories:

- Pre-chemo
- During-chemo
- Post-chemo
- Control
- Missing

Do not hard-code the visualization so tightly that only chemotherapy status can be used.

If the existing app already has reusable metadata-column detection utilities, use them rather than duplicating logic.

---

## 7. Optional numeric encoding

If feasible without destabilizing the first implementation, add:

Size by:
- None
- numeric metadata variables

Examples:

- drug_auc
- drug concentration
- Shannon diversity
- metabolite abundance
- bacterial abundance

If this significantly complicates the initial implementation, keep the code structure ready for it but prioritize the patient timeline, dots/dots+line modes, and categorical coloring first.

Do not misuse categorical variables as marker-size values.

---

## 8. Patient ordering

Provide a sensible default patient order.

Preferred default:

patient_id

Optional future ordering may include:

- treatment group
- first collection date
- number of samples

The implementation should not assume patient identifiers are simple integers.

---

## 9. Tooltip / hover information

Each sample point should show useful metadata on hover where available.

Suggested fields:

- patient_id
- sample_id
- collection_date
- sampling_stage
- treatment_group
- treatment_status
- relative_timepoint
- drug_auc

Do not display fields that are absent from the actual dataset.

Show NA cleanly rather than exposing Python-specific representations unnecessarily.

---

## 10. Filtering behavior

The timeline should respect relevant dataset/app filters.

If the app has already been subset using metadata filters, the Patient overview should use the same active sample cohort rather than reverting to the full raw example dataset.

Counts shown elsewhere in the app should remain consistent with the active subset.

The plot must continue to function when:

- only one patient remains
- only one sample exists for a patient
- treatment groups are missing
- some collection dates are missing
- selected color metadata contains NA
- controls and chemotherapy patients appear together

---

## 11. Preserve existing app functionality

This change must not break the current app architecture or existing analyses.

Before modifying existing metadata field names, identify where those fields are currently used.

Where possible:

- preserve backwards compatibility
- adapt mappings/loaders centrally
- avoid duplicating metadata concepts
- avoid changing unrelated analyses
- avoid introducing dataset-specific hard-coded assumptions into shared analysis functions

Any existing analysis relying on:

- sample_id
- patient grouping
- sampling stage
- treatment group
- microbiome abundance
- metabolomics abundance
- drug-related variables

must continue to work after the example metadata changes.

If an existing column must be renamed, update all relevant references consistently.

---

## 12. Generalize the component for future datasets

Although the first implementation is for the Example drug-microbiome dataset, design the plotting logic around the more general structure:

entity + date/time + sample + optional categorical/numeric metadata

Conceptually:

Entity:
patient_id

Date:
collection_date

Color:
categorical metadata

Size:
optional numeric metadata

This should make the same component reusable later for:

- longitudinal microbiome datasets
- longitudinal metabolomics datasets
- clinical cohorts
- drug-intervention studies
- organoid experiments
- repeated cell-culture experiments
- animal studies
- other repeated-measures datasets

Avoid naming core plotting functions specifically around chemotherapy if a generic longitudinal name is sufficient.

---

## 13. Future use cases to keep in mind

Do not necessarily implement all of these now, but structure the data and code so they remain possible.

### Sampling availability
Show when each patient was sampled and how dense longitudinal coverage is.

### Treatment exposure
Color points as Pre-chemo / During-chemo / Post-chemo / Control.

### Drug AUC
Use AUC as a future color or size variable.

### Microbiome diversity
Map Shannon diversity or another alpha-diversity measure over time.

### Individual bacterial taxa
Allow the abundance of a selected bacterial feature to be visualized over the patient timeline.

### Metabolite trajectories
Allow selected metabolite abundances to be mapped over time.

### Clinical response
Color patients/samples by response categories where available.

### Individual patient trajectory
Future second-level plot:

Select one patient and show a numeric feature against collection_date.

Potential Y-axis variables:

- drug_auc
- drug concentration
- Shannon diversity
- metabolite abundance
- bacterial abundance
- clinical measurement

Treatment events could later be overlaid as annotations.

---

## 14. Important distinction between time variables

Keep these separate:

collection_date
relative_timepoint
sampling_stage

Example:

collection_date = 2025-03-23
relative_timepoint = Day_30
sampling_stage = Post-treatment

They represent different concepts and must not be collapsed into one field.

Two patients may both be Day_30 Post-treatment while having completely different calendar dates.

---

## 15. Example-data realism

The example dataset should deliberately demonstrate the functionality rather than being perfectly balanced.

Include variation in:

- number of samples per patient
- collection intervals
- calendar years
- availability of pre-treatment samples
- treatment status
- control patients
- missing metadata
- numeric measurements

However, keep the generated example internally coherent.

Examples:

- a control patient should not randomly become Post-chemo
- chronological order must be valid
- sample_id values must remain unique
- repeated samples should point to the correct patient
- treatment metadata should not contradict patient-level grouping

Use deterministic example generation if the current example dataset is generated programmatically, so the sample data do not unexpectedly change between app runs.

---

## 16. First implementation priority

Prioritize the following in this iteration:

1. Update the relevant Example drug-microbiome metadata.
2. Add realistic irregular longitudinal stool collection dates.
3. Increase the possible longitudinal sampling structure to approximately 7 conceptual timepoints without requiring all patients to have all timepoints.
4. Include chemotherapy and control patients.
5. Include pre-treatment and post-treatment observations where appropriate.
6. Add realistic NA / NaN values where variables are unavailable or not applicable.
7. Ensure existing app pages and analyses still work with the revised metadata.
8. Add the Patient / Longitudinal Overview plot.
9. Plot patient_id on Y and actual collection_date on X.
10. Provide Dots and Dots + line modes.
11. Provide categorical Color by functionality.
12. Ensure filtering and missing values are handled safely.

Do not over-engineer the first version.

The main goal is to establish a reliable longitudinal metadata structure and a reusable patient timeline visualization while keeping the rest of the app functional.
