# Automated tests

The tests cover data loading, upload and session cleanup, analysis, visualization, and downloads.

Run all tests from the repository root.

```bash
python -m pytest -q
```

To run only the upload workflow tests, use `python -m pytest -q tests/test_upload_workflow.py`.
