"""Small, file-role-driven helpers for previewing and uploading processed datasets."""

from __future__ import annotations
from io import BytesIO
from pathlib import Path
import hashlib
import json
import tempfile
import uuid
import pandas as pd
import yaml
from src.data.metadata_semantics import normalize_column_name
from src.data.schemas import validate_sample_metadata, validate_wide_abundance
from src.data.roles import NON_OMICS_ROLES

RAW_SUFFIXES = (".fastq", ".fastq.gz", ".fq", ".fq.gz", ".mzml", ".mzxml", ".raw")
PROCESSED_ONLY_MESSAGE = "This portal accepts processed data only. Please process raw sequencing, mass-spectrometry, imaging, or other instrument data using the appropriate upstream pipeline before upload."
SEQUENCING_ROLES = ("amplicon", "wgs", "microbiome")
UPLOAD_OMICS_ROLES = ("amplicon", "wgs", "metabolomics", "proteomics")
MICROBE_METABOLITE_REQUIRED_COLUMNS = {
    "metabolite",
    "measurement_value",
    "species_or_strain",
    "connection_id",
}
MICROBE_METABOLITE_COLUMNS = [
    "metabolite",
    "measurement_value",
    "species_or_strain",
    "connection_id",
    "replicate",
    "sample_name",
]
MICROBE_METABOLITE_KEYWORDS = {
    "metabolite": ("metabolite", "compound", "feature"),
    "measurement_value": ("concentration", "intensity", "value"),
    "microbial_abundance": ("abundance",),
    "species_or_strain": ("species", "strain", "organism", "taxon"),
    "replicate": ("rep", "replicate"),
    "sample_name": ("sample", "filename", "file"),
    "connection_id": ("sample_id", "index_column", "index", "id"),
}
EXAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "example"
EXAMPLE_FILES = {
    "sample_metadata": "example_sample_metadata.csv",
    "amplicon": "example_amplicon_abundance.csv",
    "wgs": "example_wgs_abundance.csv",
    "metabolomics": "example_metabolomics_abundance.csv",
    "proteomics": "example_proteomics_abundance.csv",
}


def reject_raw_file(name: str) -> None:
    if str(name).lower().endswith(RAW_SUFFIXES):
        raise ValueError(PROCESSED_ONLY_MESSAGE)


def read_processed_file(name: str, data: bytes) -> pd.DataFrame:
    reject_raw_file(name)
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(BytesIO(data))
    if suffix == ".tsv":
        return pd.read_csv(BytesIO(data), sep="\t")
    if suffix == ".parquet":
        return pd.read_parquet(BytesIO(data))
    if suffix == ".xlsx":
        return pd.read_excel(BytesIO(data))
    raise ValueError("Supported processed table formats are CSV, TSV, Parquet, and XLSX")


def suggest_microbe_metabolite_column(
    columns: list[str], role: str, exclude: set[str] | None = None
) -> str | None:
    """Suggest a semantic mapping from column names only; users must confirm it."""
    blocked = exclude or set()
    keywords = MICROBE_METABOLITE_KEYWORDS.get(role, ())
    normalized = [(col, normalize_column_name(col)) for col in columns if col not in blocked]
    for col, name in normalized:
        if role == "measurement_value" and "abundance" in name:
            continue
        if any(keyword in name for keyword in keywords):
            return col
    return None


def detect_microbe_metabolite_structure(df: pd.DataFrame) -> dict:
    """Classify likely long vs wide structure using shape and dtypes only."""
    columns = list(df.columns)
    numeric_cols = [col for col in columns if pd.api.types.is_numeric_dtype(df[col])]
    metabolite_col = suggest_microbe_metabolite_column(columns, "metabolite")
    value_col = suggest_microbe_metabolite_column(columns, "measurement_value")
    species_col = suggest_microbe_metabolite_column(columns, "species_or_strain")
    connection_col = suggest_microbe_metabolite_column(columns, "connection_id")
    likely_long = (
        metabolite_col is not None
        and value_col is not None
        and species_col is not None
        and len(numeric_cols) <= max(2, len(columns) // 2)
    )
    likely_wide = len(numeric_cols) >= 2 and not likely_long
    detected = "long" if likely_long else "wide" if likely_wide else "long"
    return {
        "format": detected,
        "numeric_columns": numeric_cols,
        "suggestions": {
            "metabolite": metabolite_col,
            "measurement_value": value_col,
            "species_or_strain": species_col,
            "connection_id": connection_col,
            "replicate": suggest_microbe_metabolite_column(columns, "replicate"),
            "sample_name": suggest_microbe_metabolite_column(columns, "sample_name"),
        },
    }


def canonicalize_microbe_metabolite_table(
    df: pd.DataFrame, input_format: str, mapping: dict
) -> pd.DataFrame:
    """Return canonical long microbe-metabolite measurements."""
    optional_fields = {"replicate", "sample_name"}
    required_roles = (
        MICROBE_METABOLITE_REQUIRED_COLUMNS
        if input_format == "long"
        else {"species_or_strain", "connection_id"}
    )
    missing = [role for role in required_roles if role not in mapping or not mapping[role]]
    if missing:
        raise ValueError(
            "Missing microbe-metabolite column mappings: " + ", ".join(sorted(missing))
        )

    if input_format == "long":
        rename_map = {
            mapping[role]: role
            for role in MICROBE_METABOLITE_COLUMNS
            if mapping.get(role) and mapping.get(role) in df.columns
        }
        canonical = df.rename(columns=rename_map).copy()
    elif input_format == "wide":
        id_vars = [
            mapping[role]
            for role in ["species_or_strain", "connection_id", "replicate", "sample_name"]
            if mapping.get(role) and mapping.get(role) in df.columns
        ]
        value_vars = [col for col in mapping.get("metabolite_columns", []) if col in df.columns]
        if not value_vars:
            raise ValueError("Select at least one metabolite measurement column")
        canonical = df.melt(
            id_vars=id_vars,
            value_vars=value_vars,
            var_name="metabolite",
            value_name="measurement_value",
        )
        canonical = canonical.rename(
            columns={
                mapping["species_or_strain"]: "species_or_strain",
                mapping["connection_id"]: "connection_id",
                **(
                    {mapping["replicate"]: "replicate"}
                    if mapping.get("replicate") in df.columns
                    else {}
                ),
                **(
                    {mapping["sample_name"]: "sample_name"}
                    if mapping.get("sample_name") in df.columns
                    else {}
                ),
            }
        )
    else:
        raise ValueError("Microbe-metabolite format must be 'long' or 'wide'")

    for col in MICROBE_METABOLITE_COLUMNS:
        if col not in canonical:
            canonical[col] = pd.NA if col in optional_fields else ""
    canonical = canonical[MICROBE_METABOLITE_COLUMNS].copy()
    canonical["measurement_value"] = pd.to_numeric(
        canonical["measurement_value"], errors="coerce"
    )
    return canonical


def validate_microbe_metabolite_experiment(
    measurements: pd.DataFrame,
    metadata: pd.DataFrame | None = None,
    *,
    metadata_connection_col: str | None = None,
) -> dict:
    errors = []
    warnings = []
    information = []
    missing = MICROBE_METABOLITE_REQUIRED_COLUMNS - set(measurements.columns)
    if missing:
        errors.append(
            "Microbe-metabolite table is missing canonical columns: "
            + ", ".join(sorted(missing))
        )
    for col in ["metabolite", "species_or_strain", "connection_id"]:
        if col in measurements and measurements[col].isna().any():
            errors.append(f"Microbe-metabolite table contains missing {col} values")
    missing_values = (
        int(measurements["measurement_value"].isna().sum())
        if "measurement_value" in measurements
        else 0
    )
    if missing_values:
        warnings.append(f"{missing_values} measurement values are missing or non-numeric")

    duplicate_subset = [
        col
        for col in ["metabolite", "species_or_strain", "connection_id", "replicate", "sample_name"]
        if col in measurements
    ]
    duplicate_measurements = int(measurements.duplicated(duplicate_subset).sum())
    if duplicate_measurements:
        warnings.append(f"{duplicate_measurements} duplicate measurements detected")

    strains = (
        measurements["species_or_strain"].nunique(dropna=True)
        if "species_or_strain" in measurements
        else 0
    )
    metabolites = (
        measurements["metabolite"].nunique(dropna=True)
        if "metabolite" in measurements
        else 0
    )
    replicates = (
        measurements["replicate"].nunique(dropna=True)
        if "replicate" in measurements
        else 0
    )
    connection_ids = set(
        measurements.get("connection_id", pd.Series(dtype=str)).dropna().astype(str)
    )
    matched = unmatched = None
    normalized = {"microbe_metabolite": measurements}
    if metadata is None or metadata.empty:
        information.append("Metadata not supplied. Strain-metabolite exploration remains available.")
    elif not metadata_connection_col or metadata_connection_col not in metadata:
        errors.append("Strain metadata connection column is required")
    else:
        meta = metadata.copy()
        meta["connection_id"] = meta[metadata_connection_col].astype(str)
        metadata_ids = set(meta["connection_id"].dropna().astype(str))
        matched_ids = connection_ids & metadata_ids
        unmatched_ids = connection_ids - metadata_ids
        matched = len(matched_ids)
        unmatched = len(unmatched_ids)
        if unmatched:
            warnings.append(f"{unmatched} strains are not matched to strain metadata")
        information.append(
            f"{matched} / {len(connection_ids)} strains connected to metadata"
        )
        normalized["strain_metadata"] = meta

    information.append(
        f"{strains} strains, {metabolites} metabolites, {replicates} replicate labels"
    )
    capabilities = {"metabolite_microbe_explorer": not errors}
    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "information": information,
        "overlap": {
            "microbe_metabolite_connections": len(connection_ids),
            "metadata_matched": matched,
            "metadata_unmatched": unmatched,
        },
        "capabilities": capabilities,
        "tables": normalized,
        "microbe_metabolite_summary": {
            "strains": strains,
            "metabolites": metabolites,
            "replicates": replicates,
            "missing_measurements": missing_values,
            "duplicate_measurements": duplicate_measurements,
        },
    }


def validate_uploaded_dataset(
    sample_metadata: pd.DataFrame, abundance_tables: dict[str, pd.DataFrame]
) -> dict[str, int]:
    validate_sample_metadata(sample_metadata.columns.tolist())
    ids = set(sample_metadata.sample_id.astype(str))
    result = {"samples": len(ids)}
    for role, table in abundance_tables.items():
        validate_wide_abundance(table.columns.tolist())
        unknown = set(table.sample_id.astype(str)) - ids
        if unknown:
            raise ValueError(
                f"{role} contains {len(unknown)} sample IDs absent from sample metadata"
            )
        result[f"{role}_features"] = len(table.columns) - 1
    return result


def normalize_abundance(table: pd.DataFrame) -> pd.DataFrame:
    """Accept wide or tidy sample/feature/value input and return a wide matrix."""
    if {"sample_id", "feature_id", "value"}.issubset(table.columns):
        if table.duplicated(["sample_id", "feature_id"]).any():
            raise ValueError(
                "Abundance table contains duplicate sample_id/feature_id rows"
            )
        return (
            table.pivot(index="sample_id", columns="feature_id", values="value")
            .reset_index()
            .rename_axis(None, axis=1)
        )
    return table.copy()


def validate_upload_bundle(
    sample_metadata: pd.DataFrame,
    microbiome: pd.DataFrame | None = None,
    metabolomics: pd.DataFrame | None = None,
    taxonomy: pd.DataFrame | None = None,
    metabolite_annotations: pd.DataFrame | None = None,
    *,
    amplicon: pd.DataFrame | None = None,
    wgs: pd.DataFrame | None = None,
    proteomics: pd.DataFrame | None = None,
) -> dict:
    """Validate processed omics and retain only samples linked through shared IDs.

    ``microbiome`` remains supported for existing callers. New uploads identify
    processed sequencing as amplicon or WGS so its provenance is not lost.
    """
    errors = []
    warnings = []
    information = []
    normalized = {}
    if sample_metadata is None:
        return {
            "valid": False,
            "errors": ["Sample metadata is required"],
            "warnings": [],
            "information": [],
            "overlap": {},
            "capabilities": {},
            "tables": {},
        }
    if "sample_id" not in sample_metadata:
        errors.append("Sample metadata requires a sample_id column")
    if "project_id" not in sample_metadata:
        errors.append("Sample metadata requires a project_id column")
    if "sample_id" in sample_metadata and sample_metadata.sample_id.isna().any():
        errors.append("Sample metadata contains missing sample IDs")
    if "sample_id" in sample_metadata and sample_metadata.sample_id.duplicated().any():
        errors.append("Sample metadata contains duplicate sample IDs")
    sample_metadata = sample_metadata.copy()
    if "sample_id" in sample_metadata:
        sample_metadata["sample_id"] = sample_metadata.sample_id.astype(str)
    meta_ids = set(sample_metadata.get("sample_id", pd.Series(dtype=str)).astype(str))
    information.append(f"{len(meta_ids)} unique metadata samples")
    abundance_tables = {
        role: table
        for role, table in (
            ("microbiome", microbiome),
            ("amplicon", amplicon),
            ("wgs", wgs),
            ("metabolomics", metabolomics),
            ("proteomics", proteomics),
        )
        if table is not None
    }
    if not abundance_tables:
        errors.append("Upload at least one processed omics table")
    feature_sets = {}
    sample_sets = {}
    for role, table in abundance_tables.items():
        if table is None:
            continue
        try:
            wide = normalize_abundance(table)
            validate_wide_abundance(wide.columns.tolist())
        except ValueError as exc:
            errors.append(f"{role}: {exc}")
            continue
        if wide.sample_id.isna().any():
            errors.append(f"{role}: missing sample IDs")
        wide = wide.copy()
        wide["sample_id"] = wide.sample_id.astype(str)
        if wide.sample_id.duplicated().any():
            errors.append(f"{role}: duplicate sample rows")
        feature_cols = [c for c in wide if c != "sample_id"]
        if len(feature_cols) != len(set(map(str, feature_cols))):
            errors.append(f"{role}: duplicate feature columns")
        non_numeric = [
            c for c in feature_cols if not pd.api.types.is_numeric_dtype(wide[c])
        ]
        if non_numeric:
            errors.append(f"{role}: {len(non_numeric)} feature columns are not numeric")
        ids = set(wide.sample_id.astype(str))
        matched = ids & meta_ids
        unmatched = ids - meta_ids
        if not matched:
            errors.append(f"{role}: no sample IDs overlap sample metadata")
        if unmatched:
            warnings.append(
                f"{role}: {len(unmatched)} samples are absent from sample metadata and will be excluded"
            )
        information.append(
            f"{role}: {len(ids)} samples, {len(feature_cols)} features, {len(matched)} matched to metadata"
        )
        normalized[role] = wide
        feature_sets[role] = set(map(str, feature_cols))
        sample_sets[role] = ids
    sequencing_present = any(role in abundance_tables for role in SEQUENCING_ROLES)
    sequencing_features = set().union(
        *(feature_sets.get(role, set()) for role in SEQUENCING_ROLES)
    )
    if sequencing_present and taxonomy is not None:
        if "feature_id" not in taxonomy:
            errors.append("taxonomy: feature_id column is required")
        elif taxonomy.feature_id.duplicated().any():
            errors.append("taxonomy: duplicate feature IDs")
        else:
            missing = sequencing_features - set(taxonomy.feature_id.astype(str))
            extra = set(taxonomy.feature_id.astype(str)) - sequencing_features
            if missing:
                warnings.append(
                    f"taxonomy: missing annotations for {len(missing)} sequencing features"
                )
            if extra:
                warnings.append(
                    f"taxonomy: {len(extra)} annotation rows do not match sequencing features"
                )
            normalized["taxonomy"] = taxonomy
    elif sequencing_present:
        warnings.append(
            "Taxonomy not supplied; feature-level diversity and ordination remain available"
        )
    if metabolomics is not None and metabolite_annotations is not None:
        if "feature_id" not in metabolite_annotations:
            errors.append("metabolite annotations: feature_id column is required")
        elif metabolite_annotations.feature_id.duplicated().any():
            errors.append("metabolite annotations: duplicate feature IDs")
        else:
            missing = feature_sets.get("metabolomics", set()) - set(
                metabolite_annotations.feature_id.astype(str)
            )
            if missing:
                warnings.append(
                    f"metabolite annotations: missing annotations for {len(missing)} features"
                )
            normalized["metabolite_annotations"] = metabolite_annotations
    elif metabolomics is not None:
        warnings.append(
            "Metabolite annotations not supplied; PCA/PCoA and generic feature analysis remain available, but HMDB enrichment is unavailable"
        )
    connected_ids = (
        set.intersection(meta_ids, *sample_sets.values()) if sample_sets else set()
    )
    dropped = {
        "metadata": len(meta_ids - connected_ids),
        **{role: len(ids - connected_ids) for role, ids in sample_sets.items()},
    }
    overlap = {
        "metadata_samples": len(meta_ids),
        "connected_samples": len(connected_ids),
        "input_samples": {role: len(ids) for role, ids in sample_sets.items()},
        "dropped_samples": dropped,
    }
    if sample_sets and not connected_ids:
        errors.append(
            "The uploaded files have no sample IDs connected across metadata and all omics tables"
        )
    elif sample_sets:
        if any(dropped.values()):
            warnings.append(
                f"Only the {len(connected_ids)} sample IDs shared by metadata and every uploaded omics table will be used"
            )
        information.append(
            f"{len(connected_ids)} samples are connected across metadata and all uploaded omics tables"
        )
        normalized = {
            role: (
                table[table.sample_id.astype(str).isin(connected_ids)].copy()
                if role in sample_sets
                else table
            )
            for role, table in normalized.items()
        }
        sample_metadata = sample_metadata[
            sample_metadata.sample_id.astype(str).isin(connected_ids)
        ].copy()
    columns = set(sample_metadata.columns)
    paired = {"treatment", "control_type", "pair_id"}.issubset(columns) or {
        "treatment_id",
        "control_type",
        "pair_id",
    }.issubset(columns)
    capabilities = {
        "sequencing_diversity": sequencing_present,
        "sequencing_ordination": sequencing_present,
        "taxonomic_composition": sequencing_present and taxonomy is not None,
        "metabolomics_ordination": metabolomics is not None,
        "proteomics_preview": proteomics is not None,
        "differential_analysis": paired and bool(abundance_tables),
        "hmdb_enrichment": metabolomics is not None
        and metabolite_annotations is not None
        and "HMDB_subclass" in metabolite_annotations,
        "multiomics_association": sequencing_present
        and metabolomics is not None
        and len(connected_ids) >= 3,
        "paired_treatment_analysis": paired,
    }
    # Backward-compatible names used by the current microbiome page and tests.
    capabilities["microbiome_alpha_diversity"] = capabilities["sequencing_diversity"]
    capabilities["microbiome_ordination"] = capabilities["sequencing_ordination"]
    capabilities["microbiome_composition"] = capabilities["taxonomic_composition"]
    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "information": information,
        "overlap": overlap,
        "capabilities": capabilities,
        "tables": {"sample_metadata": sample_metadata, **normalized},
    }


def persist_temporary_dataset(
    *,
    dataset_name: str,
    dataset_type: str,
    validated: dict,
    is_example: bool = False,
) -> dict:
    """Write validated tables to an isolated OS temporary directory for this session."""
    if not validated.get("valid"):
        raise ValueError("Cannot persist an invalid upload")
    dataset_id = f"temporary_{uuid.uuid4().hex[:10]}"
    root = Path(tempfile.mkdtemp(prefix=f"genomicc_{dataset_id}_"))
    files = {}
    for role, table in validated["tables"].items():
        if role in {"microbiome", "amplicon", "wgs", "metabolomics", "proteomics"}:
            filename = f"{role}_abundance.parquet"
            table.to_parquet(root / filename, index=False)
        else:
            filename = f"{role}.csv"
            table.to_csv(root / filename, index=False)
        files[role] = filename
    omics = [role for role in validated["tables"] if role not in NON_OMICS_ROLES]
    metadata = {
        "dataset_id": dataset_id,
        "dataset_name": dataset_name,
        "omics": omics,
        "is_example": is_example,
        "is_temporary": True,
        "source": "temporary/uploaded",
        "files": files,
        "capabilities": validated["capabilities"],
    }
    (root / "dataset_metadata.yaml").write_text(
        yaml.safe_dump(metadata, sort_keys=False)
    )
    return {**metadata, "dataset_path": str(root)}


def temporary_dataset_signature(
    *,
    dataset_name: str,
    dataset_type: str,
    filenames: dict[str, str],
    validated: dict,
) -> str:
    """Create a stable session signature for one validated upload state."""
    payload = {
        "dataset_name": dataset_name,
        "dataset_type": dataset_type,
        "filenames": dict(sorted(filenames.items())),
        "tables": {},
    }
    for role, table in sorted((validated.get("tables") or {}).items()):
        frame = table.copy()
        frame.columns = [str(column) for column in frame.columns]
        hashed_values = pd.util.hash_pandas_object(frame, index=True).astype("uint64")
        payload["tables"][role] = {
            "shape": frame.shape,
            "columns": list(frame.columns),
            "hash": hashlib.sha256(hashed_values.to_numpy().tobytes()).hexdigest(),
        }
    encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def register_temporary_dataset(
    *,
    registry: list[dict],
    signatures: dict[str, str],
    signature: str,
    dataset_name: str,
    dataset_type: str,
    validated: dict,
    is_example: bool = False,
) -> tuple[list[dict], dict[str, str], dict, bool]:
    """Register a validated upload once and return the active dataset record."""
    if signature in signatures:
        dataset_id = signatures[signature]
        existing = next(
            (record for record in registry if record.get("dataset_id") == dataset_id),
            None,
        )
        if existing is not None:
            return registry, signatures, existing, False

    record = persist_temporary_dataset(
        dataset_name=dataset_name,
        dataset_type=dataset_type,
        validated=validated,
        is_example=is_example,
    )
    registry = [
        item for item in registry if item.get("dataset_id") != record["dataset_id"]
    ]
    registry.append(record)
    signatures = {**signatures, signature: record["dataset_id"]}
    return registry, signatures, record, True


def read_dataset_metadata(data: bytes) -> dict:
    result = yaml.safe_load(data.decode("utf-8")) or {}
    for field in ["dataset_id", "dataset_name", "files"]:
        if field not in result:
            raise ValueError(f"Dataset metadata is missing required field: {field}")
    return result


def load_example_upload_bundle() -> dict[str, pd.DataFrame]:
    """Load or build the legacy small, fully linked upload-test bundle."""
    if all((EXAMPLE_DIR / filename).exists() for filename in EXAMPLE_FILES.values()):
        return {
            role: pd.read_csv(EXAMPLE_DIR / filename)
            for role, filename in EXAMPLE_FILES.items()
        }

    sample_ids = [f"UPLOAD_S{i}" for i in range(1, 7)]
    sample_metadata = pd.DataFrame(
        {
            "sample_id": sample_ids,
            "project_id": ["P1"] * 6,
            "donor_id": [f"D{(i // 2) + 1}" for i in range(6)],
            "treatment": ["DMSO"] * 3 + ["example_treatment"] * 3,
            "control_type": ["DMSO"] * 3 + [""] * 3,
            "pair_id": [f"PAIR{i}" for i in range(1, 7)],
        }
    )
    bundle = {"sample_metadata": sample_metadata}
    for role in ["amplicon", "wgs", "metabolomics", "proteomics"]:
        bundle[role] = pd.DataFrame(
            {
                "sample_id": sample_ids,
                **{
                    f"{role}_feature_{i}": [float(i + j) for j in range(6)]
                    for i in range(1, 9)
                },
            }
        )
    return bundle


def _template_bytes() -> dict[str, bytes]:
    if all((EXAMPLE_DIR / filename).exists() for filename in EXAMPLE_FILES.values()):
        return {
            filename: (EXAMPLE_DIR / filename).read_bytes()
            for filename in EXAMPLE_FILES.values()
        }
    bundle = load_example_upload_bundle()
    return {
        EXAMPLE_FILES[role]: table.to_csv(index=False).encode("utf-8")
        for role, table in bundle.items()
    }


TEMPLATES = _template_bytes()
