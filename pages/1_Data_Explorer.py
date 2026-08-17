from pathlib import Path
import html
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from src.data.discovery import dataset_file, discover_datasets
from src.services.exports import dataframe_csv, export_filename

st.set_page_config(
    page_title="Data Explorer",
    layout="wide",
)

st.title("Data Explorer")


def read_dataset_table(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


@st.cache_data
def summarize_metadata_attributes(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in df.columns:
        series = df[col].dropna()
        if series.empty:
            rows.append(
                {
                    "Attribute": col,
                    "Type": "empty",
                    "Levels / range": "No non-missing values",
                    "Counts / summary": "0 non-missing",
                }
            )
            continue

        unique_count = series.nunique()
        non_missing = len(series)
        numeric = pd.api.types.is_numeric_dtype(series)
        parsed_dates = (
            pd.to_datetime(series, errors="coerce")
            if not numeric and "date" in col.lower()
            else None
        )

        if parsed_dates is not None and parsed_dates.notna().any():
            values = parsed_dates.dropna()
            rows.append(
                {
                    "Attribute": col,
                    "Type": "date",
                    "Levels / range": (
                        f"{values.min().date().isoformat()} → "
                        f"{values.max().date().isoformat()}"
                    ),
                    "Counts / summary": f"{non_missing:,} non-missing values",
                }
            )
        elif numeric and unique_count > 12:
            rows.append(
                {
                    "Attribute": col,
                    "Type": "numeric",
                    "Levels / range": f"{series.min():.3g} → {series.max():.3g}",
                    "Counts / summary": (
                        f"median {series.median():.3g}; "
                        f"{non_missing:,} non-missing values"
                    ),
                }
            )
        elif unique_count <= 12:
            counts = series.astype(str).value_counts()
            rows.append(
                {
                    "Attribute": col,
                    "Type": "categorical",
                    "Levels / range": ", ".join(counts.index),
                    "Counts / summary": " / ".join(str(x) for x in counts.values),
                }
            )
        else:
            rows.append(
                {
                    "Attribute": col,
                    "Type": "high-cardinality",
                    "Levels / range": f"{unique_count:,} unique values",
                    "Counts / summary": f"{non_missing:,} non-missing values",
                }
            )
    return pd.DataFrame(rows)


ROLE_DETAILS = {
    "sample_metadata": ("Metadata", "Sample metadata"),
    "clinical_metadata": ("Metadata", "Clinical metadata"),
    "microbiome": ("Microbiome", "Abundance table"),
    "taxonomy": ("Microbiome", "Taxonomy annotation"),
    "metabolomics": ("Metabolomics", "Metabolite feature table"),
    "metabolite_annotations": ("Metabolomics", "Metabolite annotation"),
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
}

CATEGORY_ORDER = [
    "Metadata",
    "Microbiome",
    "Metabolomics",
    "Transcriptomics",
    "Proteomics",
    "Epigenomics",
    "Drug response",
    "Phenotype / immune",
    "Spatial / imaging",
    "Mechanistic evidence",
    "In vivo templates",
]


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
            return f"{samples:,} samples × {attributes:,} attributes"
        return f"{rows:,} records × {columns:,} attributes"

    if role == "taxonomy":
        return f"{rows:,} taxa × {attributes:,} attributes"

    if role == "metabolite_annotations":
        return f"{rows:,} metabolites × {attributes:,} attributes"

    if role == "drug_metadata":
        return f"{rows:,} drugs × {attributes:,} attributes"

    if role == "candidate_genes":
        return f"{rows:,} genes × {attributes:,} attributes"

    if role == "validation_evidence":
        return f"{rows:,} relationships × {attributes:,} attributes"

    if role in {"animals", "animal_measurements"}:
        return f"{rows:,} records × {columns:,} attributes"

    if "sample_id" in data:
        samples = data["sample_id"].nunique()
        feature_label = {
            "microbiome": "taxa/features",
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
        }.get(role, "features")
        return f"{samples:,} samples × {attributes:,} {feature_label}"

    return f"{rows:,} rows × {columns:,} columns"


def dataset_file_records(row: pd.Series) -> list[dict]:
    records = []
    for role, filename in sorted(
        row.files.items(), key=lambda item: role_sort_key(item[0])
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
            data = read_dataset_table(path)
            dimensions = table_dimension_text(role, data)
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


def sample_summary(row: pd.Series) -> dict[str, str]:
    sample_path = dataset_file(row, "sample_metadata")
    if not sample_path or not sample_path.exists():
        return {"samples": "—", "patients": "—"}

    sample_metadata = read_dataset_table(sample_path)
    samples = (
        f"{sample_metadata['sample_id'].nunique():,}"
        if "sample_id" in sample_metadata
        else "—"
    )
    patients = "—"
    if "pat_id" in sample_metadata:
        patients = f"{sample_metadata['pat_id'].dropna().nunique():,}"
    elif "donor_id" in sample_metadata:
        patients = f"{sample_metadata['donor_id'].dropna().nunique():,}"
    else:
        clinical_path = dataset_file(row, "clinical_metadata")
        if clinical_path and clinical_path.exists():
            clinical_metadata = read_dataset_table(clinical_path)
            if "pat_id" in clinical_metadata:
                patients = f"{clinical_metadata['pat_id'].dropna().nunique():,}"
    return {"samples": samples, "patients": patients}


def safe_analysis_metadata(row: pd.Series) -> pd.DataFrame:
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
            patient_table = clinical[["pat_id", *patient_cols]].drop_duplicates(
                "pat_id"
            )
            metadata = metadata.merge(patient_table, on="pat_id", how="left")

    return metadata


def dynamic_questions(row: pd.Series) -> list[str]:
    roles = set(row.files)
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
    return questions[:5] or [
        "Which files and metadata fields are available to explore?"
    ]


def identifier_table(row: pd.Series) -> pd.DataFrame:
    roles = set(row.files)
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


def available_analyses(row: pd.Series) -> list[dict[str, str]]:
    roles = set(row.files)
    analyses = []
    if {"microbiome"} & roles:
        analyses.extend(
            [
                {
                    "Category": "Microbiome",
                    "Analysis": "Alpha diversity",
                    "Methods": "Shannon, Simpson, observed taxa; paired tests when metadata allow",
                    "Outputs": "paired plot, diversity table",
                },
                {
                    "Category": "Microbiome",
                    "Analysis": "Beta diversity",
                    "Methods": "Bray-Curtis or Jaccard PCoA",
                    "Outputs": "ordination plot, distance matrix",
                },
                {
                    "Category": "Microbiome",
                    "Analysis": "Taxonomic composition",
                    "Methods": "Top-N taxa by selected taxonomy level",
                    "Outputs": "composition plot",
                },
            ]
        )
    if "metabolomics" in roles:
        analyses.extend(
            [
                {
                    "Category": "Metabolomics",
                    "Analysis": "Global structure",
                    "Methods": "PCA; Bray-Curtis PCoA",
                    "Outputs": "ordination plot, feature heatmap",
                },
                {
                    "Category": "Metabolomics",
                    "Analysis": "Differential metabolites",
                    "Methods": "paired tests with FDR when treatment/control metadata allow",
                    "Outputs": "volcano plot, result table",
                },
            ]
        )
    if {"metabolomics", "metabolite_annotations"}.issubset(roles):
        analyses.append(
            {
                "Category": "Metabolomics",
                "Analysis": "Class enrichment",
                "Methods": "HMDB-like category over-representation",
                "Outputs": "enrichment plot and table",
            }
        )
    if {"microbiome", "metabolomics"}.issubset(roles):
        analyses.append(
            {
                "Category": "Multi-omics",
                "Analysis": "Microbe–metabolite associations",
                "Methods": "Spearman correlation with FDR correction",
                "Outputs": "correlation heatmap, association network",
            }
        )
    if {"single_strain_response", "microbiome"} <= roles:
        analyses.append(
            {
                "Category": "Treatment effects",
                "Analysis": "Strain vs community response",
                "Methods": "Spearman/Pearson correlation",
                "Outputs": "scatter plot, ranked response table",
            }
        )
    if {"drug_metadata", "microbiome", "metabolomics"} <= roles:
        analyses.append(
            {
                "Category": "Treatment effects",
                "Analysis": "Drug similarity",
                "Methods": "Tanimoto, response-vector similarity",
                "Outputs": "similarity heatmaps and networks",
            }
        )
    if {"candidate_genes", "validation_evidence"} & roles:
        analyses.append(
            {
                "Category": "Mechanistic investigation",
                "Analysis": "Candidate mechanisms",
                "Methods": "candidate metabolite/species/gene prioritization",
                "Outputs": "ranked tables, evidence matrix, mechanism network",
            }
        )
    return analyses


def eligible_filter_columns(metadata: pd.DataFrame) -> list[str]:
    excluded = {"sample_id"}
    eligible = []
    for col in metadata.columns:
        if col in excluded:
            continue
        series = metadata[col].dropna()
        if series.empty:
            continue
        unique_count = series.nunique()
        if "id" in col.lower() and unique_count > 20:
            continue
        if pd.api.types.is_numeric_dtype(series):
            eligible.append(col)
        elif "date" in col.lower():
            eligible.append(col)
        elif unique_count <= 30:
            eligible.append(col)
    return eligible


def apply_sample_filters(
    metadata: pd.DataFrame, selected_columns: list[str], key_prefix: str
) -> tuple[pd.DataFrame, dict]:
    filtered = metadata.copy()
    active_filters = {}

    for col in selected_columns:
        series = metadata[col].dropna()
        if series.empty:
            continue

        if pd.api.types.is_numeric_dtype(series) and series.nunique() > 12:
            min_value = float(series.min())
            max_value = float(series.max())
            if min_value == max_value:
                continue
            selected_range = st.slider(
                col,
                min_value=min_value,
                max_value=max_value,
                value=(min_value, max_value),
                key=f"{key_prefix}_{col}",
            )
            filtered = filtered[
                filtered[col].isna()
                | filtered[col].between(selected_range[0], selected_range[1])
            ]
            active_filters[col] = selected_range
        elif "date" in col.lower():
            dates = pd.to_datetime(series, errors="coerce").dropna()
            if dates.empty:
                continue
            date_range = st.date_input(
                col,
                value=(dates.min().date(), dates.max().date()),
                key=f"{key_prefix}_{col}",
            )
            if isinstance(date_range, tuple) and len(date_range) == 2:
                low, high = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
                parsed = pd.to_datetime(filtered[col], errors="coerce")
                filtered = filtered[parsed.isna() | parsed.between(low, high)]
                active_filters[col] = [str(date_range[0]), str(date_range[1])]
        else:
            options = sorted(series.astype(str).unique())
            selected_values = st.multiselect(
                col,
                options,
                default=options,
                key=f"{key_prefix}_{col}",
            )
            if selected_values:
                filtered = filtered[
                    filtered[col].isna()
                    | filtered[col].astype(str).isin(selected_values)
                ]
            else:
                filtered = filtered.iloc[0:0]
            if len(selected_values) != len(options):
                active_filters[col] = selected_values

    return filtered, active_filters


def selected_data_summary(
    row: pd.Series, file_records: list[dict], selected_sample_ids: set[str]
) -> pd.DataFrame:
    rows = []
    selected_count = len(selected_sample_ids)
    for record in file_records:
        path = dataset_file(row, record["role"])
        if not path or not path.exists():
            continue
        try:
            table = read_dataset_table(path)
        except Exception:
            continue
        if "sample_id" in table.columns:
            available = set(table["sample_id"].astype(str)) & selected_sample_ids
            rows.append(
                {
                    "Data layer": record["category"],
                    "File role": record["label"],
                    "Selected samples available": f"{len(available):,} / {selected_count:,}",
                    "Features / attributes": max(table.shape[1] - 1, 0),
                    "File": record["filename"],
                }
            )
        else:
            rows.append(
                {
                    "Data layer": record["category"],
                    "File role": record["label"],
                    "Selected samples available": "not sample-level",
                    "Features / attributes": table.shape[1],
                    "File": record["filename"],
                }
            )
    return pd.DataFrame(rows)


def sample_level_ids(row: pd.Series, role: str) -> set[str]:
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


def ordered_categories(file_records: list[dict]) -> list[str]:
    return [
        *CATEGORY_ORDER,
        *sorted(
            {
                record["category"]
                for record in file_records
                if record["category"] not in CATEGORY_ORDER
            }
        ),
    ]


def category_theme(category: str) -> dict[str, str]:
    themes = {
        "Metadata": {
            "base": "#3b82f6",
            "soft": "#eff6ff",
            "border": "#bfdbfe",
            "text": "#1e3a8a",
        },
        "Microbiome": {
            "base": "#059669",
            "soft": "#ecfdf5",
            "border": "#a7f3d0",
            "text": "#065f46",
        },
        "Metabolomics": {
            "base": "#7c3aed",
            "soft": "#f5f3ff",
            "border": "#ddd6fe",
            "text": "#5b21b6",
        },
        "Transcriptomics": {
            "base": "#4f46e5",
            "soft": "#eef2ff",
            "border": "#c7d2fe",
            "text": "#3730a3",
        },
        "Proteomics": {
            "base": "#0891b2",
            "soft": "#ecfeff",
            "border": "#a5f3fc",
            "text": "#155e75",
        },
        "Epigenomics": {
            "base": "#0d9488",
            "soft": "#f0fdfa",
            "border": "#99f6e4",
            "text": "#115e59",
        },
        "Drug response": {
            "base": "#ea580c",
            "soft": "#fff7ed",
            "border": "#fed7aa",
            "text": "#9a3412",
        },
        "Phenotype / immune": {
            "base": "#9333ea",
            "soft": "#faf5ff",
            "border": "#e9d5ff",
            "text": "#6b21a8",
        },
        "Spatial / imaging": {
            "base": "#0284c7",
            "soft": "#f0f9ff",
            "border": "#bae6fd",
            "text": "#075985",
        },
        "Mechanistic evidence": {
            "base": "#db2777",
            "soft": "#fdf2f8",
            "border": "#fbcfe8",
            "text": "#9d174d",
        },
        "In vivo templates": {
            "base": "#0f766e",
            "soft": "#f0fdfa",
            "border": "#99f6e4",
            "text": "#134e4a",
        },
        "Other files": {
            "base": "#64748b",
            "soft": "#f8fafc",
            "border": "#cbd5e1",
            "text": "#334155",
        },
    }
    return themes.get(category, themes["Other files"])


def build_dataset_schema_tree(dataset_name: str, file_records: list[dict]) -> str:
    category_cards = []
    for category in ordered_categories(file_records):
        category_records = [
            record for record in file_records if record["category"] == category
        ]
        if not category_records:
            continue

        theme = category_theme(category)
        file_cards = "\n".join(f"""
            <article class="file-card">
                <div class="file-title">{html.escape(record["label"])}</div>
                <div class="file-name">{html.escape(record["filename"])}</div>
                <div class="file-dim">{html.escape(record["dimensions"])}</div>
            </article>
            """ for record in category_records)
        category_cards.append(f"""
            <section
                class="category-card"
                style="--base:{theme['base']}; --soft:{theme['soft']}; --border:{theme['border']}; --theme-text:{theme['text']};"
            >
                <div class="category-header">
                    <div class="category-dot"></div>
                    <div>
                        <div class="category-title">{html.escape(category)}</div>
                        <div class="category-count">{len(category_records)} file{"s" if len(category_records) != 1 else ""}</div>
                    </div>
                </div>
                <div class="file-grid">
                    {file_cards}
                </div>
            </section>
            """)

    return f"""
    <!doctype html>
    <html>
    <head>
    <style>
        :root {{
            --page-bg: #f8fafc;
            --panel: #ffffff;
            --text: #0f172a;
            --muted: #64748b;
            --line: #cbd5e1;
            --root: #2563eb;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}

        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            background: transparent;
            color: var(--text);
        }}

        .schema-wrap {{
            padding: 12px;
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        }}

        .dataset-node {{
            width: min(520px, 100%);
            margin: 0 auto 20px auto;
            padding: 12px 16px;
            border: 1px solid #bfdbfe;
            border-left: 5px solid var(--root);
            border-radius: 15px;
            background: #eff6ff;
            box-shadow: 0 5px 16px rgba(37, 99, 235, 0.10);
            text-align: center;
            position: relative;
        }}

        .dataset-node::after {{
            content: "";
            position: absolute;
            left: 50%;
            bottom: -20px;
            width: 2px;
            height: 20px;
            background: var(--line);
        }}

        .dataset-kicker {{
            color: var(--root);
            font-size: 10px;
            font-weight: 850;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            margin-bottom: 4px;
        }}

        .dataset-title {{
            color: #1e3a8a;
            font-size: 15px;
            font-weight: 850;
            line-height: 1.25;
        }}

        .category-grid {{
            position: relative;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(245px, 1fr));
            gap: 14px;
            padding-top: 18px;
        }}

        .category-grid::before {{
            content: "";
            position: absolute;
            top: 0;
            left: 8%;
            right: 8%;
            height: 2px;
            background: linear-gradient(90deg, transparent, var(--line), transparent);
        }}

        .category-card {{
            position: relative;
            padding: 11px;
            border: 1px solid var(--border);
            border-top: 4px solid var(--base);
            border-radius: 16px;
            background: var(--soft);
            box-shadow: 0 5px 16px rgba(15, 23, 42, 0.055);
        }}

        .category-card::before {{
            content: "";
            position: absolute;
            left: 50%;
            top: -18px;
            width: 2px;
            height: 18px;
            background: var(--line);
        }}

        .category-header {{
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 9px;
        }}

        .category-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: var(--base);
            box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.75);
            flex: 0 0 auto;
        }}

        .category-title {{
            color: var(--theme-text);
            font-size: 14px;
            font-weight: 850;
            line-height: 1.15;
        }}

        .category-count {{
            color: var(--muted);
            font-size: 11px;
            font-weight: 700;
            margin-top: 2px;
        }}

        .file-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
            gap: 8px;
        }}

        .file-card {{
            min-height: 88px;
            padding: 9px 10px;
            border: 1px solid rgba(148, 163, 184, 0.32);
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.88);
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.045);
        }}

        .file-title {{
            color: var(--text);
            font-size: 12.5px;
            font-weight: 850;
            line-height: 1.2;
            margin-bottom: 4px;
        }}

        .file-name {{
            color: var(--muted);
            font-size: 10.5px;
            line-height: 1.2;
            overflow-wrap: anywhere;
            margin-bottom: 7px;
        }}

        .file-dim {{
            display: inline-block;
            padding: 3px 7px;
            border: 1px solid var(--border);
            border-radius: 999px;
            background: #ffffff;
            color: var(--theme-text);
            font-size: 10.8px;
            font-weight: 800;
            line-height: 1.2;
        }}

        @media (max-width: 760px) {{
            .schema-wrap {{
                padding: 10px;
            }}
            .category-grid {{
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            }}
            .file-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
    </head>
    <body>
        <div class="schema-wrap" aria-label="Dataset schema">
            <header class="dataset-node">
                <div class="dataset-kicker">Selected dataset</div>
                <div class="dataset-title">{html.escape(dataset_name)}</div>
            </header>
            <main class="category-grid">
                {''.join(category_cards)}
            </main>
        </div>
    </body>
    </html>
    """


def schema_tree_height(file_records: list[dict]) -> int:
    categories = [
        category
        for category in ordered_categories(file_records)
        if any(record["category"] == category for record in file_records)
    ]
    max_files_per_category = max(
        (
            len([record for record in file_records if record["category"] == category])
            for category in categories
        ),
        default=1,
    )
    category_rows = max(1, (len(categories) + 2) // 3)
    file_rows = max(1, (max_files_per_category + 1) // 2)
    return min(720, max(330, 145 + category_rows * (135 + file_rows * 36)))


def render_dataset_structure(dataset_name: str, file_records: list[dict]) -> None:
    components.html(
        build_dataset_schema_tree(dataset_name, file_records),
        height=schema_tree_height(file_records),
        scrolling=True,
    )


catalogue = discover_datasets()
temporary = st.session_state.get("temporary_datasets", [])

if temporary:
    temporary_catalogue = pd.DataFrame(temporary)
    catalogue = pd.concat(
        [catalogue, temporary_catalogue],
        ignore_index=True,
        sort=False,
    )

st.subheader("Choose a dataset")

projects = ["All", *sorted(catalogue.project_id.unique())]
c1, c2 = st.columns(2)
project = c1.selectbox(
    "Project",
    projects,
    help=(
        "Choose All to view every consortium project, or select one project "
        "to narrow the dataset catalogue."
    ),
)

if project == "All":
    filtered = catalogue.copy()
else:
    filtered = catalogue[catalogue.project_id == project].copy()

if filtered.empty:
    st.info("No datasets are available for the selected project.")
    st.stop()

dataset_lookup = filtered.set_index("dataset_id")

dataset_id = c2.selectbox(
    "Dataset",
    filtered.dataset_id,
    format_func=lambda dataset_id: dataset_lookup.loc[dataset_id, "dataset_name"],
    help=(
        "Choose a dataset to inspect its description, producing group, "
        "available omics, files, dimensions, and preview table."
    ),
)

row = dataset_lookup.loc[dataset_id]

if row.get("is_temporary", False):
    st.info(
        "**Temporary uploaded dataset**  \n" "Available only in this browser session."
    )

file_records = dataset_file_records(row)
analysis_metadata = safe_analysis_metadata(row)
summary = sample_summary(row)
sampling_stages = (
    analysis_metadata["sampling_stage"].dropna().nunique()
    if "sampling_stage" in analysis_metadata
    else None
)

st.markdown(f"### {row.dataset_name}")
st.caption(
    f"{row.project_id}" + (f" · {row.producing_group}" if row.producing_group else "")
)

metric_cols = st.columns(5)
metric_cols[0].metric("Biological samples", summary["samples"])
metric_cols[1].metric("Patients / donors", summary["patients"])
metric_cols[2].metric("Data types", len(row.omics))
metric_cols[3].metric("Files", len(row.files))
metric_cols[4].metric(
    "Sampling stages",
    f"{sampling_stages:,}" if sampling_stages else "—",
)

if row.get("sample_type"):
    st.caption("Biological material: " + " · ".join(row.sample_type))
if row.omics:
    st.caption("Available data types: " + " · ".join(row.omics))

with st.expander("About this dataset", expanded=False):
    st.info(str(row.description))
    st.markdown("**Example questions**")
    for question in dynamic_questions(row):
        st.markdown(f"- {question}")
    st.caption(
        "This is a minimal demonstration dataset and may not contain every data type "
        "planned by the project."
    )

st.subheader("Dataset structure")
st.caption(
    "Files are grouped by data type. Dimensions describe the most likely unit "
    "of observation for each file, rather than treating every row as a biological sample."
)
render_dataset_structure(row.dataset_name, file_records)

with st.expander("Common identifiers", expanded=False):
    identifiers = identifier_table(row)
    if identifiers.empty:
        st.write("Common identifier: Not determined from the available example files.")
    else:
        st.dataframe(identifiers, width="stretch", hide_index=True)

st.subheader("Available analyses")
analyses = available_analyses(row)
if analyses:
    analysis_cols = st.columns(3)
    for idx, item in enumerate(analyses):
        with analysis_cols[idx % 3].container(border=True):
            st.caption(item["Category"])
            st.markdown(f"**{item['Analysis']}**")
            st.write(item["Methods"])
            st.caption(f"Output: {item['Outputs']}")
else:
    st.info("No analysis template is currently mapped to this file combination.")

st.subheader("Explore this dataset")
st.markdown("**1. Inspect files**")
role_options = [record["role"] for record in file_records]
if not role_options:
    st.warning("No files are registered for this dataset.")
    st.stop()

role_lookup = {record["role"]: record for record in file_records}
role = st.selectbox(
    "Select a file to inspect",
    role_options,
    format_func=lambda role: (
        f"{role_lookup[role]['category']} · {role_lookup[role]['label']}"
    ),
    help=("Choose one file from the dataset structure above to preview and download."),
)

path = dataset_file(row, role)

if path and path.exists():
    full_data = read_dataset_table(path)
    selected_record = role_lookup[role]
    context_cols = st.columns(3)
    context_cols[0].metric("Role", selected_record["label"])
    context_cols[1].metric("File", selected_record["filename"])
    context_cols[2].metric("Dimensions", selected_record["dimensions"])

    st.caption("Preview limited to 20 rows.")

    st.dataframe(
        full_data.head(20),
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        label="Download full selected table",
        data=dataframe_csv(full_data),
        file_name=export_filename(
            dataset_id,
            f"data_explorer_{role}",
            "full",
            "csv",
        ),
        mime="text/csv",
    )

else:
    st.warning("The selected file is listed in metadata but is unavailable.")

st.markdown("**2. Metadata summary**")
if analysis_metadata.empty:
    st.info("No sample-level metadata file is available for this dataset.")
else:
    st.caption(
        "Attribute levels and ranges are calculated from sample-level metadata, "
        "with safely linkable clinical metadata added when available."
    )
    st.dataframe(
        summarize_metadata_attributes(analysis_metadata),
        width="stretch",
        hide_index=True,
    )

st.markdown("**3. Filter samples for analysis**")
if analysis_metadata.empty or "sample_id" not in analysis_metadata:
    filtered_metadata = analysis_metadata
    selected_sample_ids = set()
    active_filters = {}
    st.info("Sample filtering requires a sample-level metadata table with `sample_id`.")
else:
    eligible_columns = eligible_filter_columns(analysis_metadata)
    filter_fields_key = f"filter_fields_{dataset_id}"
    reset_col, _ = st.columns([1, 5])
    if reset_col.button("Reset filters", key=f"reset_filters_{dataset_id}"):
        st.session_state[filter_fields_key] = []

    selected_filter_columns = st.multiselect(
        "Metadata fields",
        eligible_columns,
        key=filter_fields_key,
        help=(
            "Select metadata fields to build an analysis cohort. Filters are combined "
            "with AND across fields and OR within categorical field values."
        ),
    )
    filtered_metadata, active_filters = apply_sample_filters(
        analysis_metadata,
        selected_filter_columns,
        f"sample_filter_{dataset_id}",
    )
    selected_sample_ids = set(filtered_metadata["sample_id"].astype(str))

    st.info(
        f"Selected cohort: {len(selected_sample_ids):,} of "
        f"{analysis_metadata['sample_id'].nunique():,} biological samples."
    )

st.session_state["selected_project_id"] = row.project_id
st.session_state["selected_dataset_id"] = dataset_id
st.session_state["selected_sample_ids"] = sorted(selected_sample_ids)
st.session_state["active_sample_filters"] = active_filters

st.markdown("**4. Data selected for analysis**")
if selected_sample_ids:
    st.dataframe(
        selected_data_summary(row, file_records, selected_sample_ids),
        width="stretch",
        hide_index=True,
    )

    sample_level_layers = {}
    for file_role in row.files:
        ids = sample_level_ids(row, file_role)
        if ids:
            sample_level_layers[role_label(file_role)] = ids & selected_sample_ids
    if len(sample_level_layers) >= 2:
        shared_ids = set.intersection(*sample_level_layers.values())
        st.caption(
            f"{len(shared_ids):,} selected samples are shared across all "
            f"{len(sample_level_layers)} sample-level files."
        )
else:
    st.info("No samples are currently selected for analysis.")

with st.expander("References & visual resources", expanded=False):
    st.write(
        "The Data Explorer schema view is generated dynamically from repository "
        "dataset metadata and rendered with app-local HTML/CSS."
    )
    st.write(
        "No third-party static visual assets are used in this Data Explorer "
        "visualization."
    )
