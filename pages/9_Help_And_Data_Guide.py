from pathlib import Path

import pandas as pd
import streamlit as st

from src.data.discovery import dataset_file, discover_datasets
from src.services.exports import dataframe_csv, export_filename

st.title("Help & Data Guide")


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
                        f"{values.min().date().isoformat()} -> "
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
                    "Levels / range": f"{series.min():.3g} -> {series.max():.3g}",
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
            return f"{data['sample_id'].nunique():,} samples x {attributes:,} attributes"
        return f"{rows:,} records x {columns:,} attributes"
    if role == "taxonomy":
        return f"{rows:,} taxa x {attributes:,} attributes"
    if role == "metabolite_annotations":
        return f"{rows:,} metabolites x {attributes:,} attributes"
    if role == "microbe_metabolite":
        metabolites = data["metabolite"].nunique() if "metabolite" in data else rows
        strains = (
            data["species_or_strain"].nunique()
            if "species_or_strain" in data
            else rows
        )
        return f"{strains:,} strains x {metabolites:,} metabolites"
    if role == "strain_metadata":
        return f"{rows:,} strains x {attributes:,} attributes"
    if role == "drug_metadata":
        return f"{rows:,} drugs x {attributes:,} attributes"
    if role == "candidate_genes":
        return f"{rows:,} genes x {attributes:,} attributes"
    if "sample_id" in data:
        return f"{data['sample_id'].nunique():,} samples x {attributes:,} features"
    return f"{rows:,} rows x {columns:,} columns"


def dataset_file_records(row: pd.Series) -> list[dict]:
    records = []
    for role, filename in sorted(
        row.files.items(),
        key=lambda item: role_sort_key(item[0]),
    ):
        path = dataset_file(row, role)
        dimensions = "Unavailable"
        if path and path.exists():
            try:
                dimensions = table_dimension_text(role, read_dataset_table(path))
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
                    clinical[["sample_id", *add_cols]],
                    on="sample_id",
                    how="left",
                )
    return metadata


def identifier_table(row: pd.Series) -> pd.DataFrame:
    records = []
    roles = set(row.files)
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
                "Identifier": "`pat_id` / `patient_id`",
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
    if {"microbe_metabolite", "strain_metadata"} & roles:
        records.append(
            {
                "Identifier": "`connection_id`",
                "Purpose": "Connects canonical microbe-metabolite measurements with optional strain metadata.",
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
    data: pd.DataFrame,
    dataset_id: str,
) -> None:
    detection = detect_table_structure(role, data)
    st.markdown(f"`{filename}` · {data.shape[0]:,} rows x {data.shape[1]:,} columns")
    st.caption(f"Structure: {detection['detected']}")
    st.caption(f"Identifier: {detection['identifier']}")
    with st.expander("Preview first 10 rows"):
        st.dataframe(data.head(10), use_container_width=True, hide_index=True)
        st.download_button(
            label="Download full selected table",
            data=dataframe_csv(data),
            file_name=export_filename(
                dataset_id,
                f"data_guide_{role}",
                "full",
                "csv",
            ),
            mime="text/csv",
            key=f"download_help_{dataset_id}_{role}",
        )


st.subheader("Microbe-metabolite upload format")
st.write(
    "Microbe-metabolite experiments measure metabolite concentration or intensity "
    "across microbial strains or species. The Upload & Explore page accepts either "
    "long or wide measurement tables and stores both as the same canonical long table."
)
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Example long format**")
    st.dataframe(
        pd.DataFrame(
            {
                "metabolite": ["Acetate", "Acetate", "Butyrate"],
                "species": ["E. coli", "B. fragilis", "E. coli"],
                "replicate": ["Rep1", "Rep1", "Rep1"],
                "concentration_uM": [21.4, 8.7, 3.2],
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "In long format, each row represents one metabolite measurement for one "
        "strain/sample."
    )
with c2:
    st.markdown("**Example wide format**")
    st.dataframe(
        pd.DataFrame(
            {
                "species": ["E. coli", "B. fragilis", "A. muciniphila"],
                "replicate": ["Rep1", "Rep1", "Rep1"],
                "Acetate": [21.4, 8.7, 5.3],
                "Butyrate": [3.2, 10.6, 1.4],
                "Lactate": [12.8, 4.1, 7.2],
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "In wide format, metabolites are stored in separate columns. The app converts "
        "this internally to long format after the user confirms the mapping."
    )

st.markdown("**Canonical columns**")
st.dataframe(
    pd.DataFrame(
        {
            "Canonical field": [
                "metabolite",
                "measurement_value",
                "species_or_strain",
                "connection_id",
                "replicate",
                "sample_name",
            ],
            "Required": ["Yes", "Yes", "Yes", "Yes", "No", "No"],
        }
    ),
    use_container_width=True,
    hide_index=True,
)

with st.expander("Rule-based column suggestions", expanded=False):
    st.dataframe(
        pd.DataFrame(
            {
                "Semantic role": [
                    "Metabolite / compound",
                    "Metabolite measurement",
                    "Microbial abundance",
                    "Species / strain",
                    "Replicate",
                    "Sample / filename",
                    "Connection ID",
                ],
                "Candidate column-name keywords": [
                    "metabolite, compound, feature",
                    "concentration, intensity, value",
                    "abundance",
                    "species, strain, organism, taxon",
                    "rep, replicate",
                    "sample, filename, file",
                    "sample_id, index_column, index, id",
                ],
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.write(
        "Suggestions are based only on column names. They are never silently accepted; "
        "the user confirms or changes the mapping in Upload & Explore."
    )


catalogue = discover_datasets()
if "is_example" in catalogue:
    catalogue = catalogue[catalogue["is_example"].fillna(False)].copy()

st.subheader("Choose a dataset")
projects = ["All", *sorted(catalogue.project_id.unique())]
c1, c2 = st.columns(2)
project = c1.selectbox("Project", projects, key="help_project")
filtered = catalogue.copy() if project == "All" else catalogue[catalogue.project_id == project].copy()
if filtered.empty:
    st.info("No datasets are available for the selected project.")
    st.stop()

dataset_lookup = filtered.set_index("dataset_id")
dataset_id = c2.selectbox(
    "Dataset",
    filtered.dataset_id,
    format_func=lambda selected: dataset_lookup.loc[selected, "dataset_name"],
    key="help_dataset",
)
row = dataset_lookup.loc[dataset_id]
file_records = dataset_file_records(row)

st.markdown(f"### {row.dataset_name}")
st.caption(
    f"{row.project_id}" + (f" · {row.producing_group}" if row.producing_group else "")
)

st.subheader("Metadata fields and structure")
analysis_metadata = safe_analysis_metadata(row)
if analysis_metadata.empty:
    st.info("No sample-level metadata file is available for this dataset.")
else:
    st.dataframe(
        summarize_metadata_attributes(analysis_metadata),
        use_container_width=True,
        hide_index=True,
    )

with st.expander("Automatic metadata summary charts", expanded=False):
    st.write(
        "Upload & Explore renders compact metadata charts automatically: low-cardinality "
        "categorical fields use pie charts, categorical fields with more levels use bar "
        "charts, continuous numeric fields use distribution plots, date fields use "
        "count-over-time lines, and ID-like or extremely high-cardinality fields are "
        "skipped."
    )

st.subheader("Dataset contents & previews")
role_options = [record["role"] for record in file_records]
if not role_options:
    st.warning("No files are registered for this dataset.")
else:
    role_lookup = {record["role"]: record for record in file_records}
    overview = pd.DataFrame(file_records)[
        ["category", "label", "dimensions", "filename"]
    ]
    st.dataframe(overview, use_container_width=True, hide_index=True)
    tabs = st.tabs([role_lookup[role]["label"] for role in role_options])
    for tab, role in zip(tabs, role_options):
        with tab:
            path = dataset_file(row, role)
            if path and path.exists():
                render_file_preview_tab(
                    role,
                    role_lookup[role]["filename"],
                    read_dataset_table(path),
                    dataset_id,
                )
            else:
                st.warning("The selected file is listed in metadata but is unavailable.")

with st.expander("Common identifiers", expanded=False):
    identifiers = identifier_table(row)
    if identifiers.empty:
        st.write("Common identifier: Not determined from the available example files.")
    else:
        st.dataframe(identifiers, use_container_width=True, hide_index=True)

with st.expander("References & visual resources", expanded=False):
    st.write(
        "Dataset structure views are generated dynamically from repository dataset "
        "metadata and rendered with app-local HTML/CSS."
    )
    st.write("No third-party static visual assets are used in this data guide.")
