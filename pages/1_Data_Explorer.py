from pathlib import Path
import pandas as pd
import streamlit as st
from src.components.analysis_tree import (
    analysis_items_from_roles,
    render_available_analyses,
)
from src.components.data_ready import (
    analysis_intersection_messages,
    build_data_ready_rows,
    render_data_ready_table,
)
from src.components.dataset_structure import (
    render_dataset_structure as shared_render_dataset_structure,
)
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
    return analysis_items_from_roles(set(row.files))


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
                    "Samples available": f"{len(available):,} / {selected_count:,}",
                    "Features / attributes": max(table.shape[1] - 1, 0),
                    "File": record["filename"],
                }
            )
        else:
            rows.append(
                {
                    "Data layer": record["category"],
                    "File role": record["label"],
                    "Samples available": "Reference table",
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


def render_file_preview_tab(
    role: str,
    filename: str,
    dimensions: str,
    data: pd.DataFrame,
    dataset_id: str,
) -> None:
    detection = detect_table_structure(role, data)

    st.markdown(f"`{filename}` · {data.shape[0]:,} rows × {data.shape[1]:,} columns")

    if detection.get("identifier"):
        st.caption(f"Identifier: {detection['identifier']}")

    with st.expander("Preview first 10 rows"):
        st.dataframe(
            data.head(10),
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            label="Download full selected table",
            data=dataframe_csv(data),
            file_name=export_filename(
                dataset_id,
                f"data_explorer_{role}",
                "full",
                "csv",
            ),
            mime="text/csv",
            key=f"download_{dataset_id}_{role}",
        )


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

st.subheader("Explore this dataset")
role_options = [record["role"] for record in file_records]
if not role_options:
    st.warning("No files are registered for this dataset.")
    st.stop()

role_lookup = {record["role"]: record for record in file_records}
tabs = st.tabs([role_lookup[role]["label"] for role in role_options])
for tab, role in zip(tabs, role_options):
    with tab:
        path = dataset_file(row, role)
        if path and path.exists():
            full_data = read_dataset_table(path)
            selected_record = role_lookup[role]
            render_file_preview_tab(
                role,
                selected_record["filename"],
                selected_record["dimensions"],
                full_data,
                dataset_id,
            )
        else:
            st.warning("The selected file is listed in metadata but is unavailable.")

with st.expander("Common identifiers", expanded=False):
    identifiers = identifier_table(row)
    if identifiers.empty:
        st.write("Common identifier: Not determined from the available example files.")
    else:
        st.dataframe(identifiers, width="stretch", hide_index=True)

st.subheader("Metadata summary")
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

st.subheader("Filter samples for analysis")
if analysis_metadata.empty or "sample_id" not in analysis_metadata:
    selected_sample_ids = set()
    active_filters = {}
    st.info("Sample filtering requires sample-level metadata with `sample_id`.")

else:
    eligible_columns = eligible_filter_columns(analysis_metadata)

    if "analysis_filter_rows" not in st.session_state:
        st.session_state["analysis_filter_rows"] = [0]

    active_filters = {}

    for filter_id in st.session_state["analysis_filter_rows"]:
        c1, c2, c3 = st.columns([2, 5, 0.6])

        with c1:
            column = st.selectbox(
                "Metadata field",
                ["— Select —", *eligible_columns],
                key=f"analysis_filter_column_{filter_id}",
                label_visibility="collapsed",
            )

        with c2:
            if column != "— Select —":
                series = analysis_metadata[column]

                if pd.api.types.is_numeric_dtype(series):
                    min_value = float(series.min())
                    max_value = float(series.max())

                    value = st.slider(
                        column,
                        min_value=min_value,
                        max_value=max_value,
                        value=(min_value, max_value),
                        key=f"analysis_filter_value_{filter_id}",
                        label_visibility="collapsed",
                    )

                    active_filters[column] = value

                else:
                    options = sorted(series.dropna().astype(str).unique())

                    value = st.multiselect(
                        column,
                        options,
                        default=options,
                        key=f"analysis_filter_value_{filter_id}",
                        label_visibility="collapsed",
                    )

                    active_filters[column] = value

        with c3:
            if st.button(
                "＋",
                key=f"add_analysis_filter_{filter_id}",
                help="Add another metadata filter",
            ):
                next_id = max(st.session_state["analysis_filter_rows"]) + 1
                st.session_state["analysis_filter_rows"].append(next_id)
                st.rerun()

    filtered_metadata = analysis_metadata.copy()
    for column, value in active_filters.items():

        if pd.api.types.is_numeric_dtype(analysis_metadata[column]):
            low, high = value
            filtered_metadata = filtered_metadata[
                filtered_metadata[column].between(low, high)
            ]

        else:
            filtered_metadata = filtered_metadata[
                filtered_metadata[column].astype(str).isin(value)
            ]

    selected_sample_ids = set(filtered_metadata["sample_id"].astype(str))

    if st.button("Reset filters", key="reset_analysis_filters"):
        for key in list(st.session_state.keys()):
            if key.startswith("analysis_filter_column_") or key.startswith(
                "analysis_filter_value_"
            ):
                del st.session_state[key]

        st.session_state["analysis_filter_rows"] = [0]
        st.rerun()


st.session_state["selected_project_id"] = row.project_id
st.session_state["selected_dataset_id"] = dataset_id
st.session_state["selected_sample_ids"] = sorted(selected_sample_ids)
st.session_state["active_sample_filters"] = active_filters

st.subheader("Data ready for analysis")
if selected_sample_ids:
    st.markdown(f"Selected cohort: **{len(selected_sample_ids):,} samples**")

    data_ready_tables = {}

    def load_data_ready_table(file_role: str) -> pd.DataFrame | None:
        if file_role not in data_ready_tables:
            path = dataset_file(row, file_role)
            data_ready_tables[file_role] = (
                read_dataset_table(path) if path and path.exists() else None
            )
        return data_ready_tables[file_role]

    data_ready_rows = build_data_ready_rows(
        records=file_records,
        selected_sample_ids=selected_sample_ids,
        table_loader=load_data_ready_table,
    )
    render_data_ready_table(data_ready_rows)

    for message in analysis_intersection_messages(
        {role: table for role, table in data_ready_tables.items() if table is not None},
        selected_sample_ids,
    ):
        st.caption(message)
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
