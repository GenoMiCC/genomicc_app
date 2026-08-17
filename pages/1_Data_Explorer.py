from pathlib import Path
import html
import re
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from src.data.discovery import dataset_file, discover_datasets
from src.data.example_dataset_descriptions import get_example_dataset_about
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


def about_bullets(text: str) -> list[str]:
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=\.)\s+", str(text).strip())
        if sentence.strip()
    ]


@st.cache_data
def summarize_metadata_levels(df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for col in df.columns:
        vc = df[col].dropna().astype(str).value_counts()
        out.append(
            {
                "ATTRIBUTES": col,
                "LEVELS": list(vc.index),
                "COUNTS": list(vc.values),
            }
        )
    return pd.DataFrame(out)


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
    patients = (
        f"{sample_metadata['pat_id'].dropna().nunique():,}"
        if "pat_id" in sample_metadata
        else "—"
    )
    return {"samples": samples, "patients": patients}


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

# -----------------------------
# Filters
# -----------------------------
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
    filtered = catalogue
else:
    filtered = catalogue[catalogue.project_id == project]

omics_values = sorted({omic for values in filtered.omics for omic in values})
omics = c2.selectbox(
    "Omics type",
    ["All", *omics_values],
    help=(
        "Choose All to view every data type, or select a specific omics type "
        "to show only datasets that include it. For example, selecting "
        "metabolomics shows datasets with metabolomics data."
    ),
)

if omics != "All":
    filtered = filtered[filtered.omics.apply(lambda values: omics in values)]

if filtered.empty:
    st.info("No datasets match these filters.")
    st.stop()

# -----------------------------
# Dataset selection
# -----------------------------
dataset_lookup = filtered.set_index("dataset_id")

dataset_id = st.selectbox(
    "Dataset",
    filtered.dataset_id,
    format_func=lambda dataset_id: dataset_lookup.loc[dataset_id, "dataset_name"],
    help=(
        "Choose a dataset to inspect its description, producing group, "
        "available omics, files, dimensions, and preview table."
    ),
)

row = dataset_lookup.loc[dataset_id]

# -----------------------------
# Dataset status notes
# -----------------------------
if row.get("is_temporary", False):
    st.info(
        "**Temporary uploaded dataset**  \n" "Available only in this browser session."
    )

file_records = dataset_file_records(row)
summary = sample_summary(row)

# -----------------------------
# Example dataset context
# -----------------------------
about_dataset = get_example_dataset_about(dataset_id)

st.markdown(f"### {row.dataset_name}")

if about_dataset:
    with st.container(border=True):
        st.markdown("**About this dataset**")
        st.markdown(f"**Description:** {row.description}")
        for bullet in about_bullets(str(about_dataset["about"])):
            st.markdown(f"- {bullet}")
        st.markdown(f"**Common identifier:** {about_dataset['common_identifier']}")
        st.markdown(f"**Producing group:** {row.producing_group}")
        st.markdown(f"**Available omics:** {', '.join(row.omics)}")
else:
    st.markdown(f"""
**Description:** {row.description}

**Producing group:** {row.producing_group}

**Available omics:** {", ".join(row.omics)}
""")

# -----------------------------
# Compact dataset summary
# -----------------------------
st.subheader("Dataset summary")
metric_cols = st.columns(4)
metric_cols[0].metric("Biological samples", summary["samples"])
metric_cols[1].metric("Patients", summary["patients"])
metric_cols[2].metric("Data types", len(row.omics))
metric_cols[3].metric("Files", len(row.files))

if row.get("sample_type"):
    st.caption("Biological material: " + " · ".join(row.sample_type))

# -----------------------------
# Dataset structure
# -----------------------------
st.subheader("Dataset structure")
st.caption(
    "Files are grouped by data type. Dimensions describe the most likely unit "
    "of observation for each file, rather than treating every row as a biological sample."
)
render_dataset_structure(row.dataset_name, file_records)

# -----------------------------
# File preview
# -----------------------------
st.subheader("File preview")
role_options = [record["role"] for record in file_records]
role_lookup = {record["role"]: record for record in file_records}
role = st.selectbox(
    "Preview file role",
    role_options,
    format_func=lambda role: (
        f"{role_lookup[role]['category']} · {role_lookup[role]['label']} ({role})"
    ),
    help=("Choose one file from the dataset structure above to preview and download."),
)

path = dataset_file(row, role)

if path and path.exists():
    full_data = read_dataset_table(path)
    data = full_data.head(30)

    st.caption("Preview limited to 30 rows.")

    st.dataframe(
        data,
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

    if role in {"sample_metadata", "clinical_metadata"}:
        st.subheader("Metadata attribute levels")
        st.caption(
            "Levels and counts are calculated from the full selected metadata table."
        )
        st.dataframe(
            summarize_metadata_levels(full_data),
            width="stretch",
            hide_index=True,
        )

else:
    st.warning("The selected file is listed in metadata but is unavailable.")
