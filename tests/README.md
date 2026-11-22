# Automated tests

These checks cover analysis functions, visualization, dataset discovery, uploads, export, and shared UI helpers. Pytest collects `test_*.py` modules from this folder.

Run the suite from the repository root.

```bash
python -m pytest -q
```

Run a single area by naming its test file.

```bash
python -m pytest -q tests/test_prepare_genomicc_microbiome_upload.py
```

This README is documentation only.
