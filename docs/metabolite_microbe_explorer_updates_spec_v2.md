# Metabolite–Microbe Explorer — Visualization Updates Spec

**Scope:** Update only the affected visualization sections of the existing Metabolite–Microbe Explorer prototype. Do not redesign unrelated parts of the page.

## 1. Remove Ranking tab

Remove the standalone **Ranking** tab entirely.

The ranking view is redundant with the metabolite–strain and strain–metabolite profile views, where ordering can already communicate relative measurements.

Update tab numbering/order accordingly.

---

## 2. Strain–metabolite profile

Update the **strain–metabolite profile** so its orientation matches the metabolite–strain profile.

### Current
- y-axis: metabolite
- x-axis: measurement value

### Change to
- **x-axis: metabolite**
- **y-axis: measurement value**

The two reciprocal profile tabs should therefore use the same visual orientation:

- categories on the x-axis;
- measured concentration/intensity on the y-axis;
- replicate points/distribution shown using the existing plot style.

Do not otherwise change the purpose of this tab.

---

## 3. Heatmap

### 3.1 Controls

Keep the heatmap controls compact and place related controls close together.

Suggested single-row layout:

```text
Display values | Cluster strains | Cluster metabolites | Color palette
```

Reduce the unnecessary horizontal gap between **Cluster strains** and **Cluster metabolites**.

Add a small **Color palette** selector with only a few useful heatmap palettes. Keep the list intentionally short, for example:

- Viridis
- RdBu
- Blue–Red
- Plasma

Use an appropriate default for the selected display mode. In particular, a diverging palette centered around zero is preferable for metabolite-wise z-scores.

Do not add a large palette catalogue.

### 3.2 Rename scaling option

Rename:

```text
Metabolite-wise scaled
```

to:

```text
Metabolite-wise scaled (z-score)
```

The display options should therefore be:

```text
Raw
Log-transformed
Metabolite-wise scaled (z-score)
```

### 3.3 Dendrograms

When hierarchical clustering is enabled, show the clustering tree rather than only silently reordering the matrix.

- **Cluster strains ON** → show the strain/column dendrogram above the heatmap.
- **Cluster metabolites ON** → show the metabolite/row dendrogram on the left side of the heatmap.
- **Both ON** → show both dendrograms.
- **Clustering OFF for a dimension** → preserve the existing/original order for that dimension and do not show its dendrogram.

The heatmap ordering must correspond to the displayed dendrogram leaves.

Keep the dendrograms visually compact so they support interpretation without dominating the heatmap.

Use the existing hierarchical-clustering implementation/distance/linkage settings unless there is a clear implementation reason to change them. If the current metric/linkage is not already stated in the UI, display the actual method being used in the information expander described below. Do not claim Euclidean/Ward unless that is what the code actually uses.

### 3.4 Minimal information expander

Add a small expander below or near the heatmap controls:

```text
How are heatmap values and clustering calculated?
```

Keep the content brief.

Suggested content:

**Display values**
- **Raw:** measured concentration/intensity in the original scale.
- **Log-transformed:** log-transformed measurements, useful for compressing large differences between values.
- **Metabolite-wise scaled (z-score):** each metabolite is standardized across strains. Positive values are above that metabolite's average across strains; negative values are below it. These values are relative patterns, not concentrations.

**Clustering**
- Clustering groups strains or metabolites with similar profiles and reorders the heatmap accordingly.
- The dendrogram shows the resulting hierarchical relationships.
- State the actual distance metric and linkage method used by the implementation.

Do not turn this into a long methodological description.

---

## 4. Replicate QC

Redesign the existing replicate-variability plot. The current box/point presentation is too similar to the first profile tabs and does not clearly communicate its QC purpose.

Rename the section/tab:

```text
Replicate QC
```

Purpose:

> Identify strain–metabolite combinations where replicate measurements disagree.

### 4.1 Controls

Keep controls minimal:

```text
Metric | Metabolite | Higher-variability threshold
```

**Metric**
- CV (%)
- SD

**Metabolite**
- All metabolites
- individual metabolite selection

**Higher-variability threshold**
- Default: **20% CV**
- Allow the user to change the threshold when **CV (%)** is selected.
- Keep this as one compact numeric input; do not add a complex threshold configuration UI.
- The threshold is a QC flag for interpretation, not a universal biological pass/fail rule.

For **SD**, do not apply the CV percentage threshold.

### 4.2 Summary statement

When CV is selected, show one concise factual statement above the visualization:

> **17 of 200 measurements show higher replicate variability**

Calculate these numbers dynamically.

Directly underneath in smaller text:

> Higher variability: CV > 20%

Use the user's selected threshold if changed.

Do **not** automatically state that replicates are “generally consistent” or “poorly consistent.” Avoid qualitative conclusions unless they are explicitly defined by the chosen threshold.

### 4.3 All metabolites → QC heatmap

When **All metabolites** is selected, show a QC heatmap:

```text
rows    = metabolites
columns = strains
cells   = selected replicate variability metric
```

For CV:

```text
cell = CV (%)
```

The visualization should make it easy to locate strain–metabolite combinations with greater replicate disagreement.

Use a clear color-scale interpretation such as:

```text
Lower variability ← CV (%) → Higher variability
```

For CV, visually distinguish cells above the selected threshold where practical, without making the heatmap visually noisy.

Hover should expose the underlying replicate information where available:

```text
Metabolite
Strain
Replicate values
Mean
SD
CV (%)
```

### 4.4 Individual metabolite → ordered QC plot

When one metabolite is selected, replace the heatmap with a sorted strain-level QC plot.

For example:

```text
Strain A   4%
Strain B   8%
Strain C   24%
Strain D   39%
```

Requirements:

- one value per strain for the selected metric;
- order strains from lower to higher variability;
- clearly label the metric;
- when CV is selected, indicate the selected higher-variability threshold on the plot where practical;
- retain replicate values in hover.

This plot should answer:

> Which strains have the most disagreement between replicates for this metabolite?

### 4.5 CV calculation

For each metabolite × strain combination:

```text
mean = mean(replicate measurements)
SD   = standard deviation(replicate measurements)
CV % = (SD / mean) × 100
```

Handle zero or near-zero means safely. Do not report misleading infinite CV values; flag or represent these combinations appropriately.

With only two replicates, treat CV and SD as descriptive QC measures rather than robust estimates of biological variability.

### 4.6 Minimal Replicate QC information expander

Add:

```text
How is replicate variability calculated?
```

Keep it short.

Suggested content:

- **CV (%)** expresses replicate variation relative to the mean measurement. Lower CV means the replicate measurements are closer relative to their measured level; higher CV means greater disagreement.
- **SD** shows the absolute spread between replicate measurements in the original measurement units.
- **20% CV** is the default flag used in this prototype to highlight measurements for review. It is a user-adjustable QC threshold, not a universal pass/fail standard.
- With two replicates, these metrics are intended as descriptive QC indicators.

---

## 5. Acceptance criteria

The update is complete when:

1. The Ranking tab is removed.
2. Strain–metabolite profile uses metabolites on the x-axis and measurement value on the y-axis.
3. Heatmap controls are compact, with Cluster strains and Cluster metabolites positioned close together.
4. A small heatmap color-palette selector is available.
5. `Metabolite-wise scaled` is renamed to `Metabolite-wise scaled (z-score)`.
6. Clustered strains display a column dendrogram.
7. Clustered metabolites display a row dendrogram.
8. The heatmap order matches the dendrogram leaves.
9. A minimal heatmap/clustering information expander explains Raw, Log-transformed, z-score, and the actual clustering method.
10. Replicate variability is renamed/redesigned as **Replicate QC**.
11. CV and SD remain available.
12. CV uses a default 20% higher-variability threshold that the user can change.
13. The CV summary states how many measurements exceed the selected threshold without making unsupported qualitative claims.
14. All-metabolite Replicate QC uses a metabolite × strain variability heatmap.
15. Single-metabolite Replicate QC uses an ordered strain-level variability plot.
16. Replicate-level values and calculated QC metrics are available in hover where practical.
17. A minimal Replicate QC expander explains CV, SD, the threshold, and the limitation of having two replicates.
18. No unrelated visualization or analysis sections are changed.
