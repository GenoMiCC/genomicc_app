"""Lightweight, cached discovery of local dataset metadata files."""

from __future__ import annotations
from pathlib import Path
import pandas as pd
import yaml
from src.config import FILE_STORAGE_DIR
from src.data.demo_data import generate_demo_data


def discover_datasets(storage_root: str | Path = FILE_STORAGE_DIR) -> pd.DataFrame:
    generate_demo_data()
    root = Path(storage_root)
    rows = []
    if not root.exists():
        return pd.DataFrame(
            columns=[
                "dataset_id",
                "dataset_name",
                "project_id",
                "producing_group",
                "omics",
                "description",
                "dataset_path",
                "is_example",
                "files",
            ]
        )
    for project in sorted(p for p in root.iterdir() if p.is_dir()):
        for dataset in sorted(p for p in project.iterdir() if p.is_dir()):
            candidates = [
                dataset / "dataset_metadata.yaml",
                dataset / "example_dataset_metadata.yaml",
            ]
            metadata_path = next((p for p in candidates if p.exists()), None)
            if not metadata_path:
                continue
            data = yaml.safe_load(metadata_path.read_text(encoding="utf-8")) or {}
            rows.append(
                {
                    "dataset_id": data.get("dataset_id", dataset.name),
                    "dataset_name": data.get("dataset_name", dataset.name),
                    "project_id": data.get("project_id", project.name),
                    "producing_group": data.get("producing_group", ""),
                    "omics": data.get("omics", []),
                    "sample_type": data.get("sample_type", []),
                    "description": data.get("description", ""),
                    "dataset_path": str(dataset),
                    "metadata_path": str(metadata_path),
                    "is_example": bool(
                        data.get(
                            "is_example",
                            str(data.get("dataset_id", "")).startswith("example_"),
                        )
                    ),
                    "files": data.get("files", {}),
                }
            )
    return pd.DataFrame(rows)


def dataset_file(dataset: pd.Series | dict, role: str) -> Path | None:
    filename = dataset.get("files", {}).get(role)
    return Path(dataset["dataset_path"]) / filename if filename else None
