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
        "H. Brenner & T. Clavel",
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
    drugs = [f"example_drug_{i:02d}" for i in range(1, 30)]
    samples = []
    for donor in range(1, 5):
        for i, drug in enumerate(drugs, 1):
            pair = f"example_pair_D{donor:02d}_{i:02d}"
            for treatment in ("DMSO", drug):
                samples.append(
                    {
                        "sample_id": f"example_P1_S{len(samples)+1:04d}",
                        "project_id": "P1",
                        "donor_id": f"example_D{donor:02d}",
                        "treatment": treatment,
                        "control_type": "DMSO" if treatment == "DMSO" else "",
                        "time_point": "24h",
                        "replicate": 1,
                        "sample_type": "stool",
                        "experiment_id": "example_P1_EXP01",
                        "pair_id": pair,
                        "concentration": 0 if treatment == "DMSO" else 0.1,
                        "concentration_unit": "uM",
                    }
                )
    meta = pd.DataFrame(samples)
    meta.to_csv(P1_DATASET_DIR / "example_sample_metadata.csv", index=False)
    taxa = [f"example_species_{i:03d}" for i in range(1, 41)]
    mets = [f"example_metabolite_{i:03d}" for i in range(1, 301)]
    base_tax = rng.dirichlet(np.linspace(0.5, 3, 40), 4)
    tax_effect = rng.normal(0, 0.45, (29, 40))
    tax_effect[:, :4] -= 1
    base_met = rng.lognormal(7, 0.7, (4, 300))
    met_effect = rng.normal(0, 0.22, (29, 300))
    met_effect[:, :12] += 0.55
    micro = []
    metabolomics = []
    for s in samples:
        donor = int(s["donor_id"][-2:]) - 1
        idx = None if s["treatment"] == "DMSO" else int(s["treatment"][-2:]) - 1
        te = np.zeros(40) if idx is None else tax_effect[idx]
        me = np.zeros(300) if idx is None else met_effect[idx]
        comp = base_tax[donor] * np.exp(te + rng.normal(0, 0.12, 40))
        comp /= comp.sum()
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
    for i, drug in enumerate(drugs):
        ix = i * 3
        ann.loc[ix, ["feature_role", "parent_drug_id", "candidate_relationship"]] = [
            "parent_drug",
            drug,
            "synthetic parent feature",
        ]
        ann.loc[
            [ix + 1, ix + 2],
            ["feature_role", "parent_drug_id", "candidate_relationship"],
        ] = [["candidate_drug_metabolite", drug, "synthetic candidate association"]] * 2
    ann.to_csv(P1_DATASET_DIR / "example_metabolite_annotations.csv", index=False)
    modes = [
        "DNA damage",
        "DNA synthesis",
        "microtubule targeting",
        "kinase inhibition",
        "protein synthesis",
        "other",
    ]
    drug_meta = pd.DataFrame(
        {
            "drug_id": drugs,
            "drug_name": [f"Example drug {i}" for i in range(1, 30)],
            "drug_class": "demo investigational",
            "mode_of_action": [modes[i % 6] for i in range(29)],
            "primary_target": [f"Example target {i%9+1}" for i in range(29)],
            "target_process": [modes[i % 6] for i in range(29)],
            "metadata_status": "demo",
        }
    )
    drug_meta.to_csv(P1_DATASET_DIR / "example_drug_metadata.csv", index=False)
    pd.DataFrame(
        [
            (d, t, float(np.clip(rng.beta(2, 3) + (-tax_effect[i, j]) * 0.15, 0, 1)))
            for i, d in enumerate(drugs)
            for j, t in enumerate(taxa)
        ],
        columns=["drug_id", "taxon_id", "growth_inhibition"],
    ).to_csv(P1_DATASET_DIR / "example_single_strain_response.csv", index=False)
    genes = []
    evidence = []
    statuses = ["Not tested", "Candidate", "Supported", "Validated", "Contradicted"]
    for i, d in enumerate(drugs, 1):
        for j in range(1, 4):
            species = taxa[(i + j * 5 - 1) % 40]
            gene = f"example_gene_{i:02d}_{j}"
            genes.append(
                (
                    gene,
                    species,
                    f"Example enzyme {j}",
                    f"example_protein_{i:02d}_{j}",
                    "Synthetic homology hit",
                    f"Example reference enzyme {j}",
                    rng.uniform(30, 95),
                    rng.uniform(45, 100),
                    10 ** rng.uniform(-60, -3),
                    rng.uniform(40, 300),
                    "Demo functional annotation",
                    j,
                )
            )
            evidence.append(
                (
                    f"example_relationship_{i:02d}_{j}",
                    d,
                    mets[(i - 1) * 3 + 1],
                    species,
                    gene,
                    "Candidate",
                    "Candidate",
                    statuses[(i + j) % 5],
                    statuses[(i + 2 * j) % 5],
                    statuses[(i + 3 * j) % 5],
                )
            )
    pd.DataFrame(
        genes,
        columns=[
            "gene_id",
            "species_id",
            "gene_name",
            "protein_id",
            "annotation",
            "reference_enzyme",
            "sequence_identity",
            "query_coverage",
            "e_value",
            "bit_score",
            "functional_annotation",
            "candidate_rank",
        ],
    ).to_csv(P1_DATASET_DIR / "example_candidate_genes.csv", index=False)
    pd.DataFrame(
        evidence,
        columns=[
            "relationship_id",
            "drug_id",
            "metabolite_id",
            "species_id",
            "gene_id",
            "association_status",
            "genome_status",
            "species_assay_status",
            "enzyme_assay_status",
            "in_vivo_status",
        ],
    ).to_csv(P1_DATASET_DIR / "example_validation_evidence.csv", index=False)
    assays = []
    for t in (0, 6, 12, 24):
        for rep in range(1, 4):
            assays.append(
                (
                    f"example_assay_{t}_{rep}",
                    "example_validation_01",
                    drugs[0],
                    taxa[5],
                    t,
                    0.1,
                    100 * np.exp(-t / 30) + rng.normal(0, 2),
                    50 * (1 - np.exp(-t / 20)) + rng.normal(0, 2),
                    max(0.1, 1 - 0.02 * t + rng.normal(0, 0.03)),
                    rep,
                    "live bacteria",
                )
            )
    pd.DataFrame(
        assays,
        columns=[
            "assay_id",
            "experiment_id",
            "drug_id",
            "species_id",
            "time",
            "drug_concentration",
            "parent_drug_abundance",
            "candidate_metabolite_abundance",
            "growth",
            "replicate",
            "control_type",
        ],
    ).to_csv(P1_DATASET_DIR / "example_single_species_assay.csv", index=False)
    pd.DataFrame(
        columns=[
            "assay_id",
            "enzyme_id",
            "gene_id",
            "drug_id",
            "substrate_concentration",
            "time",
            "parent_drug_abundance",
            "product_abundance",
            "replicate",
            "control_type",
        ]
    ).to_csv(P1_DATASET_DIR / "example_single_enzyme_assay.csv", index=False)
    pd.DataFrame(
        columns=[
            "animal_id",
            "experimental_group",
            "drug_id",
            "colonization_status",
            "candidate_species",
            "candidate_gene_status",
        ]
    ).to_csv(P1_DATASET_DIR / "example_animals.csv", index=False)
    pd.DataFrame(
        columns=[
            "animal_id",
            "time_point",
            "tumor_measurement",
            "sample_id",
            "tissue",
            "parent_drug_concentration",
            "candidate_metabolite_concentration",
        ]
    ).to_csv(P1_DATASET_DIR / "example_animal_measurements.csv", index=False)
    files = {
        "sample_metadata": "example_sample_metadata.csv",
        "microbiome": "example_microbiome_abundance.parquet",
        "taxonomy": "example_taxonomy.csv",
        "metabolomics": "example_metabolomics_abundance.parquet",
        "metabolite_annotations": "example_metabolite_annotations.csv",
        "drug_metadata": "example_drug_metadata.csv",
        "single_strain_response": "example_single_strain_response.csv",
        "candidate_genes": "example_candidate_genes.csv",
        "validation_evidence": "example_validation_evidence.csv",
        "species_assays": "example_single_species_assay.csv",
        "enzyme_assays": "example_single_enzyme_assay.csv",
        "animals": "example_animals.csv",
        "animal_measurements": "example_animal_measurements.csv",
    }
    _yaml(
        P1_DATASET_DIR / "example_dataset_metadata.yaml",
        {
            "dataset_id": "example_P1_001",
            "dataset_name": "Example drug-microbiome dataset",
            "project_id": "P1",
            "producing_group": "H. Brenner & T. Clavel",
            "omics": ["microbiome", "metabolomics", "drug_response"],
            "sample_type": ["stool"],
            "description": "Synthetic example dataset demonstrating paired drug-treated microbial communities and metabolomics analysis.",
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
