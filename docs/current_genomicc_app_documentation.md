# Current GenoMiCC App Documentation

## 1. Purpose and goal of the app

The GenoMiCC app is a Streamlit-based scientific data portal for exploring processed multi-omics datasets from the GenoMiCC consortium. Its current goal is to help users inspect, validate, preview, and analyze example datasets that connect microbiome, metabolomics, clinical metadata, drug-response, immune, transcriptomic, proteomic, imaging, spatial, and other project-specific data types.

The app is designed as an integration and exploration layer, not as a raw-data processing pipeline. It assumes that sequencing reads, mass-spectrometry files, imaging data, and other instrument outputs have already been processed upstream. The portal works with processed tables such as sample metadata, abundance matrices, feature annotations, clinical metadata, drug-response tables, and validation evidence.

At a practical level, the app helps users answer questions such as:

- Which example datasets are available for each consortium project?
- Which omics or metadata layers exist in a selected dataset?
- How are files in a dataset connected?
- Which biological samples or patients are represented?
- What metadata attributes are available for filtering or interpretation?
- What can be previewed, downloaded, or analyzed?
- How do microbial features, metabolite features, treatment response, drug similarity, and candidate mechanisms relate in the P1 demonstration dataset?

The app currently contains deterministic synthetic/example datasets for projects P1–P8. P1 is the most analysis-complete example. P2–P8 are smaller project-specific demonstration datasets showing how additional data types can be represented in the portal.

## 2. Overall architecture

The app is organized as a Streamlit multipage application.

```text
app.py
    └── Streamlit navigation
pages/
    ├── Homepage
    ├── Data Explorer
    ├── Upload & Explore
    ├── Overview
    ├── Microbiome
    ├── Metabolomics
    ├── Treatment Effects
    ├── Drug Response Integration
    └── Multi-Omics Integration
src/
    ├── analysis/          scientific calculations
    ├── components/        reusable Streamlit UI components
    ├── data/              discovery, validation, ingestion, loading
    ├── services/          exports and serialization
    └── visualization/     Plotly figure builders
file_storage/
    └── P1–P8 example datasets
```

Dataset discovery is file-role driven. Each dataset folder contains an `example_dataset_metadata.yaml` or `dataset_metadata.yaml` file that maps semantic roles such as `sample_metadata`, `clinical_metadata`, `microbiome`, `metabolomics`, `taxonomy`, or `proteomics` to actual filenames. The app uses these YAML files to discover available datasets and determine which omics types and files are available.

The most important linking identifier is usually `sample_id`, but the Data Explorer does not assume every file has the same row unit. Some files have one row per sample, while others have one row per feature, metabolite, taxon, drug, gene, relationship, animal, or assay record. Clinical metadata can also use `pat_id` to link longitudinal samples from the same dummy patient.

## 3. Data model and supported input concepts

### 3.1 Registered example datasets

Registered datasets live under `file_storage/`. Each project folder can contain one or more dataset folders. The current example layout includes:

- P1: drug-microbiome-metabolomics dataset with clinical metadata and drug-response/candidate evidence files.
- P2: spatial CRC dataset with sample metadata, spatial features, and transcriptomics.
- P3: bacteria-organoid dataset with bacterial abundance, drug-screen, and metabolic-assay measurements.
- P4: metabolite-immune dataset with clinical metadata, metabolomics, metabolite annotations, and immune phenotype.
- P5: PDO signalling dataset with transcriptomics, phenotype, and treatment response.
- P6: cell-plasticity dataset with single-cell transcriptomics, epigenomics, and microbiome.
- P7: translation dataset with clinical metadata, RNA-seq, Ribo-seq, and proteomics.
- P8: organ-chip dataset with imaging, bacterial abundance, and drug response.

### 3.2 Temporary uploaded datasets

The Upload & Explore page can validate processed user uploads and store them in a temporary session-specific folder. Temporary datasets are added to Streamlit session state and become available in compatible analysis pages and the Data Explorer during that browser session.

### 3.3 Required and accepted upload structure

For uploads, the app requires:

- A sample metadata table with at least `sample_id` and `project_id`.
- At least one processed omics table.

Accepted processed table formats:

- CSV
- TSV
- Parquet

Accepted omics table shapes:

- Wide format: `sample_id` plus one column per feature.
- Tidy format: `sample_id`, `feature_id`, `value`, which is internally pivoted to wide format.

Explicitly rejected raw formats include:

- FASTQ / FQ
- mzML / mzXML
- vendor `.raw`
- other upstream instrument/raw-data outputs

The portal does not perform read alignment, taxonomic profiling, metabolite feature calling, image segmentation, or other raw-data processing.

## 4. Navigation and pages

The app is launched through `app.py`, which defines the top-level navigation:

- Homepage
- Data Explorer
- Upload & Explore
- Overview
- Microbiome
- Metabolomics
- Treatment Effects
- Drug Response Integration
- Multi-Omics Integration

Each page is described below.

## 5. Homepage

### Goal

The Homepage introduces the portal and explains its scientific scope at a high level.

### Main content

The page states that the portal is a modular prototype for integrating processed sequencing, metabolomics, proteomics, and drug-response datasets. It also warns users that raw sequencing and instrument-data processing are not performed in the portal.

### Inputs

There are no user data inputs on this page.

### Outputs

The page outputs introductory text and a reminder that the app works with processed data only.

### Current status

The Homepage still includes a documentation to-do note. The new document you are reading can be used as the basis for replacing or improving that placeholder.

## 6. Data Explorer

### Goal

The Data Explorer is the primary dataset-inspection page. Its purpose is to help users understand what is inside each example dataset before performing analysis. It is intended to answer, near the top of the page:

- What project or dataset am I looking at?
- What is this dataset about?
- How many biological samples and patients are represented?
- Which data types are available?
- Which files belong to which data type?
- What are the dimensions of each file?
- How are files related?
- Which file can I preview or download?
- Which sample or clinical metadata attributes are available?

### Main controls

The page begins with dataset selection controls:

- `Project`: filter by consortium project or view all projects.
- `Omics type`: filter datasets by available data type, such as microbiome, metabolomics, proteomics, transcriptomics, or clinical metadata.
- `Dataset`: select the dataset to inspect.

The omics filter is driven dynamically from the dataset YAML metadata. For example, clinical metadata appears as an option when `clinical_metadata` is listed in a dataset’s `omics` metadata.

### About this dataset

For known example datasets, the page shows a project-specific “About this dataset” section. This combines:

- A short dataset description.
- Bullet-point explanatory text based on the project context.
- Common identifiers such as `sample_id` and, where relevant, `pat_id`.
- Producing group.
- Available omics.

The scientific context is project-specific, but the claims about available files are based on the actual repository files.

### Compact dataset summary

The page summarizes:

- `Biological samples`: counted from `sample_metadata.sample_id`, not from arbitrary file row counts.
- `Patients`: counted from `pat_id` when available.
- `Data types`: number of omics/data types listed in the selected dataset metadata.
- `Files`: number of files listed in the dataset YAML file.

This avoids implying that every table row is a biological sample. For example, P1 can have sample-level metadata, metabolite annotations, taxonomy rows, candidate-gene rows, and assay rows, each with different row units.

### Dataset structure visualization

The Dataset Structure section dynamically builds a schema-style visual representation from the selected dataset’s files.

The hierarchy is:

```text
Selected dataset
    → Data type group
        → File cards
```

Examples of data type groups include:

- Metadata
- Microbiome
- Metabolomics
- Transcriptomics
- Proteomics
- Epigenomics
- Drug response
- Phenotype / immune
- Spatial / imaging
- Mechanistic evidence
- In vivo templates

`sample_metadata` and `clinical_metadata` are grouped together under Metadata. Each group has a distinct muted color family. Each leaf card shows:

- Human-readable file role.
- Actual filename.
- Dimensions using the most appropriate unit, such as:
  - samples × attributes
  - samples × features
  - taxa × attributes
  - metabolites × attributes
  - drugs × attributes
  - genes × attributes
  - relationships × attributes

This visualization is not hard-coded for P1. It is generated dynamically from the selected dataset’s file roles and actual file dimensions.

### File preview

The page retains a file preview workflow:

- Users choose a file role from a selector.
- The selector labels are connected to the schema structure, for example `Metadata · Sample metadata (sample_metadata)`.
- The app previews the first 30 rows.
- Users can download the full selected table as CSV.

### Metadata attribute levels

When previewing `sample_metadata` or `clinical_metadata`, the page shows a metadata-level summary table. For every column, it reports:

- `ATTRIBUTES`
- `LEVELS`
- `COUNTS`

This helps users quickly understand which metadata variables exist and what categorical levels or repeated values they contain.

### Inputs

The Data Explorer reads:

- Dataset YAML metadata.
- Files listed in the selected dataset’s `files` mapping.
- Temporary uploaded datasets stored in Streamlit session state.

### Outputs

The page outputs:

- Dataset description and project context.
- Summary metrics.
- Dynamic schema visualization.
- Preview of selected files.
- Metadata attribute-level tables.
- Downloadable full selected file.

## 7. Upload & Explore

### Goal

Upload & Explore allows users to validate and temporarily register processed datasets for exploration. It is designed to ensure uploaded files are connected by sample identifiers before the user tries to analyze them.

### Main modes

The page has two modes:

1. Use preloaded example data.
2. Upload custom processed files.

The preloaded example contains six synthetic linked samples across sample metadata, amplicon, WGS, metabolomics, and proteomics.

### Inputs

Required:

- Sample metadata table.

Optional processed omics files:

- Amplicon abundance.
- WGS abundance.
- Metabolomics abundance.
- Proteomics abundance.

Files can be CSV, TSV, or Parquet.

### Validation

The validation checks include:

- Required sample metadata.
- Presence of `sample_id` and `project_id`.
- Missing or duplicated sample IDs.
- At least one processed omics table.
- Wide or tidy omics table structure.
- Numeric feature columns.
- Duplicate sample rows.
- Duplicate feature columns.
- Cross-file sample ID overlap.
- Missing taxonomy or metabolite annotation warnings where relevant.
- Capability flags for downstream analyses.

If multiple omics files are uploaded, only sample IDs shared by the metadata and every uploaded omics table are retained.

### Dataset information fields

The user provides:

- Dataset name.
- Project.
- Producing group.
- Optional description.

### Outputs

The page outputs:

- Validation errors, warnings, and information.
- Sample connectivity table.
- Available analyses table.
- Temporary dataset record when validation succeeds.
- Download buttons for example processed tables.

Temporary datasets are not written into permanent consortium storage. They are stored in an isolated operating-system temporary folder and registered in the current Streamlit session.

## 8. Overview

### Goal

The Overview page provides a compact summary of the current P1-style example analysis environment.

### Current content

It shows:

- Samples.
- Donors.
- Treatments.
- Microbiome features.
- Metabolite features.
- Omics layers.
- A static dataset-availability table.
- Future-module placeholders.

### Inputs

The page loads:

- Filtered sample metadata.
- Taxonomy table.
- Metabolite annotation table.

### Outputs

The page outputs metric cards and a dataset availability table.

### Relationship to Data Explorer

Some functionality overlaps with the Data Explorer, especially summary counts, available omics, and dataset-availability concepts. The redesigned Data Explorer now provides a richer and more dynamic dataset summary. The Overview page is still present, but future cleanup could simplify it or redirect dataset-summary use cases to the Data Explorer.

## 9. Microbiome

### Goal

The Microbiome page supports microbiome-focused analyses for registered or compatible temporary datasets.

### Dataset requirements

The selected dataset must contain a microbiome-compatible layer. Temporary datasets can use uploaded amplicon, WGS, or microbiome tables through the sequencing-role selector.

### Inputs

The page reads:

- Sample metadata.
- Microbiome/amplicon/WGS abundance table.
- Taxonomy table when available.

For registered P1-style datasets, global sidebar filters are applied. Temporary uploaded datasets are normalized so missing donor, treatment, control, pair, or taxonomy fields receive fallback values where possible.

### Analysis groups

The page has two analysis groups:

1. Diversity.
2. Taxonomic response.

### Analyses

#### Alpha diversity

Calculates:

- Shannon diversity.
- Simpson diversity.
- Observed taxa/features.

If matched DMSO and treatment metadata are available, it shows paired treatment plots and runs either Wilcoxon or paired t-test. If pairing metadata are unavailable, it shows a per-sample scatter plot without paired statistics.

Outputs:

- Plotly figure.
- Result table.
- Downloadable displayed results.
- Parameters metadata.

#### Beta diversity

Calculates PCoA using:

- Bray-Curtis distance.
- Jaccard distance.

Users choose a coloring variable such as treatment or donor.

Outputs:

- Ordination plot.
- PCoA score table.
- Distance matrix.
- Downloadable figure, table, matrix, and parameters.

#### Composition

Shows taxonomic composition at selected levels:

- Phylum.
- Class.
- Family.
- Genus.
- Species.

Users choose the number of top taxa to display.

Outputs:

- Composition plot.
- Downloadable figure and displayed data.

#### Differential abundance

For temporary uploads, this is unavailable in the current prototype. For the example registered data, the page shows a labelled demo result only and warns that it is not a valid compositional differential-abundance method. A real implementation would require a method such as ANCOM-BC2.

## 10. Metabolomics

### Goal

The Metabolomics page supports global metabolomics structure, differential feature analysis, and metabolite class enrichment.

### Dataset requirements

The selected dataset must contain metabolomics data.

### Inputs

The page reads:

- Sample metadata.
- Metabolomics abundance table.
- Optional metabolite annotations.

For registered datasets, global filters are applied. For temporary datasets, the uploaded sample metadata and metabolomics table are loaded directly.

### Analysis groups

The page has two analysis groups:

1. Global structure.
2. Feature response.

### Analyses

#### PCA / PCoA

Users choose:

- PCA.
- PCoA using Bray-Curtis.

Users also choose a metadata variable for coloring.

Outputs:

- Ordination plot.
- Score table.
- Optional distance matrix.
- Downloadable figure, table, matrix, and parameters.
- A heatmap of top-variable features.

#### Differential metabolites

Requires:

- Treatment metadata.
- Matched DMSO controls.
- Pair metadata.

The analysis performs paired differential testing for a selected treatment and merges metabolite annotations when available.

Outputs:

- Volcano plot.
- Differential result table.
- Significant metabolite heatmap when features pass the threshold.
- Downloadable displayed/full results and parameters.

#### Pathway / class enrichment

Requires:

- Metabolite annotations with HMDB-like category fields.
- Matched treatment/control metadata.

Users choose the annotation level, such as superclass, class, or subclass.

Outputs:

- Enrichment scatter plot.
- Enrichment table.
- Downloadable outputs and parameters.

## 11. Treatment Effects

### Goal

The Treatment Effects page explores how drug effects in monoculture or synthetic drug similarity relate to community-level or omics-level responses.

### Dataset requirements

This page currently uses the registered P1 example dataset. It is unavailable for temporary uploads because it requires treatment/control metadata and a compatible single-strain response table.

### Inputs

The page reads:

- Sample metadata.
- Microbiome matrix.
- Metabolomics matrix.
- Single-strain response table.
- Drug metadata.

### Analysis groups

1. Community prediction.
2. Drug similarity.

### Analyses

#### Strain vs community

Compares monoculture growth inhibition with community abundance changes for a selected drug.

Users choose:

- Spearman correlation.
- Pearson correlation.
- Drug.

Outputs:

- Scatter plot of growth inhibition vs delta abundance.
- Across-drug correlation summary.
- Bar plot colored by FDR.
- Downloadable results and parameters.

#### Prediction agreement

Shows an exploratory baseline-abundance × monoculture-inhibition model. The page warns that this is not a validated biological model.

Outputs:

- Agreement table.
- Downloadable results and parameters.

#### Chemical similarity

Uses deterministic synthetic fingerprints to compute Tanimoto similarity between drugs.

Outputs:

- Similarity heatmap.
- Network visualization at selected edge threshold.
- Downloadable matrix, figure, nodes, edges, GraphML, and parameters.

#### Biological similarity

Compares drug response vectors in either the microbiome or metabolome layer.

Users choose:

- Response layer.
- Similarity metric: Spearman, Pearson, Cosine, or Bray-Curtis.

Outputs:

- Similarity heatmap.
- Network visualization.
- Downloadable outputs.

#### Chemical vs biological

Compares synthetic chemical similarity with biological response similarity using a Mantel-style permutation test.

Outputs:

- Scatter plot.
- Test statistic and permutation p-value.
- Downloadable outputs and parameters.

## 12. Drug Response Integration

### Goal

Drug Response Integration is the most integrated P1-focused page. It follows a selected drug through community response, metabolic response, candidate mechanisms, and validation evidence.

### Dataset requirements

Requires a dataset with microbiome and metabolomics layers plus P1-style drug metadata, treatment/control metadata, metabolite annotations, candidate-gene files, validation-evidence files, and assay templates. It is unavailable for temporary uploads.

### Inputs

The page reads:

- Sample metadata.
- Drug metadata.
- Metabolite annotations.
- Taxonomy.
- Microbiome matrix.
- Metabolomics matrix.
- Candidate genes.
- Validation evidence.
- Single-species assay data.
- Single-enzyme assay data.
- Animal and animal-measurement templates.

### Analysis groups

1. Community response.
2. Metabolic response.
3. Candidate mechanisms.
4. Validation evidence.

### Analyses

#### Structure & community

Asks whether structurally similar drugs produce more similar microbial-community profiles within the same donor.

Outputs:

- Grouped comparison or continuous relationship plot.
- Statistical details.
- Downloadable result tables, figure, and parameters.

#### Donor variability

Ranks drugs by variability in microbiome response across donors. Users choose whether to focus on Bray-Curtis community composition or Shannon alpha diversity.

Outputs:

- Donor variability plot.
- Response-level details.
- Downloadable results.

#### Differential metabolites & HMDB enrichment

Shows metabolite subclass enrichment among features changed by a selected drug.

Outputs:

- Bar plot.
- Enrichment details.
- Downloadable results and parameters.

#### Drug clustering

Clusters drugs by metabolite-subclass enrichment profiles.

Users choose:

- Distance metric.
- Linkage method.

Outputs:

- Clustered heatmap.
- Cluster assignment table.
- Downloadable outputs.

#### Mode-of-action patterns

Summarizes whether drugs sharing broad demo modes of action repeatedly affect similar metabolite subclasses.

Outputs:

- Scatter plot.
- Summary table.

#### Candidate biotransformation

Prioritizes candidate drug-associated metabolites using parent/candidate metabolite feature annotations and metabolomics correlations.

Outputs:

- Candidate metabolite ranking plot.
- Candidate table.
- Downloadable outputs.

#### Candidate microbes

Links a candidate metabolite to associated microbial species.

Outputs:

- Ranked species associations.
- Candidate flow/network visualization.
- Downloadable association tables, network nodes/edges, GraphML, and parameters.

#### Candidate genes

Shows precomputed candidate-gene prioritization for associated species. Sequence homology is treated as prioritization evidence, not proof of enzyme activity.

Outputs:

- Candidate gene table.
- Downloadable results.

#### Evidence ladder

Displays validation-evidence status for candidate drug-metabolite-species-gene relationships.

Outputs:

- Evidence matrix plot.
- Evidence table.
- Downloadable results.

#### Single-species assay

Shows time-course assay data when available.

Outputs:

- Time-course plot.
- Replicate-aware summary table.
- Downloadable outputs.

#### Single-enzyme assay

Currently reports that enzyme-assay data are not available in the example dataset, while documenting the expected schema.

#### In vivo validation

Currently reports schema availability but no real in vivo validation result. It expects animal metadata, groups, time points, linked samples, and relevant drug, metabolite, tumor, microbiome, or survival measurements.

## 13. Multi-Omics Integration

### Goal

The Multi-Omics Integration page examines feature-level associations between a sequencing layer and metabolomics.

### Dataset requirements

The selected dataset must include:

- Microbiome or compatible sequencing data.
- Metabolomics data.

Temporary uploaded datasets can be used if they include a sequencing table and metabolomics.

### Inputs

The page reads:

- Sample metadata.
- Microbiome/amplicon/WGS matrix.
- Metabolomics matrix.

For registered datasets, users can select a treatment and donor filter. For temporary uploads, users can select the sequencing table role and optionally donor where available.

### Analysis

The analysis calculates Spearman feature associations between microbiome/sequencing features and metabolomics features.

Users choose:

- Minimum absolute correlation.
- Maximum FDR.

### Outputs

- Microbiome × metabolite heatmap.
- Table of strongest positive and negative associations.
- Optional network for associations passing thresholds.
- Downloadable figure, displayed results, full results, matrix, node/edge tables, GraphML, and parameters.

The page also states that future method interfaces could include Pearson, distance correlation, SparCC, and joint-RPCA, but only Spearman is calculated in the current prototype.

## 14. Download behavior

Most analysis pages use shared download controls. Depending on the analysis, downloads may include:

- Interactive Plotly HTML.
- PNG/SVG figures if static rendering is available.
- Displayed CSV results.
- Full CSV results.
- Numeric matrices.
- YAML parameter records.
- Network node tables.
- Network edge tables.
- GraphML network files.

Filenames are generated from:

```text
dataset_id + analysis + selection + extension
```

The Data Explorer separately provides a full selected table download for whichever dataset file is being previewed.

## 15. Current example clinical metadata behavior

Clinical metadata is currently included for P1, P4, and P7.

### P1

P1 has a fuller clinical demonstration file with:

- 6 dummy patients.
- 3 longitudinal stool samples per patient.
- Baseline, Post_therapy_T1, and Post_therapy_T2 sampling stages.
- Therapy variables.
- Fluoropyrimidine/5-FU fields.
- DPD mutation.
- 5-FU AUC.
- Toxicity grades.
- Antibiotic use, diet, Bristol stool information, body size variables, and diagnosis fields.

P1 clinical samples are linked to sample metadata, microbiome, and metabolomics through `sample_id`. Longitudinal rows from the same patient are linked by `pat_id`.

### P4

P4 has minimal clinical metadata relevant to metabolite-immune recognition work. It includes clinical/sample context, sampling stage, immunotherapy context, immune-recognition status, and response-related fields. It links to metabolomics and immune phenotype by `sample_id`.

### P7

P7 has minimal clinical metadata relevant to translation control and drug tolerance. It includes therapy context, translation pathway context, and drug-tolerance status. It links to RNA-seq, Ribo-seq, and proteomics by `sample_id`.

## 16. Inputs and outputs by data type

### Sample metadata

Input role:

- `sample_metadata`

Typical columns:

- `sample_id`
- `project_id`
- `sample_type`
- experimental/treatment group fields
- optional `pat_id`
- optional donor/treatment/pair fields
- optional clinical selection fields

Used for:

- sample selection
- filtering
- plot coloring
- matching samples across omics tables
- determining biological sample counts in Data Explorer

### Clinical metadata

Input role:

- `clinical_metadata`

Typical columns:

- `pat_id`
- `sample_id`
- sampling date
- sampling stage
- diagnosis
- treatment context
- toxicity or project-relevant clinical variables

Used for:

- longitudinal sample interpretation
- patient-level linkage
- clinical-variable exploration in Data Explorer
- future clinical/omics plots

### Omics abundance matrices

Input roles include:

- `microbiome`
- `amplicon`
- `wgs`
- `metabolomics`
- `rnaseq`
- `riboseq`
- `proteomics`
- `transcriptomics`
- `single_cell_transcriptomics`
- `epigenomics`

Expected format:

```text
sample_id | feature_1 | feature_2 | ... | feature_n
```

Used for:

- ordination
- diversity
- differential testing
- correlation/association analysis
- feature heatmaps
- preview/download

### Annotation tables

Input roles include:

- `taxonomy`
- `metabolite_annotations`

Expected linkage:

- Usually `feature_id` connects annotation rows to feature columns or long-format feature IDs.

Used for:

- taxonomy labels
- metabolite labels
- class/HMDB-style enrichment
- feature interpretation

### Drug-response and validation tables

Input roles include:

- `drug_metadata`
- `single_strain_response`
- `candidate_genes`
- `validation_evidence`
- `species_assays`
- `enzyme_assays`
- `animals`
- `animal_measurements`

Used for:

- drug similarity analysis
- strain/community comparison
- candidate mechanism prioritization
- validation status visualization
- assay and in vivo evidence placeholders

## 17. Current limitations

The app is a prototype and has deliberate limitations:

- It uses synthetic demonstration data.
- Raw data processing is not supported.
- Most analyses are centered on the P1 example dataset.
- P2–P8 mostly demonstrate storage, discovery, preview, and schema concepts.
- Differential taxonomic abundance is demo-only and not compositional inference.
- UniFrac is disabled until a validated phylogenetic tree is supplied.
- PERMANOVA/PERMDISP are discussed but not implemented.
- Some advanced integrations such as SparCC, joint-RPCA, machine learning, and longitudinal modelling are future interfaces.
- Candidate biotransformation and species-metabolite links are prioritization evidence, not mechanistic proof.
- Enzyme and in vivo validation schemas exist, but the example files are mostly empty templates.

## 18. Recommended user workflow

A typical user workflow is:

1. Open Data Explorer.
2. Select a project or dataset.
3. Read “About this dataset”.
4. Check the compact dataset summary.
5. Inspect the Dataset Structure schema to understand available files and dimensions.
6. Preview `sample_metadata` or `clinical_metadata`.
7. Review Metadata attribute levels.
8. Preview omics or annotation files.
9. Download full tables if needed.
10. Move to Microbiome, Metabolomics, Multi-Omics Integration, Treatment Effects, or Drug Response Integration depending on which data types exist.

For new data:

1. Go to Upload & Explore.
2. Upload processed sample metadata and one or more processed omics tables.
3. Validate sample connectivity.
4. Register the temporary dataset for the session.
5. Inspect it in Data Explorer.
6. Use compatible analysis pages.

## 19. Developer notes

The app is intentionally modular:

- UI page code orchestrates selection, display, and downloads.
- Scientific functions live in `src/analysis`.
- Plot builders live in `src/visualization`.
- File discovery and loading live in `src/data`.
- Download serialization lives in `src/services`.

The Data Explorer now contains several helper functions for role classification, dynamic dimension descriptions, metadata summarization, and schema visualization. These could eventually be moved into reusable components if the same schema visualization is needed elsewhere.

Future work should consider:

- Moving the Data Explorer schema renderer into `src/components`.
- Unifying Overview with Data Explorer summary concepts.
- Adding real clinical/omics plotting for `clinical_metadata`.
- Improving temporary dataset page links.
- Updating tests so they match the newer patient-linked sample IDs and Black-formatted source code.
- Extending P2–P8 analysis support beyond preview/discovery.

