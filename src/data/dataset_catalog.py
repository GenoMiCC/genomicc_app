"""Framework-independent dataset catalogue preparation helpers."""

from __future__ import annotations

import pandas as pd

from src.data.discovery import dataset_file, discover_datasets
from src.data.metadata_semantics import find_patient_id_column
from src.data.roles import role_category, role_label, role_sort_key, table_dimension_text
from src.data.table_schema import read_dataset_table


def example_and_temporary_catalogue(temporary_records: list[dict] | None = None) -> pd.DataFrame:
    catalogue = discover_datasets()
    if "is_example" in catalogue:
        catalogue = catalogue[catalogue["is_example"].fillna(False)].copy()
    temporary_catalogue = pd.DataFrame(temporary_records or [])
    if not temporary_catalogue.empty:
        catalogue = pd.concat([catalogue, temporary_catalogue], ignore_index=True)
    return catalogue


def dataset_file_records(row: pd.Series | dict) -> list[dict]:
    records = []
    for role, filename in sorted(
        row.get("files", {}).items(), key=lambda item: role_sort_key(item[0])
    ):
        path = dataset_file(row, role)
        if not path or not path.exists():
            records.append(
                {
                    "role": role,
                    "label": role_label(role),
                    "category": role_category(role),
                    "filename": filename,
                    "dimensions": "Unavailable",
                }
            )
            continue

        try:
            dimensions = table_dimension_text(role, read_dataset_table(path))
        except Exception:
            dimensions = "Unreadable"

        records.append(
            {
                "role": role,
                "label": role_label(role),
                "category": role_category(role),
                "filename": filename,
                "dimensions": dimensions,
            }
        )
    return records


def sample_summary(row: pd.Series | dict) -> dict[str, str]:
    sample_path = dataset_file(row, "sample_metadata")
    if not sample_path or not sample_path.exists():
        return {"samples": "-", "patients": "-"}

    sample_metadata = read_dataset_table(sample_path)
    samples = (
        f"{sample_metadata['sample_id'].nunique():,}"
        if "sample_id" in sample_metadata
        else "-"
    )
    patient_col = find_patient_id_column(sample_metadata)
    if patient_col is not None:
        return {
            "samples": samples,
            "patients": f"{sample_metadata[patient_col].dropna().nunique():,}",
        }

    clinical_path = dataset_file(row, "clinical_metadata")
    if clinical_path and clinical_path.exists():
        clinical_metadata = read_dataset_table(clinical_path)
        patient_col = find_patient_id_column(clinical_metadata)
        if patient_col is not None:
            return {
                "samples": samples,
                "patients": f"{clinical_metadata[patient_col].dropna().nunique():,}",
            }
    return {"samples": samples, "patients": "-"}


def safe_analysis_metadata(row: pd.Series | dict) -> pd.DataFrame:
    sample_path = dataset_file(row, "sample_metadata")
    if not sample_path or not sample_path.exists():
        return pd.DataFrame()

    metadata = read_dataset_table(sample_path).copy()
    if "sample_id" not in metadata:
        return metadata
    metadata["sample_id"] = metadata["sample_id"].astype(str)
    metadata = metadata.drop_duplicates("sample_id")

    clinical_path = dataset_file(row, "clinical_metadata")
    if not clinical_path or not clinical_path.exists():
        return metadata

    clinical = read_dataset_table(clinical_path).copy()
    if "sample_id" in clinical:
        clinical["sample_id"] = clinical["sample_id"].astype(str)
        if not clinical["sample_id"].duplicated().any():
            add_cols = [
                col
                for col in clinical.columns
                if col not in metadata.columns and col != "sample_id"
            ]
            if add_cols:
                metadata = metadata.merge(
                    clinical[["sample_id", *add_cols]], on="sample_id", how="left"
                )

    if "pat_id" in metadata and "pat_id" in clinical:
        patient_cols = []
        for col in clinical.columns:
            if col in metadata.columns or col in {"sample_id", "pat_id"}:
                continue
            values_per_patient = clinical.groupby("pat_id")[col].nunique(dropna=True)
            if values_per_patient.le(1).all():
                patient_cols.append(col)
        if patient_cols:
            patient_table = clinical[["pat_id", *patient_cols]].drop_duplicates("pat_id")
            metadata = metadata.merge(patient_table, on="pat_id", how="left")

    return metadata


def dynamic_questions(row: pd.Series | dict) -> list[str]:
    roles = set(row.get("files", {}))
    questions = []
    if "microbiome" in roles:
        questions.append("How do microbial features vary across sample groups?")
    if "metabolomics" in roles:
        questions.append("Which metabolite features differ across sample groups?")
    if {"microbiome", "metabolomics"}.issubset(roles):
        questions.append("Are microbial and metabolite patterns associated?")
    if "clinical_metadata" in roles:
        questions.append("Do clinical variables relate to available omics patterns?")
    if {"rnaseq", "riboseq"}.issubset(roles):
        questions.append(
            "Do transcript and translation-level feature patterns move together?"
        )
    if "proteomics" in roles:
        questions.append("How do protein-level features compare with other layers?")
    if "immune_phenotype" in roles:
        questions.append("Do metabolite features vary with immune phenotype readouts?")
    if {"drug_response", "drug_screen", "treatment_response"} & roles:
        questions.append("Which features are associated with treatment response?")
    if {"candidate_genes", "validation_evidence"} & roles:
        questions.append("Which candidate mechanisms have supporting evidence?")
    return questions[:5] or ["Which files and metadata fields are available to explore?"]


def identifier_table(row: pd.Series | dict) -> pd.DataFrame:
    roles = set(row.get("files", {}))
    records = []
    sample_level_roles = []
    for role in roles:
        path = dataset_file(row, role)
        if not path or not path.exists():
            continue
        try:
            table = read_dataset_table(path)
        except Exception:
            continue
        if "sample_id" in table.columns:
            sample_level_roles.append(role_label(role))
    if sample_level_roles:
        records.append(
            {
                "Identifier": "`sample_id`",
                "Purpose": "Connects sample-level files: "
                + ", ".join(sorted(sample_level_roles)),
            }
        )
    if "clinical_metadata" in roles:
        records.append(
            {
                "Identifier": "`pat_id`",
                "Purpose": "Connects longitudinal samples or clinical records from the same patient when present.",
            }
        )
    if {"drug_metadata", "single_strain_response", "validation_evidence"} & roles:
        records.append(
            {
                "Identifier": "`drug_id` / `treatment_id`",
                "Purpose": "Connects drug metadata, treatment labels, response tables, assays, and validation evidence.",
            }
        )
    if {"microbiome", "taxonomy", "single_strain_response"} & roles:
        records.append(
            {
                "Identifier": "Microbial feature ID",
                "Purpose": "Connects microbial abundance features with taxonomy or strain-level records where matching IDs exist.",
            }
        )
    if {"metabolomics", "metabolite_annotations"} & roles:
        records.append(
            {
                "Identifier": "Metabolite feature ID",
                "Purpose": "Connects metabolomics feature columns with metabolite annotation rows.",
            }
        )
    if {"candidate_genes", "validation_evidence"} & roles:
        records.append(
            {
                "Identifier": "`gene_id` / relationship IDs",
                "Purpose": "Connects candidate genes with validation-evidence records.",
            }
        )
    return pd.DataFrame(records)


def sample_level_ids(row: pd.Series | dict, role: str = "sample_metadata") -> set[str]:
    path = dataset_file(row, role)
    if not path or not path.exists():
        return set()
    try:
        table = read_dataset_table(path)
    except Exception:
        return set()
    if "sample_id" not in table:
        return set()
    return set(table["sample_id"].astype(str))


def metadata_role_tables(row: pd.Series | dict) -> list[tuple[str, str, pd.DataFrame]]:
    tables = []
    for role, label in [
        ("clinical_metadata", "Clinical metadata"),
        ("sample_metadata", "Sample metadata"),
    ]:
        path = dataset_file(row, role)
        if not path or not path.exists():
            continue
        try:
            tables.append((role, label, read_dataset_table(path)))
        except Exception:
            continue
    return tables
