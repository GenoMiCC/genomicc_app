from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE_STORAGE_DIR = ROOT / "file_storage"
METADATA_DIR = ROOT / "metadata"
P1_DATASET_DIR = FILE_STORAGE_DIR / "P1" / "example_drug_microbiome_dataset"
MICROBIOME_PATH = P1_DATASET_DIR / "example_microbiome_abundance.parquet"
METABOLOMICS_PATH = P1_DATASET_DIR / "example_metabolomics_abundance.parquet"
STRAIN_PATH = P1_DATASET_DIR / "example_single_strain_response.csv"
PROJECT_NAME = "Multi-Omics Data Integration Portal"
RANDOM_SEED = 42
