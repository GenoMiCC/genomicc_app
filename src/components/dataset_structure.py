"""Shared dataset-structure role metadata and HTML renderer."""

from __future__ import annotations

import html
import pandas as pd
import streamlit.components.v1 as components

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

DATASET_SCROLL_GROUP_THRESHOLD = 7
DATASET_SCROLL_LEAF_THRESHOLD = 18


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

    if role == "microbe_metabolite":
        metabolites = data["metabolite"].nunique() if "metabolite" in data else rows
        strains = (
            data["species_or_strain"].nunique()
            if "species_or_strain" in data
            else rows
        )
        return f"{strains:,} strains × {metabolites:,} metabolites"

    if role == "strain_metadata":
        return f"{rows:,} strains × {attributes:,} attributes"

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
        }.get(role, "features")
        return f"{samples:,} samples × {attributes:,} {feature_label}"

    return f"{rows:,} rows × {columns:,} columns"


def structure_dimension_text(role: str, data: pd.DataFrame) -> str:
    """Return compact dimensions for the schema view without losing context."""
    rows, columns = data.shape
    attributes = max(columns - 1, 0)

    if role in {"sample_metadata", "clinical_metadata"} and "sample_id" in data:
        return f"{data['sample_id'].nunique():,} × {attributes:,}"
    if role == "taxonomy":
        return f"{rows:,} × {attributes:,} taxonomy fields"
    if role == "metabolite_annotations":
        return f"{rows:,} × {attributes:,} annotation fields"
    if role == "microbe_metabolite":
        metabolites = data["metabolite"].nunique() if "metabolite" in data else rows
        strains = (
            data["species_or_strain"].nunique()
            if "species_or_strain" in data
            else rows
        )
        return f"{strains:,} strains × {metabolites:,} metabolites"
    if role == "strain_metadata":
        return f"{rows:,} × {attributes:,} strain fields"
    if role == "drug_metadata":
        return f"{rows:,} × {attributes:,} drug attributes"
    if "sample_id" in data:
        return f"{data['sample_id'].nunique():,} × {attributes:,}"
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


def _ordered_categories(file_records: list[dict]) -> list[str]:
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


def _category_theme(category: str) -> dict[str, str]:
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
        "Microbe-metabolite": {
            "base": "#c2410c",
            "soft": "#fff7ed",
            "border": "#fed7aa",
            "text": "#7c2d12",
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


def _category_count(file_records: list[dict]) -> int:
    return len(
        [
            category
            for category in _ordered_categories(file_records)
            if any(record["category"] == category for record in file_records)
        ]
    )


def _canvas_width(file_records: list[dict], display_mode: str) -> int:
    categories = max(1, _category_count(file_records))
    leaf_count = len(file_records)
    if categories <= DATASET_SCROLL_GROUP_THRESHOLD and leaf_count <= DATASET_SCROLL_LEAF_THRESHOLD:
        return 0
    return 260 + categories * 245


def _schema_html(
    dataset_name: str, file_records: list[dict], display_mode: str = "embedded"
) -> str:
    category_cards = []
    for category in _ordered_categories(file_records):
        category_records = [
            record for record in file_records if record["category"] == category
        ]
        if not category_records:
            continue
        theme = _category_theme(category)
        file_cards = "\n".join(f"""
            <article class="file-card">
                <div class="file-title">{html.escape(record["label"])}</div>
                <div class="file-name">{html.escape(record["filename"])}</div>
                <div class="file-dim">{html.escape(record["dimensions"])}</div>
            </article>
            """ for record in category_records)
        category_cards.append(f"""
            <section class="category-card"
                style="--base:{theme['base']}; --soft:{theme['soft']}; --border:{theme['border']}; --theme-text:{theme['text']};">
                <div class="category-header">
                    <div class="category-dot"></div>
                    <div>
                        <div class="category-title">{html.escape(category)}</div>
                        <div class="category-count">{len(category_records)} file{"s" if len(category_records) != 1 else ""}</div>
                    </div>
                </div>
                <div class="file-grid">{file_cards}</div>
            </section>
            """)

    category_count = max(1, _category_count(file_records))
    canvas_width = _canvas_width(file_records, display_mode)
    scrollable = canvas_width > 0

    return f"""
    <!doctype html>
    <html>
    <head>
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            background: transparent;
            color: #0f172a;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        .tree-wrapper {{
            width: 100%;
            overflow-x: auto;
            overflow-y: visible;
            padding-bottom: 4px;
        }}
        .tree-canvas {{
            width: 100%;
            {'min-width: ' + str(canvas_width) + 'px;' if scrollable else ''}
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
            border-left: 5px solid #2563eb;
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
            background: #cbd5e1;
        }}
        .dataset-kicker {{
            color: #2563eb;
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
            grid-template-columns: repeat({category_count}, minmax(0, 1fr));
            gap: 8px;
            padding-top: 18px;
            align-items: start;
        }}
        .category-grid::before {{
            content: "";
            position: absolute;
            top: 0;
            left: 8%;
            right: 8%;
            height: 2px;
            background: linear-gradient(90deg, transparent, #cbd5e1, transparent);
        }}
        .category-card {{
            position: relative;
            padding: 8px;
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
            background: #cbd5e1;
        }}
        .category-header {{
            display: flex;
            align-items: center;
            gap: 6px;
            margin-bottom: 6px;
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
            font-size: 12px;
            font-weight: 850;
            line-height: 1.15;
        }}
        .category-count {{
            color: #64748b;
            font-size: 10px;
            font-weight: 700;
            margin-top: 2px;
        }}
        .file-grid {{
            display: grid;
            grid-template-columns: 1fr;
            gap: 6px;
        }}
        .file-card {{
            min-height: 0;
            padding: 7px 8px;
            border: 1px solid rgba(148, 163, 184, 0.32);
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.88);
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.045);
        }}
        .file-title {{
            color: #0f172a;
            font-size: 11.5px;
            font-weight: 850;
            line-height: 1.2;
            margin-bottom: 2px;
        }}
        .file-name {{
            color: #64748b;
            font-size: 10.5px;
            line-height: 1.2;
            overflow-wrap: anywhere;
            margin-bottom: 5px;
        }}
        .file-dim {{
            display: inline-block;
            padding: 3px 7px;
            border: 1px solid var(--border);
            border-radius: 999px;
            background: #ffffff;
            color: var(--theme-text);
            font-size: 10px;
            font-weight: 800;
            line-height: 1.2;
        }}
    </style>
    </head>
    <body>
        <div class="tree-wrapper {html.escape(display_mode)}">
            <div class="tree-canvas">
                <div class="schema-wrap" aria-label="Dataset schema">
                    <header class="dataset-node">
                        <div class="dataset-kicker">Selected dataset</div>
                        <div class="dataset-title">{html.escape(dataset_name)}</div>
                    </header>
                    <main class="category-grid">{''.join(category_cards)}</main>
                </div>
            </div>
        </div>
    </body>
    </html>
    """


def structure_height(file_records: list[dict], display_mode: str = "embedded") -> int:
    categories = [
        category
        for category in _ordered_categories(file_records)
        if any(record["category"] == category for record in file_records)
    ]
    max_files_per_category = max(
        (
            len([record for record in file_records if record["category"] == category])
            for category in categories
        ),
        default=1,
    )
    # File cards are stacked within each data-type branch. Keep generous
    # vertical headroom for wrapped filenames and the dimensions badge so the
    # iframe never clips the tallest branch.
    base_height = 190
    file_card_height = 75
    return max(280, base_height + (max_files_per_category * file_card_height))


def render_dataset_structure(
    dataset_name: str,
    file_records: list[dict],
    display_mode: str = "embedded",
) -> None:
    components.html(
        _schema_html(dataset_name, file_records, display_mode),
        height=structure_height(file_records, display_mode),
        scrolling=False,
    )
