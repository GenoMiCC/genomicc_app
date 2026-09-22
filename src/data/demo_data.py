"""Generate clearly named, replaceable example datasets under ``file_storage``."""

from __future__ import annotations

import logging
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

from src.config import FILE_STORAGE_DIR, METADATA_DIR, P1_DATASET_DIR, RANDOM_SEED

log = logging.getLogger(__name__)

PROJECTS = [
    (
        "P1",
        "Microbiome-mediated drug metabolism and therapy response in CRC",
        "T. Zhan & M. Zimmermann-Kogadeeva",
        "Microbiome, metabolomics, drug metabolism, organoids and clinical response",
    ),
    (
        "P2",
        "Spatial mapping of microbe-host interactions in primary CRC and liver metastases",
        "E. Burgermeister & G. Zeller",
        "Spatial communities, imaging, transcriptomics and PDO models",
    ),
    (
        "P3",
        "Microbiota-driven modulation of metastasis behaviour and therapy response",
        "L. Hinze & J. Puschhof",
        "Bacterial isolates, organoids, CRISPR and drug screens",
    ),
    (
        "P4",
        "Microbial metabolites modulating tumour immune recognition",
        "M.P. Roberti & C. Rauber",
        "Metabolomics, immune phenotypes and immunotherapy response",
    ),
    (
        "P5",
        "Microbial metabolites regulating Wnt/MAPK signalling and therapy resistance",
        "M. Boutros & M. Ebert",
        "PDOs, transcriptomics, signalling and therapy response",
    ),
    (
        "P6",
        "Microbiome-driven cellular plasticity during CRC progression and therapy resistance",
        "J. Zaugg & R. Jackstadt",
        "Single-cell, epigenomics, longitudinal microbiome and cell states",
    ),
    (
        "P7",
        "Translation control and drug resistance mediated by microbial metabolites",
        "J. Betge & J. Schott",
        "RNA-seq, Ribo-seq, proteomics and translation regulation",
    ),
    (
        "P8",
        "Tumour-microbe-drug interactions in organ-on-chip models",
        "S. Schürle & A. Schubert",
        "Organ-on-chip, imaging, bacterial vectors and drug perturbation",
    ),
]

DATASET_SPECS = {
    "P2": (
        "example_spatial_crc_dataset",
        "Example spatial CRC dataset",
        ["spatial", "transcriptomics"],
        ["tissue"],
        {
            "spatial": "example_spatial_features.csv",
            "transcriptomics": "example_transcriptomics_abundance.parquet",
        },
    ),
    "P3": (
        "example_bacteria_organoid_dataset",
        "Example bacteria-organoid dataset",
        ["microbiome", "drug_screen", "metabolic_assay"],
        ["organoid"],
        {
            "microbiome": "example_bacterial_abundance.parquet",
            "drug_screen": "example_drug_screen.csv",
            "metabolic_assay": "example_metabolic_assay.csv",
        },
    ),
    "P4": (
        "example_metabolite_immune_dataset",
        "Example metabolite-immune dataset",
        ["metabolomics", "immune_phenotype"],
        ["blood", "tissue"],
        {
            "metabolomics": "example_metabolomics_abundance.parquet",
            "metabolite_annotations": "example_metabolite_annotations.csv",
            "immune_phenotype": "example_immune_phenotype.csv",
        },
    ),
    "P5": (
        "example_pdo_signalling_dataset",
        "Example PDO signalling dataset",
        ["transcriptomics", "phenotype", "treatment_response"],
        ["organoid"],
        {
            "transcriptomics": "example_transcriptomics_abundance.parquet",
            "phenotype": "example_phenotype.csv",
            "treatment_response": "example_treatment_response.csv",
        },
    ),
    "P6": (
        "example_cell_plasticity_dataset",
        "Example cell-plasticity dataset",
        ["single_cell_transcriptomics", "epigenomics", "microbiome"],
        ["stool", "tissue"],
        {
            "single_cell_transcriptomics": "example_single_cell_expression.parquet",
            "epigenomics": "example_epigenomics_features.csv",
            "microbiome": "example_microbiome_abundance.parquet",
        },
    ),
    "P7": (
        "example_translation_dataset",
        "Example translation dataset",
        ["rnaseq", "riboseq", "proteomics"],
        ["organoid", "tumour"],
        {
            "rnaseq": "example_rnaseq_abundance.parquet",
            "riboseq": "example_riboseq_abundance.parquet",
            "proteomics": "example_proteomics_abundance.parquet",
        },
    ),
    "P8": (
        "example_organ_chip_dataset",
        "Example organ-chip dataset",
        ["imaging", "microbiome", "drug_response"],
        ["organ-on-chip"],
        {
            "imaging": "example_imaging_features.csv",
            "microbiome": "example_bacterial_abundance.parquet",
            "drug_response": "example_drug_response.csv",
        },
    ),
}


def _yaml(path: Path, data: dict) -> None:
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def _write_table(path: Path, frame: pd.DataFrame) -> None:
    if path.suffix == ".parquet":
        frame.to_parquet(path, index=False)
    else:
        frame.to_csv(path, index=False)


def _p1(rng: np.random.Generator) -> None:
    P1_DATASET_DIR.mkdir(parents=True, exist_ok=True)
    longitudinal_design = {
        1: [
            ("2024-02-17", -35, "Pre-treatment", "Pre-chemo", ("Stool", "Blood")),
            ("2024-07-08", 107, "During-treatment", "During-chemo", ("Stool",)),
            ("2025-03-23", 365, "Post-treatment", "Post-chemo", ("Stool", "Blood")),
            ("2025-11-14", 601, "Follow-up", "Post-chemo", ("Blood",)),
            ("2026-06-06", 805, "Follow-up", "Post-chemo", ("Stool", "Blood")),
        ],
        2: [
            ("2024-01-24", -42, "Pre-treatment", "Pre-chemo", ("Stool",)),
            ("2024-02-20", -15, "Pre-treatment", "Pre-chemo", ("Blood",)),
            ("2024-04-18", 43, "During-treatment", "During-chemo", ("Stool", "Blood")),
            ("2024-09-02", 180, "Post-treatment", "Post-chemo", ("Stool",)),
            ("2025-02-11", 342, "Follow-up", "Post-chemo", ("Stool", "Blood")),
            ("2025-10-29", 602, "Follow-up", "Post-chemo", ("Blood",)),
        ],
        3: [
            ("2024-06-03", 21, "During-treatment", "During-chemo", ("Stool", "Blood")),
            ("2024-11-19", 190, "Post-treatment", "Post-chemo", ("Stool",)),
            ("2026-01-27", 624, "Follow-up", "Post-chemo", ("Stool", "Blood")),
        ],
        4: [
            ("2024-03-12", -7, "Pre-treatment", "Pre-chemo", ("Stool", "Blood")),
            ("2024-05-28", 70, "During-treatment", "During-chemo", ("Blood",)),
            ("2024-08-15", 149, "Post-treatment", "Post-chemo", ("Stool",)),
            ("2025-04-09", 386, "Follow-up", "Post-chemo", ("Stool", "Blood")),
            ("2026-03-18", 730, "Follow-up", "Post-chemo", ("Stool",)),
            ("2026-08-04", 869, "Follow-up", "Post-chemo", ("Blood",)),
        ],
        5: [
            ("2024-09-21", 45, "During-treatment", "During-chemo", ("Stool",)),
            ("2025-01-16", 162, "Post-treatment", "Post-chemo", ("Stool", "Blood")),
            ("2025-05-06", 272, "Follow-up", "Post-chemo", ("Blood",)),
            ("2025-12-18", 498, "Follow-up", "Post-chemo", ("Stool", "Blood")),
        ],
        6: [
            ("2024-04-07", -21, "Pre-treatment", "Pre-chemo", ("Stool",)),
            ("2024-04-29", 1, "During-treatment", "During-chemo", ("Stool", "Blood")),
            ("2024-06-24", 57, "During-treatment", "During-chemo", ("Blood",)),
            ("2024-12-06", 222, "Post-treatment", "Post-chemo", ("Stool", "Blood")),
            ("2025-08-13", 472, "Follow-up", "Post-chemo", ("Stool",)),
            ("2026-02-25", 668, "Follow-up", "Post-chemo", ("Stool", "Blood")),
            ("2026-07-19", 812, "Follow-up", "Post-chemo", ("Blood",)),
        ],
        7: [
            ("2024-02-09", pd.NA, "Control", "Control", ("Stool", "Blood")),
            ("2024-08-30", pd.NA, "Control", "Control", ("Stool",)),
            ("2025-03-05", pd.NA, "Control", "Control", ("Blood",)),
            ("2026-04-16", pd.NA, "Control", "Control", ("Stool", "Blood")),
        ],
        8: [
            ("2024-05-03", pd.NA, "Control", "Control", ("Stool",)),
            ("2025-01-22", pd.NA, "Control", "Control", ("Stool", "Blood")),
        ],
        9: [
            ("2025-07-30", 330, "Follow-up", "Post-chemo", ("Stool", "Blood")),
            ("2026-05-12", 617, "Follow-up", "Post-chemo", ("Stool",)),
        ],
    }
    samples = []
    type_counts: dict[tuple[int, str], int] = {}
    for donor, patient_design in longitudinal_design.items():
        patient_id = f"Patient_{donor:02d}"
        treatment_group = "Control" if donor in {7, 8} else "Chemotherapy"
        therapy_regimen = "FOLFOX" if treatment_group == "Chemotherapy" else pd.NA
        for visit_index, (
            date,
            days_from_start,
            sampling_stage,
            treatment_status,
            specimen_types,
        ) in enumerate(patient_design, 1):
            for sample_type in specimen_types:
                type_key = (donor, sample_type)
                type_counts[type_key] = type_counts.get(type_key, 0) + 1
                type_code = "ST" if sample_type == "Stool" else "BL"
                sample_id = f"P{donor:02d}_{type_code}{type_counts[type_key]:02d}"
                is_blood = sample_type == "Blood"
                has_exposure = (
                    treatment_group == "Chemotherapy"
                    and is_blood
                    and pd.notna(days_from_start)
                    and days_from_start >= 0
                )
                drug_concentration = (
                    round(
                        float(
                            max(
                                0.02,
                                rng.lognormal(mean=1.2, sigma=0.45)
                                * np.exp(-float(days_from_start) / 900),
                            )
                        ),
                        3,
                    )
                    if has_exposure and (donor + visit_index) % 5 != 0
                    else np.nan
                )
                drug_auc = (
                    round(float(rng.normal(24 + donor * 0.7, 3.2)), 2)
                    if has_exposure and pd.notna(drug_concentration) and visit_index % 2 == 0
                    else np.nan
                )
                samples.append(
                    {
                        "sample_id": sample_id,
                        "project_id": "P1",
                        "donor_id": f"example_D{donor:02d}",
                        "patient_id": patient_id,
                        "collection_date": date,
                        "days_from_treatment_start": days_from_start,
                        "relative_timepoint": (
                            f"Day_{int(days_from_start)}"
                            if pd.notna(days_from_start)
                            else pd.NA
                        ),
                        "sampling_stage": sampling_stage,
                        "treatment_group": treatment_group,
                        "treatment_status": treatment_status,
                        "therapy_regimen": therapy_regimen,
                        "sample_type": sample_type,
                        "drug_concentration": drug_concentration,
                        "drug_concentration_unit": "mg/L" if pd.notna(drug_concentration) else pd.NA,
                        "drug_auc": drug_auc,
                        "drug_auc_unit": "mg*h/L" if pd.notna(drug_auc) else pd.NA,
                    }
                )
    meta = pd.DataFrame(samples)
    meta.to_csv(P1_DATASET_DIR / "example_sample_metadata.csv", index=False)

    clinical = meta.copy()
    clinical["pat_id"] = clinical["patient_id"]
    clinical["date_stool_sample"] = clinical["collection_date"]
    clinical["age"] = (
        clinical["patient_id"].str[-2:].astype(int).map(lambda x: 52 + x * 3)
    )
    patient_number = clinical["patient_id"].str[-2:].astype(int)
    clinical["sex"] = patient_number.map(lambda x: "Female" if x % 2 else "Male")
    clinical["BMI"] = patient_number.map(lambda x: round(21.5 + x * 0.85, 1))
    clinical["diagnosis"] = clinical["treatment_group"].map(
        {"Chemotherapy": "Colorectal cancer", "Control": "Non-cancer control"}
    )
    clinical["cancer_location"] = patient_number.map(
        lambda x: "Left-sided CRC" if x % 2 else "Right-sided CRC"
    )
    clinical["disease_stage"] = patient_number.map(
        lambda x: ["Stage II", "Stage III", "Stage IV"][x % 3]
    )
    clinical["response_group"] = patient_number.map(
        lambda x: ["Responder", "Stable disease", "Non-responder"][x % 3]
    )
    control_mask = clinical["treatment_group"] == "Control"
    clinical.loc[
        control_mask, ["cancer_location", "disease_stage", "response_group"]
    ] = pd.NA
    clinical["diagnosis_subtype"] = clinical["cancer_location"]
    clinical["chemotherapy_naive"] = clinical["treatment_status"].eq("Pre-chemo")
    clinical["antibiotic_use"] = clinical["patient_id"].str[-2:].astype(int).map(
        lambda x: "yes" if x in {3, 6} else "no"
    )
    clinical["diet"] = clinical["patient_id"].str[-2:].astype(int).map(
        lambda x: ["omnivore", "vegetarian", "high-fibre"][x % 3]
    )
    clinical["therapy_regimen"] = clinical["treatment_group"].map(
        {"Chemotherapy": "FOLFOX", "Control": pd.NA}
    )
    clinical["therapy_setting"] = clinical["treatment_group"].map(
        {"Chemotherapy": "adjuvant", "Control": pd.NA}
    )
    clinical["drug_auc"] = pd.to_numeric(clinical["drug_auc"], errors="coerce")
    clinical[
        [
            "pat_id",
            "patient_id",
            "sample_id",
            "project_id",
            "collection_date",
            "date_stool_sample",
            "days_from_treatment_start",
            "relative_timepoint",
            "sampling_stage",
            "treatment_group",
            "treatment_status",
            "therapy_regimen",
            "sample_type",
            "drug_concentration",
            "drug_concentration_unit",
            "drug_auc",
            "drug_auc_unit",
            "age",
            "sex",
            "BMI",
            "diagnosis",
            "diagnosis_subtype",
            "cancer_location",
            "disease_stage",
            "response_group",
            "chemotherapy_naive",
            "antibiotic_use",
            "diet",
            "therapy_setting",
        ]
    ].to_csv(P1_DATASET_DIR / "example_clinical_metadata.csv", index=False)
    taxa = [f"example_species_{i:03d}" for i in range(1, 41)]
    mets = [f"example_metabolite_{i:03d}" for i in range(1, 301)]
    base_tax = rng.dirichlet(np.linspace(0.5, 3, 40), len(longitudinal_design))
    base_met = rng.lognormal(7, 0.7, (len(longitudinal_design), 300))
    micro = []
    metabolomics = []
    for s in meta.to_dict("records"):
        donor = int(s["donor_id"][-2:]) - 1
        stage_shift = {
            "Pre-treatment": 0.0,
            "During-treatment": 0.22,
            "Post-treatment": 0.12,
            "Follow-up": -0.05,
            "Control": 0.0,
        }.get(str(s["sampling_stage"]), 0.0)
        te = rng.normal(stage_shift, 0.18, 40)
        me = rng.normal(stage_shift * 0.45, 0.16, 300)
        comp = base_tax[donor] * np.exp(te + rng.normal(0, 0.12, 40))
        comp /= comp.sum()
        if s["sample_type"] == "Stool":
            micro.append([s["sample_id"], *comp])
        metabolomics.append(
            [s["sample_id"], *(base_met[donor] * np.exp(me + rng.normal(0, 0.1, 300)))]
        )
    pd.DataFrame(micro, columns=["sample_id", *taxa]).to_parquet(
        P1_DATASET_DIR / "example_microbiome_abundance.parquet", index=False
    )
    pd.DataFrame(metabolomics, columns=["sample_id", *mets]).to_parquet(
        P1_DATASET_DIR / "example_metabolomics_abundance.parquet", index=False
    )
    pd.DataFrame(
        {
            "feature_id": taxa,
            "genus": [f"ExampleGenus{i%20+1}" for i in range(40)],
            "species": [f"Example species {i+1}" for i in range(40)],
        }
    ).to_csv(P1_DATASET_DIR / "example_taxonomy.csv", index=False)
    classes = [
        "Lipids",
        "Organic acids",
        "Organoheterocyclics",
        "Benzenoids",
        "Nucleosides",
    ]
    ann = pd.DataFrame(
        {
            "feature_id": mets,
            "metabolite_name": [f"Example metabolite {i}" for i in range(1, 301)],
            "HMDB_subclass": [f"Demo subclass {i%30+1}" for i in range(300)],
            "annotation_confidence": "demo",
            "HMDB_id": None,
            "HMDB_class": [f"Demo class {i%15+1}" for i in range(300)],
            "HMDB_superclass": [classes[i % 5] for i in range(300)],
            "feature_role": "other_metabolite",
            "parent_drug_id": None,
            "candidate_relationship": None,
        }
    )
    ann.to_csv(P1_DATASET_DIR / "example_metabolite_annotations.csv", index=False)
    files = {
        "sample_metadata": "example_sample_metadata.csv",
        "microbiome": "example_microbiome_abundance.parquet",
        "taxonomy": "example_taxonomy.csv",
        "metabolomics": "example_metabolomics_abundance.parquet",
        "metabolite_annotations": "example_metabolite_annotations.csv",
        "clinical_metadata": "example_clinical_metadata.csv",
    }
    _yaml(
        P1_DATASET_DIR / "example_dataset_metadata.yaml",
        {
            "dataset_id": "example_P1_001",
            "dataset_name": "Example drug-microbiome dataset",
            "project_id": "P1",
            "producing_group": "T. Zhan & M. Zimmermann-Kogadeeva",
            "omics": ["microbiome", "metabolomics"],
            "sample_type": ["Stool", "Blood"],
            "description": "Synthetic longitudinal example dataset demonstrating microbiome and metabolomics sample availability across irregular clinical visits.",
            "is_example": True,
            "files": files,
        },
    )


def _other_projects(rng: np.random.Generator) -> None:
    for project, (folder, name, omics, sample_types, roles) in DATASET_SPECS.items():
        path = FILE_STORAGE_DIR / project / folder
        path.mkdir(parents=True, exist_ok=True)
        ids = [f"example_{project}_S{i:03d}" for i in range(1, 7)]
        pd.DataFrame(
            {
                "sample_id": ids,
                "project_id": project,
                "sample_type": [sample_types[i % len(sample_types)] for i in range(6)],
                "experimental_group": ["control", "treated"] * 3,
            }
        ).to_csv(path / "example_sample_metadata.csv", index=False)
        files = {"sample_metadata": "example_sample_metadata.csv", **roles}
        for role, filename in roles.items():
            if "annotation" in role:
                frame = pd.DataFrame(
                    {
                        "feature_id": [f"example_{role}_{i:03d}" for i in range(1, 9)],
                        "metabolite_name": [
                            f"Example feature {i}" for i in range(1, 9)
                        ],
                        "HMDB_subclass": "Demo subclass",
                        "annotation_confidence": "demo",
                    }
                )
            else:
                frame = pd.DataFrame(
                    {
                        "sample_id": ids,
                        **{
                            f"example_{role}_{i:03d}": rng.normal(size=6)
                            for i in range(1, 9)
                        },
                    }
                )
            _write_table(path / filename, frame)
        group = next(x[2] for x in PROJECTS if x[0] == project)
        _yaml(
            path / "example_dataset_metadata.yaml",
            {
                "dataset_id": f"example_{project}_001",
                "dataset_name": name,
                "project_id": project,
                "producing_group": group,
                "omics": omics,
                "sample_type": sample_types,
                "description": f"Synthetic example dataset demonstrating {', '.join(omics)} storage.",
                "is_example": True,
                "files": files,
            },
        )


def generate_demo_data(force: bool = False) -> None:
    marker = P1_DATASET_DIR / "example_dataset_metadata.yaml"
    if marker.exists() and not force:
        return
    rng = np.random.default_rng(RANDOM_SEED)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    FILE_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        PROJECTS, columns=["project_id", "project_title", "groups", "research_focus"]
    ).to_csv(METADATA_DIR / "example_projects.csv", index=False)
    _p1(rng)
    _other_projects(rng)
    log.info("Generated example datasets under %s", FILE_STORAGE_DIR)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    generate_demo_data(force=True)
