"""Backward-compatible loaders backed by the minimal local file layout."""

from __future__ import annotations
from pathlib import Path
import pandas as pd
import streamlit as st
from src.config import METADATA_DIR
from src.data.demo_data import generate_demo_data
from src.data.discovery import dataset_file, discover_datasets
from src.data.schemas import validate_sample_metadata, validate_wide_abundance


def _p1() -> pd.Series:
    catalog = discover_datasets()
    rows = catalog[catalog.project_id == "P1"]
    if rows.empty:
        raise FileNotFoundError("No P1 dataset was discovered under file_storage")
    return rows.iloc[0]


def _read_role(role: str) -> pd.DataFrame:
    path = dataset_file(_p1(), role)
    if path is None or not path.exists():
        return pd.DataFrame()
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_dataset_role(dataset_path: str, files: dict, role: str) -> pd.DataFrame:
    filename = files.get(role)
    if not filename:
        return pd.DataFrame()
    path = Path(dataset_path) / filename
    if not path.exists():
        return pd.DataFrame()
    return (
        pd.read_parquet(path)
        if path.suffix == ".parquet"
        else pd.read_csv(path, sep="\t" if path.suffix == ".tsv" else ",")
    )


@st.cache_data(show_spinner=False)
def load_dataset_matrix(dataset_path: str, files: dict, omics: str) -> pd.DataFrame:
    wide = load_dataset_role(dataset_path, files, omics)
    validate_wide_abundance(wide.columns.tolist())
    unit = (
        "relative_abundance"
        if omics in {"microbiome", "amplicon", "wgs"}
        else "intensity"
    )
    long = wide.melt(id_vars="sample_id", var_name="feature_id", value_name="value")
    long["omics_type"] = omics
    long["unit"] = unit
    long["processing_version"] = (
        "uploaded" if "temporary_" in dataset_path else "registered"
    )
    return long


@st.cache_data(show_spinner=False)
def load_table(name: str) -> pd.DataFrame:
    generate_demo_data()
    if name == "projects":
        x = pd.read_csv(METADATA_DIR / "example_projects.csv")
        return x.assign(name=x.project_title)
    if name == "samples":
        x = _read_role("sample_metadata")
        validate_sample_metadata(x.columns.tolist())
        x = x.rename(columns={"treatment": "treatment_id"})
        return x
    if name == "treatments":
        return _read_role("drug_metadata").rename(
            columns={"drug_id": "treatment_id", "drug_name": "name"}
        )
    if name == "taxonomy":
        x = _read_role("taxonomy")
        for c in ["kingdom", "phylum", "class", "family"]:
            if c not in x:
                x[c] = "Not provided"
        return x
    if name == "metabolites":
        return _read_role("metabolite_annotations").rename(
            columns={
                "HMDB_id": "hmdb_id",
                "HMDB_superclass": "hmdb_superclass",
                "HMDB_class": "hmdb_class",
                "HMDB_subclass": "hmdb_subclass",
            }
        )
    role_map = {
        "candidate_genes": "candidate_genes",
        "evidence": "validation_evidence",
        "species_assays": "species_assays",
        "enzyme_assays": "enzyme_assays",
        "animals": "animals",
        "animal_measurements": "animal_measurements",
    }
    if name in role_map:
        return _read_role(role_map[name])
    if name == "donors":
        x = load_table("samples")
        return pd.DataFrame({"donor_id": sorted(x.donor_id.dropna().unique())}).assign(
            label=lambda d: d.donor_id
        )
    if name == "experiments":
        return pd.DataFrame(
            [
                {
                    "experiment_id": "example_P1_EXP01",
                    "project_id": "P1",
                    "name": "Example paired drug screen",
                }
            ]
        )
    if name == "omics_datasets":
        rows = []
        for r in discover_datasets().itertuples():
            for omics in r.omics:
                rows.append(
                    {
                        "dataset_id": r.dataset_id,
                        "experiment_id": "",
                        "omics_type": omics,
                        "processing_version": "example",
                        "unit": "dataset-specific",
                        "storage_path": r.dataset_path,
                    }
                )
        return pd.DataFrame(rows)
    if name == "features":
        tax = load_table("taxonomy")
        met = load_table("metabolites")
        return pd.concat(
            [
                pd.DataFrame(
                    {
                        "feature_id": tax.feature_id,
                        "omics_type": "microbiome",
                        "feature_name": tax.species,
                        "unit": "relative_abundance",
                    }
                ),
                pd.DataFrame(
                    {
                        "feature_id": met.feature_id,
                        "omics_type": "metabolomics",
                        "feature_name": met.metabolite_name,
                        "unit": "intensity",
                    }
                ),
            ],
            ignore_index=True,
        )
    if name == "pipelines":
        return pd.DataFrame(
            [
                {
                    "processing_version": "example",
                    "pipeline_name": "Example data generator",
                    "description": "Deterministic synthetic demonstration data",
                }
            ]
        )
    raise ValueError(f"Unknown table: {name}")


@st.cache_data(show_spinner=False)
def load_matrix(omics: str) -> pd.DataFrame:
    role = "microbiome" if omics == "microbiome" else "metabolomics"
    wide = _read_role(role)
    validate_wide_abundance(wide.columns.tolist())
    unit = "relative_abundance" if role == "microbiome" else "intensity"
    omics_type = "microbiome_16s" if role == "microbiome" else "metabolomics_untargeted"
    long = wide.melt(id_vars="sample_id", var_name="feature_id", value_name="value")
    long["omics_type"] = omics_type
    long["unit"] = unit
    long["processing_version"] = "example"
    return long


@st.cache_data(show_spinner=False)
def load_strain_sensitivity() -> pd.DataFrame:
    return _read_role("single_strain_response")
