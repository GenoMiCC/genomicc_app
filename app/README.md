# GenoMiCC App guide

A Streamlit app for exploring processed microbiome, metabolomics, and other linked datasets. Start with the bundled synthetic examples for projects P1–P8, or upload your own processed tables for the current session.

## Install and run locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the repository root. uv manages the Python 3.13 environment and installs dependencies from `uv.lock`.

```bash
make install
make run
```

Open `http://localhost:8501` on the machine running the app.

Use `make check` to run the tests and `make clean` to remove Python and pytest caches.

## Run in a container

Replace `<image-path>` and `<tag>` with the path and tag of your published EMBL GitLab image.

### Docker

```bash
docker run -it --rm -p 127.0.0.1:8501:8501 \
  'registry.git.embl.org/<image-path>:<tag>'
```

To build and run a local Docker image, use `make build` and `make container` from the repository root.

### Apptainer

```bash
apptainer exec --no-home --no-mount cwd --writable-tmpfs --cwd /app \
  'docker://registry.git.embl.org/<image-path>:<tag>' \
  /app/.venv/bin/python -m streamlit run /app/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501
```

## Explore data

| Page | What you can do |
| --- | --- |
| Data Explorer and Metadata Overview | Browse datasets, inspect sample and clinical metadata, and view patient timelines when dates are available. |
| Cross-Dataset Overview | Find a feature across datasets and compare its measurements. |
| Microbiome | Explore alpha diversity, beta diversity, ordination, and taxonomic composition. |
| Metabolomics | Review the sample cohort, preprocess measurements, and run PCA or PCoA on metabolite data. |
| Multi-Omics Integration | Explore Spearman associations between microbiome and metabolite features in shared samples. |
| Metabolite-Microbe Explorer | Explore strain and metabolite profiles, heatmaps, and replicate quality control. |

## Upload your own tables

Choose **Manual upload** in **Upload & Explore**. The app accepts processed CSV, TSV, Parquet, and XLSX tables. Process raw sequencing and instrument files upstream.

For sample-linked omics, upload sample metadata with a unique `sample_id` per row and a `project_id` column. Add a processed microbiome, metabolomics, or proteomics table. Wide matrices use one row per sample and one column per feature. Long tables use `sample_id`, `feature_id`, and `value`. Confirm the sample ID mappings so the app can match the tables.

For strain-level metabolite experiments, choose **Microbe-metabolite experiment** under **+ Add data type** and confirm the long or wide column mapping. [Example workbooks and instructions](data/example/metabolite_microbe/README.txt)

The files in [`data/example/`](data/example/) are available for manual upload. **Help & Data Guide** shows supported layouts and example dataset previews.

## Upload privacy and downloads

The app keeps uploaded files, validated tables, and analysis results in server memory for the current browser session. **Clear uploaded dataset** and disconnecting release that session's data.

Use the download controls to save tables and analysis settings. CSV downloads prefix formula-like text with an apostrophe to help spreadsheets treat it as text. Use the Plotly toolbar to save figures from uploaded data.

Keep real research data and prepared uploads outside the Git repository. Before accepting sensitive uploads on a hosted deployment, review dependencies, access controls, upload limits, and whether the proxy or logs retain upload contents.

## App layout

| Path | Contents |
| --- | --- |
| `app.py` and `pages/` | Streamlit navigation and pages. |
| [`src/`](src/README.md) | Data handling, analysis, visualization, and export code. |
| `file_storage/` | Bundled synthetic datasets. Each dataset's YAML file maps table roles to its files. |
| `data/example/` and `metadata/` | Example uploads and the project catalogue. |
| [`tests/`](tests/README.md) | Automated tests. |
