#!/usr/bin/env python3
"""Build GenoMiCC app upload tables from clinical, sample, and genus-count TSVs.

The app expects:
  * sample metadata: one row per unique ``sample_id`` and a ``project_id`` column
  * amplicon abundance: one row per ``sample_id`` and numeric feature columns

The source genus count matrix is feature-by-sample, so this script transposes it.
Only Sample_ID values shared by the merged metadata and count matrix are emitted.
The source inputs are never modified.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_ROOT = REPO_ROOT.parent / "Genomicc"


def read_tsv(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")
    return pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False)


def require_columns(table: pd.DataFrame, required: set[str], label: str) -> None:
    missing = sorted(required - set(table.columns))
    if missing:
        raise ValueError(f"{label} is missing required columns: {missing}")


def normalize_date_column(
    table: pd.DataFrame, column: str, label: str, *, allow_missing: bool = False
) -> pd.Series:
    """Normalize valid dates to ISO strings and reject missing/unparseable keys."""
    raw = table[column].astype(str).str.strip()
    missing = raw.str.upper().isin({"", "NA", "N/A", "NAN", "NONE"})
    if missing.any() and not allow_missing:
        raise ValueError(
            f"{label} contains {int(missing.sum())} missing {column} values"
        )
    parsed = pd.to_datetime(raw.mask(missing), errors="coerce")
    invalid = parsed.isna() & ~missing
    if invalid.any():
        examples = raw[invalid].drop_duplicates().head(5).tolist()
        raise ValueError(
            f"{label} contains unparseable {column} values, e.g. {examples}"
        )
    table[column] = parsed.dt.strftime("%Y-%m-%d")
    return missing


def prepare_tables(
    clinical_path: Path,
    sample_path: Path,
    counts_path: Path,
    project_id: str,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int | str]]:
    clinical = read_tsv(clinical_path)
    samples = read_tsv(sample_path)
    counts = read_tsv(counts_path)

    join_keys = ["pat_id", "date_stool_sample"]
    require_columns(clinical, set(join_keys), "Clinical table")
    require_columns(samples, {"Sample_ID", *join_keys}, "Sample table")
    if counts.shape[1] < 2:
        raise ValueError(
            "Genus count table must contain one feature column and sample columns"
        )

    clinical_source_rows = len(clinical)
    sample_source_rows = len(samples)
    for table, label in ((clinical, "Clinical table"), (samples, "Sample table")):
        table["pat_id"] = table["pat_id"].astype(str).str.strip()
        if table["pat_id"].eq("").any():
            raise ValueError(f"{label} contains missing pat_id values")
        missing_dates = normalize_date_column(
            table, "date_stool_sample", label, allow_missing=True
        )
        if label == "Clinical table":
            # Rows without a stool date cannot participate in the requested join.
            clinical = clinical.loc[~missing_dates].copy()
        else:
            # Controls/non-stool entries without dates cannot be clinically linked.
            samples = samples.loc[~missing_dates].copy()

    samples["Sample_ID"] = samples["Sample_ID"].astype(str).str.strip()
    if samples["Sample_ID"].eq("").any() or samples["Sample_ID"].duplicated().any():
        raise ValueError("Sample table Sample_ID values must be present and unique")
    if clinical.duplicated(join_keys).any():
        raise ValueError(
            "Clinical table has multiple rows for the same pat_id/date_stool_sample; "
            "the metadata merge would be ambiguous"
        )

    merged = samples.merge(
        clinical,
        on=join_keys,
        how="left",
        validate="many_to_one",
        indicator=True,
        suffixes=("_sample", "_clinical"),
    )

    feature_column = counts.columns[0]
    feature_ids = counts[feature_column].astype(str).str.strip()
    count_sample_ids = pd.Index(counts.columns[1:].astype(str).str.strip())
    if feature_ids.eq("").any() or feature_ids.duplicated().any():
        raise ValueError(
            f"Count feature IDs in {feature_column!r} must be present and unique"
        )
    if count_sample_ids.has_duplicates or count_sample_ids.to_series().eq("").any():
        raise ValueError("Count matrix sample columns must be present and unique")

    numeric_counts = counts.iloc[:, 1:].apply(pd.to_numeric, errors="coerce")
    if numeric_counts.isna().any().any():
        bad = int(numeric_counts.isna().sum().sum())
        raise ValueError(
            f"Count matrix contains {bad} missing or non-numeric abundance values"
        )
    if (numeric_counts < 0).any().any():
        raise ValueError("Count matrix contains negative abundance values")

    metadata_ids = set(merged["Sample_ID"])
    count_ids = set(count_sample_ids)
    shared_ids = metadata_ids & count_ids
    if not shared_ids:
        raise ValueError(
            "No Sample_ID values overlap the sample metadata and genus count matrix"
        )

    # Preserve count-matrix sample order in both outputs.
    ordered_ids = [
        sample_id for sample_id in count_sample_ids if sample_id in shared_ids
    ]
    matched = merged.set_index("Sample_ID").loc[ordered_ids].reset_index()
    clinical_matches = matched["_merge"].eq("both")
    if not clinical_matches.all():
        examples = matched.loc[~clinical_matches, "Sample_ID"].head(10).tolist()
        raise ValueError(
            f"{int((~clinical_matches).sum())} sequenced samples lack a clinical match "
            f"on pat_id/date_stool_sample, e.g. {examples}"
        )

    matched = matched.drop(columns="_merge")
    matched.insert(0, "sample_id", matched.pop("Sample_ID"))
    matched.insert(1, "project_id", project_id)

    numeric_counts.columns = count_sample_ids
    numeric_counts.index = feature_ids
    abundance = numeric_counts.loc[:, ordered_ids].T
    abundance.index.name = "sample_id"
    abundance = abundance.reset_index()

    if matched["sample_id"].tolist() != abundance["sample_id"].tolist():
        raise AssertionError("Output metadata and abundance sample order differs")

    report: dict[str, int | str] = {
        "clinical_rows": clinical_source_rows,
        "clinical_rows_without_stool_date": clinical_source_rows - len(clinical),
        "sample_metadata_rows": sample_source_rows,
        "sample_rows_without_stool_date": sample_source_rows - len(samples),
        "count_matrix_samples": len(count_sample_ids),
        "count_matrix_features": len(feature_ids),
        "shared_output_samples": len(ordered_ids),
        "sample_rows_without_counts": len(metadata_ids - count_ids),
        "count_samples_without_metadata": len(count_ids - metadata_ids),
        "output_project_id": project_id,
        "metadata_output_columns": len(matched.columns),
    }
    return matched, abundance, report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--clinical",
        type=Path,
        default=DEFAULT_DATA_ROOT / "02_clean_metadata" / "clinical_clean_26-07-03.tsv",
    )
    parser.add_argument(
        "--samples",
        type=Path,
        default=DEFAULT_DATA_ROOT / "02_clean_metadata" / "sample_clean_26-07-03.tsv",
    )
    parser.add_argument(
        "--counts",
        type=Path,
        default=DEFAULT_DATA_ROOT
        / "03_taxonomic_profiles"
        / "count_mat_genus_filtered_26-07-03.tsv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / "prepared_uploads" / "genomicc_microbiome",
    )
    parser.add_argument(
        "--project-id",
        default="GenomiCC",
        help="Value added to required project_id column",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    metadata, abundance, report = prepare_tables(
        args.clinical.resolve(),
        args.samples.resolve(),
        args.counts.resolve(),
        args.project_id,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = args.output_dir / "genomicc_microbiome_sample_metadata.tsv"
    abundance_path = args.output_dir / "genomicc_amplicon_genus_counts.tsv"
    report_path = args.output_dir / "preparation_report.json"
    metadata.to_csv(metadata_path, sep="\t", index=False, na_rep="NA")
    abundance.to_csv(abundance_path, sep="\t", index=False)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {**report, "metadata": str(metadata_path), "amplicon": str(abundance_path)},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
