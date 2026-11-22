# Automated tests

The tests cover data loading, upload and session cleanup, analysis, visualization, and downloads.

Run all tests from the repository root with `make test`. To run pytest directly, change to `app/` first.

```bash
cd app
uv run --locked python -m pytest -q
```

To run only the upload workflow tests, use `uv run --locked python -m pytest -q tests/test_upload_workflow.py`.
