from __future__ import annotations

import uuid

import pandas as pd
import streamlit as st

from src.components.analysis_tree import (
    analysis_items_from_roles,
    render_available_analyses,
)
from src.components.dataset_structure import (
    records_from_tables,
    role_label,
    render_dataset_structure,
)
from src.components.metadata_summary import render_metadata_visual_summary
from src.data.ingestion import (
    canonicalize_microbe_metabolite_table,
    detect_microbe_metabolite_structure,
    read_processed_file,
    register_temporary_dataset,
    suggest_microbe_metabolite_column,
    temporary_dataset_signature,
    validate_microbe_metabolite_experiment,
    validate_upload_bundle,
)
from src.data.roles import SAMPLE_LEVEL_ROLES
from src.data.table_schema import summarize_metadata_attributes
from src.data.upload_tables import (
    detect_identifier_column,
    detect_upload_table_structure,
    eligible_filter_columns,
    feature_mapping_summary,
    invalid_report,
    normalize_feature_table,
    normalize_sample_table,
    safe_analysis_metadata_from_tables,
    validation_status_message,
)

st.title("Upload & Explore")
st.caption("Uploaded files are processed in memory for this session.")


PROJECTS = [f"P{i}" for i in range(1, 9)] + ["Other / temporary"]
PRIMARY_ROLES = {
    "sample_metadata": "Sample metadata",
    "clinical_metadata": "Clinical metadata",
    "microbiome": "Microbiome abundance",
    "taxonomy": "Taxonomy / annotations",
    "metabolomics": "Metabolomics abundance",
    "metabolite_annotations": "Metabolite annotations",
    "microbe_metabolite": "Microbe-metabolite measurement table",
    "strain_metadata": "Strain metadata",
}
OTHER_ROLE_OPTIONS = {
    "Microbe-metabolite experiment": "microbe_metabolite",
    "Transcriptomics expression matrix": "transcriptomics",
    "Proteomics table": "proteomics",
    "Epigenomics feature table": "epigenomics",
    "Spatial feature table": "spatial",
    "Imaging feature table": "imaging",
    "Phenotype / immune table": "immune_phenotype",
    "Drug response table": "drug_response",
    "Mechanistic evidence table": "validation_evidence",
    "Other processed table": "other",
}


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


def upload_slot(label: str, key: str):
    generation = st.session_state.get("upload_generation", 0)
    return st.file_uploader(
        label,
        type=["csv", "tsv", "parquet", "xlsx"],
        key=f"{key}_{generation}",
        help="Processed CSV, TSV, Parquet, or XLSX tables only.",
    )


def update_upload_workspace(
    *,
    tables: dict[str, pd.DataFrame],
    filenames: dict[str, str],
    file_roles: dict[str, str],
    dataset_info: dict,
    identifier_mapping: dict | None = None,
    validation: dict | None = None,
    active_filters: dict | None = None,
    selected_sample_ids: list[str] | None = None,
) -> None:
    workspace = st.session_state.setdefault(
        "upload_workspace",
        {
            "files": {},
            "filenames": {},
            "file_roles": {},
            "identifier_mapping": {},
            "dataset_info": {},
            "validation": None,
            "active_filters": {},
            "selected_sample_ids": [],
        },
    )
    workspace["files"].update(tables)
    workspace["filenames"].update(filenames)
    workspace["file_roles"].update(file_roles)
    workspace["dataset_info"].update(dataset_info)
   
    if identifier_mapping is not None:
        workspace["identifier_mapping"] = identifier_mapping
    if validation is not None:
        workspace["validation"] = validation
    if active_filters is not None:
        workspace["active_filters"] = active_filters
    if selected_sample_ids is not None:
        workspace["selected_sample_ids"] = selected_sample_ids


def workspace_tables() -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    workspace = st.session_state.get("upload_workspace", {})
    return dict(workspace.get("files", {})), dict(workspace.get("filenames", {}))


def parsed_uploads(uploaded_files: dict[str, object]) -> tuple[dict, dict]:
    existing_tables, existing_filenames = workspace_tables()
    tables = {}
    filenames = {}
    errors = {}
    for role, file in uploaded_files.items():
        if file is None:
            continue
        try:
            tables[role] = read_processed_file(file.name, file.getvalue())
            filenames[role] = file.name
        except Exception as exc:
            errors[role] = str(exc)
    if tables:
        update_upload_workspace(
            tables=tables,
            filenames=filenames,
            file_roles={role: role_label(role) for role in tables},
            dataset_info={},
        )
        existing_tables.update(tables)
        existing_filenames.update(filenames)
    tables = existing_tables
    filenames = existing_filenames
    return {"tables": tables, "filenames": filenames}, errors


def render_preview_tab(role: str, filename: str, df: pd.DataFrame):
    detection = detect_upload_table_structure(role, df)
    identifiers = []

    if detection["sample_col"]:
        identifiers.append(f"Sample ID: `{detection['sample_col']}`")

    if detection["feature_col"]:
        identifiers.append(f"Feature ID: `{detection['feature_col']}`")

    st.markdown(
        f"`{filename}` · {detection['rows']:,} rows × {detection['columns']:,} columns"
    )

    if identifiers:
        st.caption(" · ".join(identifiers))

    warnings = []

    if detection["duplicate_rows"]:
        warnings.append(f"{detection['duplicate_rows']:,} duplicate rows")

    if detection["duplicate_columns"]:
        warnings.append(f"{detection['duplicate_columns']:,} duplicate columns")

    if warnings:
        st.warning(" · ".join(warnings))

    with st.expander("Preview first 10 rows"):
        st.dataframe(
            df.head(10),
            use_container_width=True,
            hide_index=True,
        )


def select_column(
    label: str,
    options: list[str],
    suggested: str | None,
    key: str,
    *,
    optional: bool = False,
) -> str | None:
    column_options = ["Not selected", *options]
    default = suggested if suggested in column_options else "Not selected"
    selected = st.selectbox(
        label,
        column_options,
        index=column_options.index(default),
        key=key,
    )
    if selected == "Not selected":
        return None
    return selected


def render_microbe_metabolite_mapping(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame | None, dict]:
    detection = detect_microbe_metabolite_structure(df)
    detected_format = detection["format"]
    if detected_format == "long":
        st.info(
            "**Detected structure: likely long format**  \n"
            "The table appears to store measurements as rows rather than separate "
            "metabolite columns. Please confirm how the columns should be interpreted."
        )
    else:
        st.info(
            "**Detected structure: likely wide format**  \n"
            "The table appears to contain multiple numeric measurement columns. "
            "Please confirm the identifier and measurement columns."
        )
    st.caption(
        "Unsure which columns to select? See **Help & Data Guide** for examples."
    )
    input_format = st.radio(
        "Confirmed structure",
        ["long", "wide"],
        index=["long", "wide"].index(detected_format),
        horizontal=True,
        key="microbe_metabolite_format",
    )
    columns = list(df.columns)
    suggestions = detection["suggestions"]
    mapping: dict = {"input_format": input_format}

    if input_format == "long":
        c1, c2, c3 = st.columns(3)
        with c1:
            mapping["metabolite"] = select_column(
                "Metabolite / compound column",
                columns,
                suggestions.get("metabolite"),
                "mm_metabolite_col",
            )
        with c2:
            mapping["measurement_value"] = select_column(
                "Measurement value column",
                columns,
                suggestions.get("measurement_value"),
                "mm_value_col",
            )
        with c3:
            mapping["species_or_strain"] = select_column(
                "Strain / species column",
                columns,
                suggestions.get("species_or_strain"),
                "mm_species_col",
            )
        c4, c5, c6 = st.columns(3)
        with c4:
            mapping["connection_id"] = select_column(
                "Connection column",
                columns,
                suggestions.get("connection_id"),
                "mm_connection_col",
            )
        with c5:
            mapping["replicate"] = select_column(
                "Replicate column - optional",
                columns,
                suggestions.get("replicate"),
                "mm_replicate_col",
                optional=True,
            )
        with c6:
            mapping["sample_name"] = select_column(
                "Sample / filename column - optional",
                columns,
                suggestions.get("sample_name"),
                "mm_sample_col",
                optional=True,
            )
    else:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            mapping["species_or_strain"] = select_column(
                "Strain / species column",
                columns,
                suggestions.get("species_or_strain"),
                "mm_wide_species_col",
            )
        with c2:
            mapping["connection_id"] = select_column(
                "Connection column",
                columns,
                suggestions.get("connection_id"),
                "mm_wide_connection_col",
            )
        with c3:
            mapping["replicate"] = select_column(
                "Replicate column - optional",
                columns,
                suggestions.get("replicate"),
                "mm_wide_replicate_col",
                optional=True,
            )
        with c4:
            mapping["sample_name"] = select_column(
                "Sample / file column - optional",
                columns,
                suggestions.get("sample_name"),
                "mm_wide_sample_col",
                optional=True,
            )
        id_columns = {
            value
            for value in [
                mapping.get("species_or_strain"),
                mapping.get("connection_id"),
                mapping.get("replicate"),
                mapping.get("sample_name"),
            ]
            if value
        }
        default_measurements = [
            col for col in detection["numeric_columns"] if col not in id_columns
        ] or [col for col in columns if col not in id_columns]
        mapping["metabolite_columns"] = st.multiselect(
            "Metabolite measurement columns",
            columns,
            default=default_measurements,
            key="mm_wide_measurement_cols",
        )
        mapping["metabolite"] = "__wide_column_names__"
        mapping["measurement_value"] = "__wide_values__"

    try:
        canonical = canonicalize_microbe_metabolite_table(df, input_format, mapping)
    except Exception as exc:
        st.error(f"Microbe-metabolite mapping needs attention: {exc}")
        return None, mapping

    st.markdown("**Standardized long representation**")
    if input_format == "wide":
        st.caption("Wide-format measurements were reshaped internally.")
    st.dataframe(canonical.head(20), use_container_width=True, hide_index=True)
    return canonical, mapping


def build_mapped_tables(
    parsed_tables: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], dict[str, dict]]:

    mapped_tables = {}
    mapping = {}

    for role, df in parsed_tables.items():

        if role == "microbe_metabolite":
            microbe_mapping = st.session_state.get("microbe_metabolite_mapping", {})
            input_format = microbe_mapping.get("input_format", "long")

            try:
                table = canonicalize_microbe_metabolite_table(
                    df,
                    input_format,
                    microbe_mapping,
                )
            except Exception:
                table = df.copy()

            mapped_tables[role] = table
            mapping[role] = microbe_mapping
            continue

        is_sample_level = role in SAMPLE_LEVEL_ROLES

        detected_sample = detect_identifier_column(df, "sample_id")

        use_sample_mapping = st.session_state.get(
            f"map_use_{role}",
            is_sample_level and detected_sample is not None,
        )

        selected_sample_col = st.session_state.get(
            f"map_col_{role}",
            detected_sample or "Not connected",
        )

        if (
            is_sample_level
            and use_sample_mapping
            and selected_sample_col != "Not connected"
        ):
            table = normalize_sample_table(df, selected_sample_col)
        else:
            table = df.copy()

        if role in {
            "microbiome",
            "amplicon",
            "wgs",
            "metabolomics",
            "proteomics",
            "transcriptomics",
            "rnaseq",
            "riboseq",
            "single_cell_transcriptomics",
            "epigenomics",
            "spatial",
            "imaging",
            "phenotype",
            "immune_phenotype",
            "drug_response",
            "drug_screen",
            "treatment_response",
            "taxonomy",
            "metabolite_annotations",
        }:
            table = normalize_feature_table(table, "sample_id", role)

        mapped_tables[role] = table

        mapping[role] = {
            "use_sample_mapping": use_sample_mapping,
            "source_sample_column": (
                selected_sample_col if selected_sample_col != "Not connected" else None
            ),
            "canonical_sample_column": (
                "sample_id"
                if use_sample_mapping and selected_sample_col != "Not connected"
                else None
            ),
        }

    return mapped_tables, mapping


source_mode = st.radio(
    "Data source",
    ["Manual upload", "Retrieve by Job ID"],
    horizontal=True,
)

if source_mode == "Retrieve by Job ID":
    st.subheader("Retrieve dataset")
    st.markdown("**Retrieve dataset**")
    st.write("Prototype only — external storage retrieval is not yet connected.")
    job_c1, job_c2, job_c3 = st.columns([2, 1, 1])
    job_c1.text_input(
        "Job ID",
        value=st.session_state.get("prototype_job_id", ""),
        placeholder="7f83b0940d224d8b991502c6ed73bd52",
        help="Prototype 32-character hexadecimal ID. It is not connected to storage yet.",
    )
    if job_c2.button("Generate demo Job ID"):
        st.session_state["prototype_job_id"] = uuid.uuid4().hex
    job_c3.button(
        "Retrieve", disabled=True, help="External retrieval is not connected yet."
    )
    with st.expander("References & visual resources", expanded=False):
        st.write(
            "Job-ID retrieval is a prototype UI only. It is not connected to external "
            "storage, example datasets, or repository files."
        )
    st.stop()

st.info(
    "Upload & Explore accepts processed tables only. Raw FASTQ, mzML, mzXML, "
    "vendor RAW, and other instrument-native files must be processed upstream first."
)

st.subheader("Dataset information")

dataset_name = st.text_input(
    "Dataset name",
    placeholder="My processed multi-omics dataset",
    key="upload_dataset_name",
)

dataset_info = {
    "dataset_name": dataset_name,
}

if st.session_state.get("upload_workspace"):
    st.session_state["upload_workspace"]["dataset_info"] = dataset_info

st.subheader("Upload by data type")
u1, u2, u3 = st.columns(3)
with u1.container(border=True):
    st.markdown("**Metadata**")
    sample_file = upload_slot("Sample metadata *", "upload_sample_metadata")
    clinical_file = upload_slot("Clinical metadata (optional)", "upload_clinical")
with u2.container(border=True):
    st.markdown("**Microbiome**")
    microbiome_file = upload_slot("Abundance table", "upload_microbiome")
    taxonomy_file = upload_slot("Taxonomy / annotations", "upload_taxonomy")
with u3.container(border=True):
    st.markdown("**Metabolomics**")
    metabolomics_file = upload_slot("Abundance table", "upload_metabolomics")
    metabolite_annotation_file = upload_slot(
        "Metabolite annotations", "upload_metabolite_annotations"
    )

with st.expander("+ Add data type", expanded=False):
    extra_col1, extra_col2 = st.columns([1, 2])
    other_label = extra_col1.selectbox(
        "Data type / file role",
        list(OTHER_ROLE_OPTIONS),
        key="upload_other_role_label",
    )
    other_role = OTHER_ROLE_OPTIONS[other_label]
    if other_role == "microbe_metabolite":
        with extra_col2:
            microbe_metabolite_file = upload_slot(
                "Microbe-metabolite measurement table", "upload_microbe_metabolite"
            )
            strain_metadata_file = upload_slot(
                "Strain / sample metadata (optional)", "upload_strain_metadata"
            )
        other_file = None
    else:
        microbe_metabolite_file = None
        strain_metadata_file = None
        with extra_col2:
            other_file = upload_slot("Upload file", "upload_other_file")

uploaded_files = {
    "sample_metadata": sample_file,
    "clinical_metadata": clinical_file,
    "microbiome": microbiome_file,
    "taxonomy": taxonomy_file,
    "metabolomics": metabolomics_file,
    "metabolite_annotations": metabolite_annotation_file,
}
if other_file is not None:
    uploaded_files[other_role] = other_file
if microbe_metabolite_file is not None:
    uploaded_files["microbe_metabolite"] = microbe_metabolite_file
if strain_metadata_file is not None:
    uploaded_files["strain_metadata"] = strain_metadata_file

parsed, parse_errors = parsed_uploads(uploaded_files)
raw_tables = parsed["tables"]
filenames = parsed["filenames"]

if parse_errors:
    st.subheader("Upload errors")
    for role, message in parse_errors.items():
        st.error(f"✕ {role_label(role)}: {message}")

if raw_tables:
    st.subheader("File previews")

    roles = list(raw_tables.keys())
    tabs = st.tabs([role.replace("_", " ").title() for role in roles])

    for tab, role in zip(tabs, roles):
        with tab:
            render_preview_tab(
                role,
                filenames[role],
                raw_tables[role],
            )
            if role == "microbe_metabolite":
                canonical, microbe_mapping = render_microbe_metabolite_mapping(
                    raw_tables[role]
                )
                st.session_state["microbe_metabolite_mapping"] = microbe_mapping
                if canonical is not None:
                    update_upload_workspace(
                        tables={"microbe_metabolite": canonical},
                        filenames={"microbe_metabolite": filenames[role]},
                        file_roles={
                            "microbe_metabolite": role_label("microbe_metabolite")
                        },
                        dataset_info={},
                    )

st.subheader("File connections")
if not raw_tables:
    st.info("Upload sample metadata and at least one processed data table to continue.")
    st.stop()

sample_level_connection_count = 0
sample_level_possible_count = 0
mapping_rows = []
for role, table in raw_tables.items():
    if role == "microbe_metabolite":
        c1, c2, c3, c4 = st.columns([2.1, 1, 2, 1.4], vertical_alignment="center")
        c1.markdown(f"**{role_label(role)}**")
        c2.caption("Canonical")
        c3.caption("`connection_id` after mapping")
        c4.caption("measurement table")
        continue
    if role == "strain_metadata":
        c1, c2, c3, c4 = st.columns([2.1, 1, 2, 1.4], vertical_alignment="center")
        c1.markdown(f"**{role_label(role)}**")
        c2.caption("Optional")
        columns = list(table.columns)
        suggested = suggest_microbe_metabolite_column(columns, "connection_id")
        column_options = ["Not connected", *columns]
        default = suggested if suggested in column_options else column_options[0]
        selected_col = c3.selectbox(
            "Identifier column",
            column_options,
            index=column_options.index(default),
            key="map_col_strain_metadata",
            label_visibility="collapsed",
        )
        if selected_col != "Not connected":
            c4.caption(f"`{selected_col}` → `connection_id`")
        else:
            c4.caption("not linked")
        mapping_rows.append(
            {
                "role": role,
                "use_mapping": selected_col != "Not connected",
                "selected_col": selected_col,
            }
        )
        continue
    is_sample_level = role in SAMPLE_LEVEL_ROLES
    detected_sample = detect_identifier_column(table, "sample_id")
    c1, c2, c3, c4 = st.columns([2.1, 1, 2, 1.4], vertical_alignment="center")
    c1.markdown(f"**{role_label(role)}**")
    if is_sample_level:
        sample_level_possible_count += 1
        use_mapping = c2.checkbox(
            "Use",
            value=detected_sample is not None,
            key=f"map_use_{role}",
        )
        column_options = ["Not connected", *list(table.columns)]
        default_index = (
            column_options.index(detected_sample)
            if detected_sample in column_options
            else 0
        )
        selected_col = c3.selectbox(
            "Identifier column",
            column_options,
            index=default_index,
            key=f"map_col_{role}",
            label_visibility="collapsed",
        )
        if use_mapping and selected_col != "Not connected":
            sample_level_connection_count += 1
            if selected_col != "sample_id":
                c4.caption(f"`{selected_col}` → `sample_id`")
            else:
                c4.caption("sample-linked")
        else:
            c4.caption("not linked")
        mapping_rows.append(
            {
                "role": role,
                "use_mapping": use_mapping,
                "selected_col": selected_col,
            }
        )
    else:
        feature_col = detect_identifier_column(table, "feature_id")
        c2.caption("Feature")
        c3.caption(f"`{feature_col}`" if feature_col else "not detected")
        c4.caption("annotation")

# Apply identifier mappings before checking sample overlap and validating tables.
mapped_tables, identifier_mapping = build_mapped_tables(raw_tables)
sample_sets = {
    role: set(table["sample_id"].dropna().astype(str))
    for role, table in mapped_tables.items()
    if role in SAMPLE_LEVEL_ROLES and "sample_id" in table.columns
}
shared_samples = set.intersection(*sample_sets.values()) if sample_sets else set()
st.caption(
    f"{sample_level_connection_count}/{sample_level_possible_count} mapped · "
    f"{len(shared_samples):,} shared samples"
)

validation_kwargs = {
    "sample_metadata": mapped_tables.get("sample_metadata"),
    "microbiome": mapped_tables.get("microbiome"),
    "metabolomics": mapped_tables.get("metabolomics"),
    "taxonomy": mapped_tables.get("taxonomy"),
    "metabolite_annotations": mapped_tables.get("metabolite_annotations"),
}
for optional_role in ["amplicon", "wgs", "proteomics"]:
    if optional_role in mapped_tables:
        validation_kwargs[optional_role] = mapped_tables[optional_role]

if "microbe_metabolite" in mapped_tables:
    try:
        report = validate_microbe_metabolite_experiment(
            mapped_tables["microbe_metabolite"],
            mapped_tables.get("strain_metadata"),
            metadata_connection_col=(
                st.session_state.get("map_col_strain_metadata")
                if st.session_state.get("map_col_strain_metadata") != "Not connected"
                else None
            ),
        )
    except Exception as exc:
        report = invalid_report(str(exc))
elif "sample_metadata" not in mapped_tables:
    report = invalid_report("Sample metadata is required")
elif not (
    {"microbiome", "amplicon", "wgs", "metabolomics", "proteomics"} & set(mapped_tables)
):
    report = invalid_report("Upload at least one processed omics table")
else:
    try:
        report = validate_upload_bundle(**validation_kwargs)
    except Exception as exc:
        report = invalid_report(str(exc))

if report.get("tables") is not None:
    for role, table in mapped_tables.items():
        if role not in report["tables"] and role not in {"other"}:
            report["tables"][role] = table

update_upload_workspace(
    tables=raw_tables,
    filenames=filenames,
    file_roles={role: role_label(role) for role in raw_tables},
    dataset_info=dataset_info,
    identifier_mapping=identifier_mapping,
    validation=report,
)
st.session_state["uploaded_files"] = raw_tables

st.subheader("Dataset validation")
if report["errors"]:
    for message in report["errors"]:
        st.error(f"✕ {message}")
elif "microbe_metabolite_summary" in report:
    summary = report["microbe_metabolite_summary"]
    connection = report.get("overlap", {})
    matched = connection.get("metadata_matched")
    total = connection.get("microbe_metabolite_connections")
    connection_text = (
        f" · {matched} / {total} strains connected to metadata"
        if matched is not None
        else ""
    )
    st.success(
        "✓ **Ready for exploration**  \n"
        f"{summary['strains']:,} strains · {summary['metabolites']:,} metabolites · "
        f"{summary['replicates']:,} replicate labels{connection_text}"
    )
else:
    st.success(validation_status_message(report))

if report.get("valid") and report.get("tables"):
    # A content signature lets reruns reuse an existing temporary registration.
    dataset_type = (
        "microbe_metabolite"
        if "microbe_metabolite" in report.get("tables", {})
        else "multi_omics"
    )
    signature = temporary_dataset_signature(
        dataset_name=dataset_name,
        dataset_type=dataset_type,
        filenames=filenames,
        validated=report,
    )
    registry, signatures, record, created = register_temporary_dataset(
        registry=st.session_state.get("temporary_datasets", []),
        signatures=st.session_state.get("registered_temporary_datasets", {}),
        signature=signature,
        dataset_name=dataset_name or "Uploaded processed dataset",
        validated=report,
        filenames=filenames,
    )
    st.session_state["temporary_datasets"] = registry
    st.session_state["registered_temporary_datasets"] = signatures
    st.session_state["active_temporary_dataset_id"] = record["dataset_id"]
    if created:
        st.caption(f"Registered temporary dataset: `{record['dataset_id']}`")
    else:
        st.caption(f"Using registered temporary dataset: `{record['dataset_id']}`")

with st.expander("View validation details", expanded=False):
    for message in report["warnings"]:
        st.warning(f"⚠ {message}")
    for message in report["information"]:
        st.write(f"✓ {message}")
    if not report["warnings"] and not report["information"]:
        st.write("No secondary validation details.")

validated_tables = report.get("tables", {})
if validated_tables:
    if "microbe_metabolite" in validated_tables:
        overlap = report.get("overlap", {})
        matched = overlap.get("metadata_matched")
        unmatched = overlap.get("metadata_unmatched")
        total = overlap.get("microbe_metabolite_connections", 0)
        st.markdown("**Microbe-metabolite file connection**")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "File": role_label("microbe_metabolite"),
                        "Selected connection column": "connection_id",
                        "Matched": (
                            matched if matched is not None else "Metadata not supplied"
                        ),
                        "Unmatched": (
                            unmatched
                            if unmatched is not None
                            else "Metadata not supplied"
                        ),
                        "Expected": total,
                    }
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
    feature_summary = feature_mapping_summary(validated_tables)
    if not feature_summary.empty:
        st.markdown("**Feature-level connections**")
        st.dataframe(feature_summary, use_container_width=True, hide_index=True)

    file_records = records_from_tables(validated_tables, filenames)
    st.subheader("Dataset structure")
    render_dataset_structure(dataset_name or "Uploaded dataset", file_records)

    linked_roles = {
        role
        for role, table in validated_tables.items()
        if role not in SAMPLE_LEVEL_ROLES or "sample_id" in table.columns
    }
    analyses = analysis_items_from_roles(set(validated_tables), linked_roles)
    st.subheader("Available analyses")
    if analyses:
        render_available_analyses(analyses)
    else:
        st.info("No analysis template is available for the current file mapping.")

    analysis_metadata = safe_analysis_metadata_from_tables(validated_tables)

    st.subheader("Metadata summary")
    if analysis_metadata.empty:
        strain_metadata = validated_tables.get("strain_metadata")
        if strain_metadata is not None and not strain_metadata.empty:
            render_metadata_visual_summary(
                strain_metadata,
                columns_per_row=3,
                key_prefix="upload_metadata_summary",
            )
        else:
            st.info("No metadata is available for summary.")
    else:
        render_metadata_visual_summary(
            analysis_metadata,
            columns_per_row=3,
            key_prefix="upload_metadata_summary",
        )

    st.session_state["identifier_mapping"] = identifier_mapping
    update_upload_workspace(
        tables=raw_tables,
        filenames=filenames,
        file_roles={role: role_label(role) for role in raw_tables},
        dataset_info=dataset_info,
        identifier_mapping=identifier_mapping,
        validation=report,
    )

with st.expander("References & visual resources", expanded=False):
    st.write(
        "Upload previews, Dataset Structure, and Available Analyses use app-local "
        "HTML/CSS/SVG generated from uploaded table metadata."
    )
    st.write("No AI-generated scientific figures or third-party static icons are used.")
