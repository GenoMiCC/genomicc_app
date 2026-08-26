from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from src.components.analysis_tree import (
    analysis_items_from_roles,
    render_available_analyses,
)
from src.components.dataset_structure import (
    render_dataset_structure as shared_render_dataset_structure,
)
from src.data.discovery import dataset_file, discover_datasets
from src.visualization.longitudinal_plots import (
    MISSING_LABEL,
    categorical_metadata_columns,
    display_label,
    numeric_metadata_columns,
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
    return analysis_items_from_roles(set(row.files))


def sample_level_ids(row: pd.Series, role: str = "sample_metadata") -> set[str]:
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


TECHNICAL_METADATA_FIELDS = {
    "patient_id",
    "sample_id",
    "stool_sample_id",
    "donor_id",
    "pair_id",
    "experiment_id",
    "project_id",
    "dataset_id",
    "feature_id",
    "filename",
    "file_name",
    "file_path",
    "path",
    "uuid",
    "hash",
    "index",
    "url",
}


def metadata_role_tables(row: pd.Series) -> list[tuple[str, str, pd.DataFrame]]:
    tables = []
    for role, label in [
        ("clinical_metadata", "Clinical metadata"),
        ("sample_metadata", "Sample metadata"),
    ]:
        path = dataset_file(row, role)
        if not path or not path.exists():
            continue
        try:
            tables.append((role, label, read_dataset_table(path)))
        except Exception:
            continue
    return tables


def useful_metadata_columns(metadata: pd.DataFrame) -> list[str]:
    useful = []
    for column in metadata.columns:
        normalized = normalize_column_name(column)
        if (
            normalized in TECHNICAL_METADATA_FIELDS
            or normalized.endswith("_id")
            or normalized.endswith("_unit")
        ):
            continue

        series = metadata[column]
        non_missing = series.dropna()
        if non_missing.empty:
            continue

        if non_missing.nunique() <= 1:
            continue

        if pd.api.types.is_numeric_dtype(non_missing):
            useful.append(column)
            continue

        if non_missing.nunique() <= 30:
            useful.append(column)
    return useful


def format_metadata_number(value) -> str:
    if pd.isna(value):
        return "NA"

    number = float(value)
    if number.is_integer():
        return f"{number:.0f}"
    return f"{number:.2f}".rstrip("0").rstrip(".")


def format_metadata_percent(value) -> str:
    if pd.isna(value):
        return "NA"

    percent = float(value) * 100
    return f"{percent:.2f}".rstrip("0").rstrip(".") + "%"


def format_metadata_unit(unit: str | None) -> str | None:
    if not unit:
        return None
    return str(unit).strip().replace("*", "·") or None


def metadata_column_unit(metadata: pd.DataFrame, column: str) -> str | None:
    unit_column = f"{column}_unit"
    if unit_column not in metadata:
        normalized_unit_column = f"{normalize_column_name(column)}_unit"
        unit_column = next(
            (
                candidate
                for candidate in metadata.columns
                if normalize_column_name(candidate) == normalized_unit_column
            ),
            None,
        )
        if unit_column is None:
            return None

    units = metadata[unit_column].dropna().astype(str).str.strip()
    units = units[units != ""].unique()
    if len(units) != 1:
        return None

    return format_metadata_unit(units[0])


def metadata_display_label(
    column: str, metadata: pd.DataFrame | None = None, unit: str | None = None
) -> str:
    label = display_label(column)
    if unit is None and metadata is not None:
        unit = metadata_column_unit(metadata, column)
    return f"{label} ({unit})" if unit else label


def categorical_chart(metadata: pd.DataFrame, column: str):
    label = metadata_display_label(column, metadata)
    values = (
        metadata[column]
        .where(metadata[column].notna(), MISSING_LABEL)
        .astype(str)
        .replace({"": MISSING_LABEL, "nan": MISSING_LABEL, "NaT": MISSING_LABEL})
    )

    counts = (
        values.value_counts(dropna=False).rename_axis(column).reset_index(name="count")
    )

    n_categories = len(counts)
    counts["_percent_display"] = (
        counts["count"] / counts["count"].sum()
    ).map(format_metadata_percent)

    if n_categories <= 5:
        fig = px.pie(
            counts,
            values="count",
            names=column,
            hole=0.55,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig.update_traces(
            customdata=counts[["_percent_display"]],
            domain={"x": [0.12, 0.88], "y": [0.24, 0.96]},
            textposition="inside",
            text=counts["_percent_display"],
            textinfo="text",
            hovertemplate=(
                "%{label}<br>%{value:,} records<br>%{customdata[0]}<extra></extra>"
            ),
        )
        fig.update_layout(
            title={"text": label, "font": {"size": 14}},
            height=250,
            margin={"l": 4, "r": 4, "t": 42, "b": 70},
            legend={
                "orientation": "h",
                "x": 0.5,
                "xanchor": "center",
                "y": -0.04,
                "font": {"size": 10},
            },
            showlegend=True,
        )
    else:
        counts = counts.sort_values("count", ascending=True)
        fig = px.bar(
            counts,
            x="count",
            y=column,
            orientation="h",
            color=column,
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        fig.update_traces(
            hovertemplate="%{y}<br>%{x:,} records<extra></extra>",
        )
        fig.update_layout(
            title={"text": label, "font": {"size": 14}},
            height=max(250, 32 * n_categories + 80),
            margin={"l": 8, "r": 8, "t": 44, "b": 24},
            xaxis_title=None,
            yaxis_title=None,
            showlegend=False,
        )
        fig.update_xaxes(tickformat=",d")

    return fig


DISCRETE_NUMERIC_HINTS = (
    "count",
    "grade",
    "score",
    "stage",
    "type",
    "rank",
    "cycle",
    "replicate",
    "copies",
)

CONTINUOUS_NUMERIC_HINTS = (
    "age",
    "auc",
    "bmi",
    "body",
    "concentration",
    "dose",
    "height",
    "level",
    "measurement",
    "weight",
)


def discrete_numeric_category(column: str, values: pd.Series) -> bool:
    normalized = normalize_column_name(column)
    if any(hint in normalized for hint in CONTINUOUS_NUMERIC_HINTS):
        return False
    if not any(hint in normalized for hint in DISCRETE_NUMERIC_HINTS):
        return False
    if values.nunique() > 12:
        return False
    return values.astype(float).map(float.is_integer).all()


def numeric_chart(metadata: pd.DataFrame, column: str):
    values = pd.to_numeric(metadata[column], errors="coerce")
    valid = values.dropna()
    missing_count = int(values.isna().sum())
    if valid.empty:
        return None

    n_valid = len(valid)
    label = metadata_display_label(column, metadata)

    if discrete_numeric_category(column, valid):
        counts = (
            valid.value_counts()
            .sort_index()
            .rename_axis(column)
            .reset_index(name="count")
        )
        counts["_display_value"] = counts[column].map(format_metadata_number)
        fig = px.bar(
            counts,
            x=column,
            y="count",
            custom_data=["_display_value"],
        )
        fig.update_traces(
            hovertemplate=(
                f"{label}: %{{customdata[0]}}<br>"
                "Records: %{y:,}"
                "<extra></extra>"
            ),
        )
    elif n_valid <= 12:
        plot_data = pd.DataFrame({column: valid, "_row": ""})
        plot_data["_display_value"] = plot_data[column].map(format_metadata_number)
        fig = px.strip(
            plot_data,
            x=column,
            y="_row",
            custom_data=["_display_value"],
        )
        fig.update_traces(
            jitter=0.15,
            marker={"size": 8},
            hovertemplate=f"{label}: %{{customdata[0]}}<extra></extra>",
        )
        fig.update_yaxes(showticklabels=False, title=None)
    else:
        plot_data = pd.DataFrame({column: valid})
        plot_data["_display_value"] = plot_data[column].map(format_metadata_number)
        fig = px.box(
            plot_data,
            x=column,
            points="all",
            custom_data=["_display_value"],
        )
        fig.update_traces(
            jitter=0.25,
            pointpos=0,
            hovertemplate=f"{label}: %{{customdata[0]}}<extra></extra>",
        )

    title = label
    if missing_count:
        title += f"<br><sup>{missing_count:,} missing</sup>"

    fig.update_layout(
        title={"text": title, "font": {"size": 14}},
        height=230,
        margin={"l": 8, "r": 8, "t": 52, "b": 28},
        xaxis_title=None,
        yaxis_title=None,
        showlegend=False,
    )
    fig.update_xaxes(tickformat=".2~f")
    return fig


def render_metadata_visual_overview(row: pd.Series) -> None:
    tables = metadata_role_tables(row)
    if not tables:
        st.info("No clinical or sample metadata file is available for this dataset.")
        return

    for role, label, metadata in tables:
        useful_columns = useful_metadata_columns(metadata)
        if not useful_columns:
            continue

        subset = metadata[useful_columns]
        categorical_fields = categorical_metadata_columns(subset, max_unique=30)
        numeric_fields = numeric_metadata_columns(subset)
        fields = sorted(
            [*categorical_fields, *numeric_fields],
            key=lambda field: display_label(field).lower(),
        )
        if not fields:
            continue

        st.markdown(f"**{label}**")
        for offset in range(0, len(fields), 4):
            columns = st.columns(4)
            for container, field in zip(columns, fields[offset : offset + 4]):
                with container:
                    if field in categorical_fields:
                        fig = categorical_chart(metadata, field)
                    else:
                        fig = numeric_chart(metadata, field)

                    if fig is not None:
                        st.plotly_chart(
                            fig,
                            use_container_width=True,
                            key=f"metadata_overview_{role}_{field}",
                        )


def normalize_column_name(name: str) -> str:
    return (
        str(name).strip().lower().replace("-", "_").replace(" ", "_").replace(".", "_")
    )


def detect_table_structure(role: str, data: pd.DataFrame) -> dict:
    normalized_columns = {normalize_column_name(col): col for col in data.columns}
    sample_col = normalized_columns.get("sample_id")
    feature_col = normalized_columns.get("feature_id")
    numeric_cols = [
        col for col in data.columns if pd.api.types.is_numeric_dtype(data[col])
    ]

    if role in {"taxonomy", "metabolite_annotations", "drug_metadata"}:
        detected = "Annotation / lookup table"
    elif {"sample_id", "feature_id", "value"}.issubset(normalized_columns):
        detected = "Tidy sample-feature-value table"
    elif sample_col and numeric_cols:
        detected = "Wide abundance / feature matrix"
    elif sample_col:
        detected = "Sample-level metadata table"
    else:
        detected = "General processed table"

    identifiers = []
    if sample_col:
        identifiers.append(f"sample: `{sample_col}`")
    if feature_col:
        identifiers.append(f"feature: `{feature_col}`")

    return {
        "detected": detected,
        "identifier": (
            " · ".join(identifiers) if identifiers else "identifier not detected"
        ),
    }


catalogue = discover_datasets()
if "is_example" in catalogue:
    catalogue = catalogue[catalogue["is_example"].fillna(False)].copy()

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
shared_render_dataset_structure(row.dataset_name, file_records)

st.subheader("Available analyses")
analyses = available_analyses(row)
if analyses:
    render_available_analyses(analyses)
else:
    st.info("No analysis template is currently mapped to this file combination.")

st.subheader("Metadata overview")
render_metadata_visual_overview(row)

selected_sample_ids = sample_level_ids(row)
active_filters = {}


st.session_state["selected_project_id"] = row.project_id
st.session_state["selected_dataset_id"] = dataset_id
st.session_state["selected_sample_ids"] = sorted(selected_sample_ids)
st.session_state["active_sample_filters"] = active_filters
