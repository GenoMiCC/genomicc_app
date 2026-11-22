# Multi-Omics Data Integration Portal

A Streamlit app for exploring processed microbiome, metabolomics, and other linked datasets. Start with the bundled synthetic examples for projects P1–P8, or upload your own processed tables for the current session.

## Run locally

From the repository root, use Python 3.13, the version used to test this setup. If you use a virtual environment, activate it first.

```bash
make install
make run
```

## Install and run locally

From `app/`, install the dependencies with Python 3.13 and start Streamlit.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address=127.0.0.1
```

Open `http://localhost:8501` on the machine running the app.

## Running

### Docker

To run the streamlit app with docker:

```bash
docker run -it --rm -p 127.0.0.1:8501:8501 \
  'registry.git.embl.org/grp-zimmermann-kogadeeva/
  genomicc_app'
```

To build and run a local Docker image, use `make build` and `make container` from the repository root.

### Apptainer

To run the streamlit app with apptainer:
```bash
apptainer exec --no-home --writable-tmpfs --workdir /app docker://registry.git.embl.org/grp-zimmermann-kogadeeva/genomicc_app streamlit run /app/app/app.py --server.headless true

```
