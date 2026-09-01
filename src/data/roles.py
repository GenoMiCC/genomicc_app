"""Shared semantic definitions for dataset file roles."""

from __future__ import annotations

import pandas as pd

ROLE_DETAILS = {
    "sample_metadata": ("Metadata", "Sample metadata"),
    "clinical_metadata": ("Metadata", "Clinical metadata"),
    "microbiome": ("Microbiome", "Abundance table"),
    "amplicon": ("Microbiome", "Amplicon abundance"),
    "wgs": ("Microbiome", "WGS abundance"),
    "taxonomy": ("Microbiome", "Taxonomy annotation"),
    "metabolomics": ("Metabolomics", "Metabolite feature table"),
    "metabolite_annotations": ("Metabolomics", "Metabolite annotation"),
    "microbe_metabolite": (
        "Microbe-metabolite",
        "Microbe-metabolite measurement table",
    ),
    "strain_metadata": ("Microbe-metabolite", "Strain metadata"),
    "transcriptomics": ("Transcriptomics", "Transcriptomics table"),
    "rnaseq": ("Transcriptomics", "RNA-seq table"),
    "riboseq": ("Transcriptomics", "Ribo-seq table"),
    "single_cell_transcriptomics": (
        "Transcriptomics",
        "Single-cell transcriptomics table",
    ),
    "proteomics": ("Proteomics", "Proteomics table"),
    "epigenomics": ("Epigenomics", "Epigenomics feature table"),
    "drug_response": ("Drug response", "Drug-response table"),
    "drug_screen": ("Drug response", "Drug-screen table"),
    "treatment_response": ("Drug response", "Treatment-response table"),
    "drug_metadata": ("Drug response", "Drug metadata"),
    "single_strain_response": ("Drug response", "Single-strain response"),
    "species_assays": ("Drug response", "Single-species assay"),
    "enzyme_assays": ("Drug response", "Single-enzyme assay"),
    "candidate_genes": ("Mechanistic evidence", "Candidate genes"),
    "validation_evidence": ("Mechanistic evidence", "Validation evidence"),
    "animals": ("In vivo templates", "Animal metadata"),
    "animal_measurements": ("In vivo templates", "Animal measurements"),
    "spatial": ("Spatial / imaging", "Spatial feature table"),
    "imaging": ("Spatial / imaging", "Imaging feature table"),
    "immune_phenotype": ("Phenotype / immune", "Immune phenotype table"),
    "phenotype": ("Phenotype / immune", "Phenotype table"),
    "metabolic_assay": ("Phenotype / immune", "Metabolic-assay table"),
    "other": ("Other files", "Other processed table"),
}

CATEGORY_ORDER = [
    "Metadata",
    "Microbiome",
    "Metabolomics",
    "Microbe-metabolite",
    "Transcriptomics",
    "Proteomics",
    "Epigenomics",
    "Drug response",
    "Phenotype / immune",
    "Spatial / imaging",
    "Mechanistic evidence",
    "In vivo templates",
]

SAMPLE_LEVEL_ROLES = {
    "sample_metadata",
    "clinical_metadata",
    "microbiome",
    "amplicon",
    "wgs",
    "metabolomics",
    "proteomics",
    "transcriptomics",
    "rnaseq",
    "riboseq",
    "single_cell_transcriptomics",
    "epigenomics",
    "spatial",
    "imaging",
    "phenotype",
    "immune_phenotype",
    "drug_response",
    "drug_screen",
    "treatment_response",
}

NON_OMICS_ROLES = {
    "sample_metadata",
    "clinical_metadata",
    "taxonomy",
    "metabolite_annotations",
    "drug_metadata",
    "candidate_genes",
    "validation_evidence",
    "species_assays",
    "enzyme_assays",
    "animals",
    "animal_measurements",
    "strain_metadata",
}

FEATURE_LABELS = {
    "microbiome": "taxa/features",
    "amplicon": "amplicon features",
    "wgs": "WGS features",
    "metabolomics": "metabolite features",
    "transcriptomics": "transcript features",
    "rnaseq": "RNA features",
    "riboseq": "Ribo-seq features",
    "single_cell_transcriptomics": "single-cell features",
    "proteomics": "protein features",
    "epigenomics": "epigenomic features",
    "spatial": "spatial features",
    "imaging": "imaging features",
    "immune_phenotype": "immune features",
    "phenotype": "phenotype features",
    "drug_response": "drug-response features",
    "drug_screen": "drug-screen features",
    "treatment_response": "treatment-response features",
    "metabolic_assay": "metabolic-assay features",
}


def role_category(role: str) -> str:
    return ROLE_DETAILS.get(role, ("Other files", role.replace("_", " ").title()))[0]


def role_label(role: str) -> str:
    return ROLE_DETAILS.get(role, ("Other files", role.replace("_", " ").title()))[1]


def role_sort_key(role: str) -> tuple[int, str]:
    category = role_category(role)
    category_index = (
        CATEGORY_ORDER.index(category)
        if category in CATEGORY_ORDER
        else len(CATEGORY_ORDER)
    )
    return category_index, role_label(role)


def table_dimension_text(role: str, data: pd.DataFrame) -> str:
    rows, columns = data.shape
    attributes = max(columns - 1, 0)

    if role in {"sample_metadata", "clinical_metadata"}:
        if "sample_id" in data:
            samples = data["sample_id"].nunique()
            return f"{samples:,} samples x {attributes:,} attributes"
        return f"{rows:,} records x {columns:,} attributes"

    if role == "taxonomy":
        return f"{rows:,} taxa x {attributes:,} attributes"
    if role == "metabolite_annotations":
        return f"{rows:,} metabolites x {attributes:,} attributes"
    if role == "microbe_metabolite":
        metabolites = data["metabolite"].nunique() if "metabolite" in data else rows
        strains = (
            data["species_or_strain"].nunique()
            if "species_or_strain" in data
            else rows
        )
        return f"{strains:,} strains x {metabolites:,} metabolites"
    if role == "strain_metadata":
        return f"{rows:,} strains x {attributes:,} attributes"
    if role == "drug_metadata":
        return f"{rows:,} drugs x {attributes:,} attributes"
    if role == "candidate_genes":
        return f"{rows:,} genes x {attributes:,} attributes"
    if role == "validation_evidence":
        return f"{rows:,} relationships x {attributes:,} attributes"
    if role in {"animals", "animal_measurements"}:
        return f"{rows:,} records x {columns:,} attributes"

    if "sample_id" in data:
        samples = data["sample_id"].nunique()
        feature_label = FEATURE_LABELS.get(role, "features")
        return f"{samples:,} samples x {attributes:,} {feature_label}"

    return f"{rows:,} rows x {columns:,} columns"


def structure_dimension_text(role: str, data: pd.DataFrame) -> str:
    """Return compact dimensions for schema renderers without UI dependencies."""
    rows, columns = data.shape
    attributes = max(columns - 1, 0)

    if role in {"sample_metadata", "clinical_metadata"} and "sample_id" in data:
        return f"{data['sample_id'].nunique():,} x {attributes:,}"
    if role == "taxonomy":
        return f"{rows:,} x {attributes:,} taxonomy fields"
    if role == "metabolite_annotations":
        return f"{rows:,} x {attributes:,} annotation fields"
    if role == "microbe_metabolite":
        metabolites = data["metabolite"].nunique() if "metabolite" in data else rows
        strains = (
            data["species_or_strain"].nunique()
            if "species_or_strain" in data
            else rows
        )
        return f"{strains:,} strains x {metabolites:,} metabolites"
    if role == "strain_metadata":
        return f"{rows:,} x {attributes:,} strain fields"
    if role == "drug_metadata":
        return f"{rows:,} x {attributes:,} drug attributes"
    if "sample_id" in data:
        return f"{data['sample_id'].nunique():,} x {attributes:,}"
    return table_dimension_text(role, data)


def records_from_tables(
    tables: dict[str, pd.DataFrame], filenames: dict[str, str]
) -> list[dict[str, str]]:
    records = []
    for role, table in sorted(tables.items(), key=lambda item: role_sort_key(item[0])):
        records.append(
            {
                "role": role,
                "label": role_label(role),
                "category": role_category(role),
                "filename": filenames.get(role, role),
                "dimensions": structure_dimension_text(role, table),
            }
        )
    return records
