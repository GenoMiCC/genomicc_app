from pathlib import Path

import pandas as pd

from src.data.prepare_genomicc_microbiome_upload import prepare_tables


def write_tsv(path: Path, data: pd.DataFrame) -> Path:
    data.to_csv(path, sep="\t", index=False)
    return path


def test_preparation_merges_by_patient_and_date_then_transposes_counts(tmp_path):
    clinical = pd.DataFrame(
        {
            "pat_id": ["FLU007", "FLU007"],
            "date_stool_sample": ["2026-01-01", "2026-02-01"],
            "diagnosis": ["CRC", "CRC"],
            "chemotherapy_naive": ["y", "n"],
        }
    )
    samples = pd.DataFrame(
        {
            "Sample_ID": ["Tianzuo001", "Tianzuo002", "Tianzuo999"],
            "pat_id": ["FLU007", "FLU007", "FLU999"],
            "date_stool_sample": ["2026-01-01", "2026-02-01", "2026-03-01"],
            "seq_date": ["260101", "260201", "260301"],
        }
    )
    counts = pd.DataFrame(
        {
            "bac": ["Bacteroides", "Faecalibacterium"],
            "Tianzuo002": [3, 4],
            "Tianzuo001": [1, 2],
        }
    )

    metadata, abundance, report = prepare_tables(
        write_tsv(tmp_path / "clinical.tsv", clinical),
        write_tsv(tmp_path / "samples.tsv", samples),
        write_tsv(tmp_path / "counts.tsv", counts),
        "P-test",
    )

    assert metadata["sample_id"].tolist() == ["Tianzuo002", "Tianzuo001"]
    assert metadata["chemotherapy_naive"].tolist() == ["n", "y"]
    assert metadata["project_id"].tolist() == ["P-test", "P-test"]
    assert abundance.to_dict("list") == {
        "sample_id": ["Tianzuo002", "Tianzuo001"],
        "Bacteroides": [3, 1],
        "Faecalibacterium": [4, 2],
    }
    assert report["shared_output_samples"] == 2
    assert report["sample_rows_without_counts"] == 1
