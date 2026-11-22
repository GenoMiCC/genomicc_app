# Multi-Omics Data Integration Portal

A preliminary Streamlit scientific portal connecting paired microbiome, metabolomics, drug-treatment, monoculture sensitivity, candidate mechanisms, and validation evidence. It is deliberately modular: UI pages orchestrate cached loaders, analytical functions, and Plotly figure builders without embedding scientific calculations in page code.

The sidebar contains only major scientific sections. Within each page the hierarchy is **Page → Analysis group → Analysis** and only the selected analysis is rendered. Statistical-test choices remain inside their relevant biological analysis.

## Processed Data Only

The portal is designed for integration and exploration of processed multi-omics data. It does not replace upstream sequencing, mass-spectrometry, imaging, or other raw-data processing pipelines. Raw reads and instrument files must be processed using an appropriate upstream workflow before upload.

## Supported Input Types

The top-level **Upload & Explore** page uses one unified workflow for shared sample metadata plus any combination of processed amplicon, WGS, metabolomics, and proteomics tables. User-facing uploads accept CSV, TSV, or Parquet in wide `sample_id + features` form or tidy `sample_id/feature_id/value` form. When multiple tables are supplied, only sample IDs present in metadata and every uploaded omics table are retained, preventing unlinked samples from entering cross-omics analyses. Validated matrices are converted to the portal's internal wide Parquet representation. Amplicon/WGS and metabolomics feed the existing analysis pages; proteomics is currently available for validation, storage, and preview.

## Unsupported Raw Data

FASTQ/FQ, mzML, mzXML, vendor `.raw`, raw imaging, and other instrument formats are explicitly rejected. The portal does not convert, align, call features from, or preprocess these inputs.

## Downloadable Outputs

Major analyses expose compact **Download results** controls. Depending on the analysis these include displayed and full CSV tables, underlying numeric matrices, YAML parameter records, interactive Plotly HTML, network node/edge CSVs, and GraphML. Plotly's toolbar provides client-side PNG capture. Server-side publication-sized PNG/SVG buttons appear when the optional Kaleido renderer is available; the portal remains functional without it. Downloads are generated in memory and never written into `file_storage/`.

Export filenames follow `<dataset_id>_<analysis>_<selection>.<extension>` and are sanitized. Displayed-result exports respect active thresholds and selections, while explicitly labelled full-result downloads retain the complete already-computed result.

## Application Architecture

```text
Streamlit UI and presentation
    ↓
service and scientific-analysis modules
    ↓
data-access, discovery and validation modules
    ↓
processed consortium datasets in file_storage/
```

Scientific calculations in `src/analysis` do not import Streamlit and can be called directly from Python. `src/services/exports.py` provides framework-independent serialization and reproducibility metadata. Streamlit session state stores only presentation choices and references to temporary uploads; validated tables reside in an isolated operating-system temporary directory and are not persistent consortium storage.

## Install and run

Python 3.11 or newer is recommended.

```bash
pip install -r requirements.txt
streamlit run app.py
```

The repository includes example datasets for P1–P8. To regenerate the demo files:

```bash
python -m src.data.demo_data
```

Run tests with `python -m pytest -q`.

## Architecture

```text
.
├── app.py
├── pages/                 # Streamlit pages registered in app.py
├── src/
│   ├── analysis/          # pure analytical and validation functions
│   ├── components/        # filters, metrics, future-module cards
│   ├── data/              # data access, validation, and preparation commands
│   ├── services/          # result serialization and exports
│   ├── visualization/     # reusable Plotly figure builders
│   └── config.py
├── file_storage/
│   ├── P1/ … P8/         # shallow project/dataset folders
│   └── */*/example_dataset_metadata.yaml
├── data/example/          # six-sample linked upload examples
├── metadata/
│   └── example_projects.csv
└── tests/                 # automated checks run by pytest
```

See the [source guide](src/README.md) for folder contents and the [test guide](tests/README.md) for test commands.

Files beginning with `example_` contain synthetic demonstration data and should be replaced with real project data when available.

Each dataset has one small YAML file that maps semantic roles such as `sample_metadata`, `microbiome`, and `taxonomy` to filenames. Discovery scans only direct dataset folders under each project and builds a cached in-memory catalogue; there is no database registry. The bundled omics matrices under `file_storage/` are wide TSV files with `sample_id` followed by feature columns. DuckDB can filter and reshape the analytical P1 tables before browser display.

## Adding or replacing consortium datasets

The current example is `file_storage/P1/example_drug_microbiome_dataset/`. A future real dataset should be placed at a path such as `file_storage/P1/drug_microbiome_dataset/`, use `dataset_metadata.yaml`, and can use ordinary filenames such as `sample_metadata.csv` and `microbiome_abundance.tsv`. The YAML file defines the role of each file. The `example_` prefix identifies only distributed synthetic data.

Only `sample_id` and `project_id` are required in sample metadata. Other columns are added when biologically relevant. Omics matrices use a wide `sample_id + features` layout. The bundled `data/example/` upload set contains six linked samples—three DMSO controls and three paired treatments—and eight features in each amplicon, WGS, metabolomics, and proteomics table.

The Data Explorer discovers all projects together, supports project/omics/dataset filters, previews available files, and clearly marks synthetic and temporary datasets. Upload & Explore preloads the small linked example by default and validates required files, IDs, numeric features, duplicates, and cross-omics sample connectivity. Successful uploads receive a generated `temporary_…` ID and become selectable in compatible Microbiome, Metabolomics, Multi-Omics Integration, and Data Explorer pages. Capability checks show a clear unavailable state when required inputs are absent.

## Implemented analyses

- Shannon, Simpson, and observed-feature alpha diversity; paired t-test or Wilcoxon with BH FDR
- Bray–Curtis and Jaccard PCoA
- interactive taxonomic composition with top-N aggregation
- metabolomics PCA, Bray–Curtis PCoA, paired differential testing, volcano/heatmaps
- HMDB-level over-representation analysis using a hypergeometric test and BH FDR
- monoculture inhibition versus community response (Spearman/Pearson) with across-drug FDR
- baseline × inhibition exploratory prediction with Spearman, cosine, and Bray–Curtis agreement
- synthetic fingerprint Tanimoto and response-vector similarity matrices/networks
- permutation-based matrix association test
- feature-level microbiome–metabolite Spearman associations with BH FDR and bipartite network
- exactly matched within-donor drug-pair Bray–Curtis comparisons against synthetic Tanimoto similarity
- matched drug-to-DMSO delta Shannon and Bray–Curtis-to-control responses
- between-donor variability summaries that keep alpha diversity and community composition distinct
- directional synthetic HMDB-subclass enrichment and hierarchical drug clustering
- parent-feature/candidate-metabolite and species/metabolite correlations with BH FDR
- precomputed candidate-gene prioritization and a downloadable mechanism-evidence table
- single-species time courses with replicate-aware summaries

## Drug Response Integration

The new integration workspace follows a selected drug through community response, metabolic response, candidate drug-associated metabolites, candidate species, precomputed candidate genes, and experimental evidence. Each analysis starts with a biological question, then a primary visualization, a concise interpretation aid, and expandable statistics. Synthetic fingerprints, annotations, mechanisms, candidates, genes, and validation statuses are labelled as demo information.

### Candidate Biotransformation

Requires parent-drug and candidate-metabolite feature identifiers, matched metabolomics measurements, stable sample IDs, and drug metadata. Correlation is treated as prioritization evidence and never as proof of biotransformation.

### Species–Metabolite Associations

Requires species-level abundance, metabolomics measurements, matching sample IDs, and drug metadata. The demo taxonomy has species labels for its synthetic features. Associations do not establish production.

### Candidate Genes and Enzymes

Requires candidate species, genomes or WGS assemblies, and a reference enzyme sequence or precomputed sequence-search results. The interactive app reads precomputed identity, coverage, E-value, bit score, and functional annotation; it does not run sequence alignment during reruns.

### Experimental Validation

Single-species assays require time, drug, species, parent-drug and product measurements, growth, replicates, and explicit available controls. Single-enzyme assays additionally require enzyme/gene identifiers, substrate concentration, and product measurements. Kinetic parameters are not estimated from insufficient data.

### In Vivo Validation

Requires animal metadata, experimental-group definitions, measurement time points, linked samples, and relevant drug, metabolite, tumor, microbiome, or survival measurements. Animal entities remain linked to—rather than forced into—the biological-sample schema. No results are generated when these inputs are absent.

## Explicit placeholders

UniFrac requires a phylogenetic tree. Production PERMANOVA/PERMDISP need a carefully constrained experimental design. Taxonomic differential abundance is a labelled demo visualization, because relative abundance requires a compositional method such as ANCOM-BC2. SparCC, joint-RPCA, transcriptomics, proteomics, host response, organoids, longitudinal modelling, and machine learning are future interfaces—not fabricated calculations.

## Replacing synthetic data

Start with `src/data/demo_data.py` to understand example IDs and file shapes. Add real processed files in a non-example dataset folder and describe their roles in `dataset_metadata.yaml`. Keep `sample_id` stable and shared across layers. `src/data/discovery.py` handles catalogue discovery, `src/data/ingestion.py` handles validation, and `src/data/loaders.py` provides compatibility frames to existing analyses.

To add an omics layer, add it to a dataset YAML and include only its relevant files. It will immediately be discoverable and previewable; analytical support can be added later under `src/analysis`. Real candidate-gene, assay, and animal files should replace the generated P1 example CSVs while preserving their documented columns.
