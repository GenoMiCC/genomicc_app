import pandas as pd
import streamlit as st
from src.components.cards import metric_row
from src.components.dataset_selector import compatible_dataset_records
from src.components.metadata_filters import apply_metadata_filters
from src.data.dataset_availability import dataset_availability_rows
from src.data.discovery import discover_datasets
from src.data.loaders import load_dataset_role, load_table
from src.data.metadata_semantics import (
    PATIENT_ID_ALIASES,
    SAMPLE_ID_ALIASES,
    SAMPLE_TYPE_ALIASES,
    TIME_ALIASES,
    find_first_column,
    find_patient_id_column,
    find_sample_id_column,
    find_sample_type_column,
    find_time_column,
    categorical_metadata_columns,
    display_label,
    numeric_metadata_columns,
)
from src.visualization.longitudinal_plots import (
    build_longitudinal_timeline,
)

ENTITY_ID_ALIASES = PATIENT_ID_ALIASES
DATE_ALIASES = TIME_ALIASES
METADATA_SOURCE_OPTIONS = ("Clinical metadata", "Sample metadata", "Both")
METADATA_SOURCE_SUFFIXES = {
    "Clinical metadata": "clinical_md",
    "Sample metadata": "sample_md",
}
LONGITUDINAL_SAMPLE_HINTS = (
    "sample",
    "specimen",
    "collection",
    "sampling",
    "date",
    "day",
    "time",
    "visit",
    "stage",
    "status",
)
CLINICAL_PRIORITY_HINTS = (
    "clinical",
    "diagnosis",
    "disease",
    "stage",
    "grade",
    "location",
    "site",
    "sex",
    "gender",
    "age",
    "bmi",
    "body",
    "response",
    "outcome",
    "score",
    "therapy",
    "treatment",
    "regimen",
    "arm",
    "group",
    "dose",
    "concentration",
    "auc",
    "lab",
)


def _load_dataset_role(dataset: dict | None, role: str) -> pd.DataFrame:
    return load_dataset_role(dataset, role) if dataset is not None else pd.DataFrame()


def _overview_dataset_selector() -> dict | None:
    catalogue = discover_datasets()
    repository_records = catalogue.to_dict("records") if not catalogue.empty else []
    temporary_records = st.session_state.get("temporary_datasets", [])
    candidates = compatible_dataset_records(
        repository_records, temporary_records, set()
    )
    if not candidates:
        st.info(
            "No registered repository or temporary uploaded datasets are available."
        )
        return None

    options = {record["dataset_id"]: record for record in candidates}
    option_ids = list(options)
    selected_dataset_id = st.session_state.get("selected_dataset_id")
    index = (
        option_ids.index(selected_dataset_id) if selected_dataset_id in options else 0
    )
    selected = st.selectbox(
        "Dataset",
        option_ids,
        index=index,
        format_func=lambda dataset_id: options[dataset_id].get(
            "dataset_name", dataset_id
        ),
        key="overview_dataset",
    )
    return options[selected]


def _first_existing(columns: pd.Index, candidates: tuple[str, ...]) -> str | None:
    return find_first_column(columns, candidates)


def _sample_id_column(metadata: pd.DataFrame) -> str | None:
    return find_sample_id_column(metadata)


def _entity_column(metadata: pd.DataFrame) -> str | None:
    return find_patient_id_column(metadata)


def _date_column(metadata: pd.DataFrame) -> str | None:
    return find_time_column(metadata)


def _sample_type_column(metadata: pd.DataFrame) -> str | None:
    direct = find_sample_type_column(metadata)
    if direct is not None:
        return direct
    suffixed_aliases = tuple(
        f"{alias}_{suffix}"
        for suffix in METADATA_SOURCE_SUFFIXES.values()
        for alias in SAMPLE_TYPE_ALIASES
    )
    return _first_existing(metadata.columns, suffixed_aliases)


def _metric_value(metadata: pd.DataFrame, candidates: tuple[str, ...]) -> int | str:
    column = _first_existing(metadata.columns, candidates)
    if column is None:
        return "—"
    return metadata[column].nunique(dropna=True)


def _patient_key(
    sample_metadata: pd.DataFrame, clinical_metadata: pd.DataFrame
) -> tuple[str, str] | None:
    sample_key = _entity_column(sample_metadata)
    clinical_key = _entity_column(clinical_metadata)
    if sample_key is None or clinical_key is None:
        return None
    return sample_key, clinical_key


def _sample_level_columns(sample_metadata: pd.DataFrame) -> set[str]:
    protected = {
        column
        for column in (
            _sample_id_column(sample_metadata),
            _entity_column(sample_metadata),
            _date_column(sample_metadata),
            _first_existing(sample_metadata.columns, SAMPLE_TYPE_ALIASES),
        )
        if column is not None
    }
    for column in sample_metadata.columns:
        normalized = str(column).lower()
        if any(hint in normalized for hint in LONGITUDINAL_SAMPLE_HINTS):
            protected.add(column)
    return protected


def _patient_level_clinical(
    sample_metadata: pd.DataFrame, clinical_metadata: pd.DataFrame
) -> tuple[pd.DataFrame, str | None]:
    key_pair = _patient_key(sample_metadata, clinical_metadata)
    if key_pair is None or clinical_metadata.empty:
        return pd.DataFrame(), None
    key, clinical_key = key_pair
    if clinical_key != key:
        clinical_metadata = clinical_metadata.rename(columns={clinical_key: key})

    patient_columns = [key]
    protected_sample_columns = _sample_level_columns(sample_metadata)
    for column in clinical_metadata.columns:
        if column == key or column in protected_sample_columns:
            continue
        values_per_patient = clinical_metadata.groupby(key)[column].nunique(dropna=True)
        if values_per_patient.le(1).all():
            patient_columns.append(column)

    return clinical_metadata[patient_columns].drop_duplicates(key), key


def _clinical_enriched_timeline(
    sample_metadata: pd.DataFrame, clinical_metadata: pd.DataFrame
) -> pd.DataFrame:
    if sample_metadata.empty:
        return sample_metadata.copy()

    sample_col = _sample_id_column(sample_metadata)
    timeline = (
        sample_metadata.drop_duplicates(sample_col).copy()
        if sample_col is not None
        else sample_metadata.copy()
    )
    patient_clinical, key = _patient_level_clinical(timeline, clinical_metadata)
    if key is None or patient_clinical.empty:
        return timeline

    protected_sample_columns = _sample_level_columns(timeline)
    clinical_additions = []
    clinical_overrides = []
    for column in patient_clinical.columns:
        if column == key:
            continue
        if column in timeline.columns:
            if column not in protected_sample_columns:
                clinical_overrides.append(column)
        else:
            clinical_additions.append(column)

    if clinical_overrides:
        timeline = timeline.drop(columns=clinical_overrides)

    merge_columns = [key, *clinical_overrides, *clinical_additions]
    if len(merge_columns) == 1:
        return timeline
    return timeline.merge(
        patient_clinical[merge_columns],
        on=key,
        how="left",
        validate="many_to_one",
    )


def _patient_grouping(
    metadata: pd.DataFrame, entity_col: str, arrange_col: str | None
) -> tuple[list[str], dict[str, str]]:
    patients = sorted(metadata[entity_col].dropna().astype(str).unique())
    if not arrange_col or arrange_col == "None" or arrange_col not in metadata:
        return patients, {}

    patient_values = []
    for patient, group in metadata.groupby(entity_col, sort=False):
        values = group[arrange_col].dropna()
        group_value = str(values.iloc[0]) if not values.empty else "Missing"
        patient_values.append((str(patient), group_value))

    group_order = sorted(
        {group for _, group in patient_values},
        key=lambda value: (value == "Missing", value.lower()),
    )
    group_rank = {group: index for index, group in enumerate(group_order)}
    patient_values = sorted(
        patient_values,
        key=lambda item: (group_rank[item[1]], item[0].lower()),
    )
    return [patient for patient, _ in patient_values], dict(patient_values)


def _patient_level_fields(
    metadata: pd.DataFrame, entity_col: str, fields: list[str]
) -> list[str]:
    patient_fields = []
    for field in fields:
        if field not in metadata:
            continue
        values_per_patient = metadata.groupby(entity_col)[field].nunique(dropna=True)
        if values_per_patient.le(1).all():
            patient_fields.append(field)
    return patient_fields


def _field_score(
    field: str,
    clinical_fields: set[str],
    patient_fields: set[str] | None = None,
) -> tuple[int, int, int, str]:
    normalized = str(field).lower()
    is_clinical = field in clinical_fields
    is_patient_level = patient_fields is not None and field in patient_fields
    hint_rank = min(
        (
            index
            for index, hint in enumerate(CLINICAL_PRIORITY_HINTS)
            if hint in normalized
        ),
        default=len(CLINICAL_PRIORITY_HINTS),
    )
    return (
        0 if is_clinical else 1,
        0 if is_patient_level else 1,
        hint_rank,
        normalized,
    )


def _rank_fields(
    fields: list[str],
    clinical_fields: set[str],
    patient_fields: list[str] | None = None,
) -> list[str]:
    patient_field_set = set(patient_fields or [])
    return sorted(
        fields,
        key=lambda field: _field_score(field, clinical_fields, patient_field_set),
    )


def _longitudinal_key_columns(metadata: pd.DataFrame) -> list[str]:
    return [
        column
        for column in [
            _sample_id_column(metadata),
            _entity_column(metadata),
            _date_column(metadata),
        ]
        if column is not None
    ]


def _identifier_like_columns(metadata: pd.DataFrame) -> set[str]:
    aliases = SAMPLE_ID_ALIASES + ENTITY_ID_ALIASES + DATE_ALIASES
    return {
        column
        for column in metadata.columns
        if str(column).lower() in {alias.lower() for alias in aliases}
    }


def _source_field_columns(metadata: pd.DataFrame) -> list[str]:
    return [
        column
        for column in metadata.columns
        if column not in _identifier_like_columns(metadata)
    ]


def _base_longitudinal_samples(sample_metadata: pd.DataFrame) -> pd.DataFrame:
    base_columns = _longitudinal_key_columns(sample_metadata)
    if not base_columns:
        return pd.DataFrame()
    sample_col = _sample_id_column(sample_metadata)
    base = sample_metadata[base_columns].copy()
    return base.drop_duplicates(sample_col) if sample_col is not None else base


def _align_clinical_keys(
    sample_metadata: pd.DataFrame, clinical_metadata: pd.DataFrame
) -> pd.DataFrame:
    clinical = clinical_metadata.copy()
    renames = {}
    for aliases, target in [
        (SAMPLE_ID_ALIASES, _sample_id_column(sample_metadata)),
        (ENTITY_ID_ALIASES, _entity_column(sample_metadata)),
        (DATE_ALIASES, _date_column(sample_metadata)),
    ]:
        source = _first_existing(clinical.columns, aliases)
        if source is not None and target is not None and source != target:
            if target not in clinical.columns:
                renames[source] = target
    if renames:
        clinical = clinical.rename(columns=renames)
    return clinical


def _safe_join_fields(
    base: pd.DataFrame,
    source: pd.DataFrame,
    fields: list[str],
    suffix: str | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    if base.empty or source.empty or not fields:
        return base.copy(), []

    joined = base.copy()
    common_sample = _sample_id_column(base)
    common_entity = _entity_column(base)
    common_date = _date_column(base)
    # Prefer the most specific key that preserves one row per biological sample.
    candidate_keys = []
    if common_sample and common_sample in source:
        candidate_keys.append([common_sample])
    if common_entity and common_date and {common_entity, common_date}.issubset(source):
        candidate_keys.append([common_entity, common_date])
    if common_entity and common_entity in source:
        candidate_keys.append([common_entity])

    available_fields = [field for field in fields if field in source.columns]
    skipped_fields = available_fields.copy()
    for keys in candidate_keys:
        available = [field for field in skipped_fields if field not in keys]
        if not available:
            continue

        source_subset = source[keys + available].drop_duplicates()
        if source_subset.duplicated(keys).any():
            continue

        rename_map = {
            field: f"{field}_{suffix}"
            for field in available
            if suffix is not None and field not in keys
        }
        source_subset = source_subset.rename(columns=rename_map)
        joined = joined.merge(
            source_subset,
            on=keys,
            how="left",
            validate="many_to_one",
        )
        return joined, []

    if common_entity and common_entity in source:
        patient_fields = []
        for field in skipped_fields:
            if field == common_entity:
                continue
            values_per_patient = source.groupby(common_entity)[field].nunique(
                dropna=True
            )
            if values_per_patient.le(1).all():
                patient_fields.append(field)

        if patient_fields:
            source_subset = source[[common_entity, *patient_fields]].drop_duplicates()
            rename_map = (
                {field: f"{field}_{suffix}" for field in patient_fields}
                if suffix is not None
                else {}
            )
            joined = joined.merge(
                source_subset.rename(columns=rename_map),
                on=common_entity,
                how="left",
                validate="many_to_one",
            )
            skipped_fields = [
                field for field in skipped_fields if field not in set(patient_fields)
            ]

    return joined, skipped_fields


def _suffix_sample_fields(sample_metadata: pd.DataFrame) -> pd.DataFrame:
    base = _base_longitudinal_samples(sample_metadata)
    sample_col = _sample_id_column(sample_metadata)
    if base.empty or sample_col is None:
        return base

    fields = _source_field_columns(sample_metadata)
    source = sample_metadata[[sample_col, *fields]].drop_duplicates(sample_col)
    rename_map = {field: f"{field}_sample_md" for field in fields}
    return base.merge(
        source.rename(columns=rename_map),
        on=sample_col,
        how="left",
        validate="one_to_one",
    )


def _timeline_metadata_for_source(
    sample_metadata: pd.DataFrame,
    clinical_metadata: pd.DataFrame,
    source_choice: str,
) -> tuple[pd.DataFrame, set[str], list[str]]:
    sample_col = _sample_id_column(sample_metadata)
    if source_choice == "Sample metadata":
        timeline = (
            sample_metadata.drop_duplicates(sample_col).copy()
            if sample_col is not None
            else sample_metadata.copy()
        )
        return timeline, set(), []

    aligned_clinical = _align_clinical_keys(sample_metadata, clinical_metadata)
    clinical_fields = _source_field_columns(aligned_clinical)
    if source_choice == "Clinical metadata":
        # Clinical fields enrich the original sample timeline.
        timeline, skipped = _safe_join_fields(
            _base_longitudinal_samples(sample_metadata),
            aligned_clinical,
            clinical_fields,
        )
        return timeline, set(clinical_fields) - set(skipped), skipped

    timeline = _suffix_sample_fields(sample_metadata)
    sample_fields = {
        column for column in timeline.columns if column.endswith("_sample_md")
    }
    clinical_joined, skipped = _safe_join_fields(
        timeline,
        aligned_clinical,
        clinical_fields,
        suffix="clinical_md",
    )
    clinical_fields_joined = {
        f"{column}_clinical_md" for column in clinical_fields if column not in skipped
    }
    return clinical_joined, sample_fields | clinical_fields_joined, skipped


st.title("Metadata Overview")
active_dataset = _overview_dataset_selector()
if active_dataset is None:
    st.stop()
st.caption(
    f"{active_dataset.get('project_id', '')} · "
    f"{active_dataset.get('dataset_name', 'Selected dataset')}"
)
sample_metadata = _load_dataset_role(active_dataset, "sample_metadata")
if sample_metadata.empty:
    sample_metadata = load_table("samples")
clinical_metadata = _load_dataset_role(active_dataset, "clinical_metadata")
sample_col = _sample_id_column(sample_metadata)
total_samples = (
    sample_metadata[sample_col].nunique(dropna=True)
    if sample_col is not None
    else len(sample_metadata)
)
meta, active_filters = apply_metadata_filters(
    sample_metadata, "metadata_overview", True, title="Filter samples"
)
selected_sample_col = _sample_id_column(meta)
selected_sample_ids = (
    set(meta[selected_sample_col].dropna().astype(str))
    if selected_sample_col is not None
    else None
)
availability_rows = dataset_availability_rows(
    active_dataset, selected_sample_ids=selected_sample_ids
)
summary_metadata = (
    _clinical_enriched_timeline(meta, clinical_metadata)
    if not meta.empty
    else clinical_metadata
)
selected_samples = (
    meta[selected_sample_col].nunique(dropna=True)
    if selected_sample_col is not None
    else len(meta)
)
st.caption(f"Selected cohort {selected_samples:,} / {total_samples:,} samples")
metric_row(
    [
        ("Samples", selected_samples),
        ("Entities", _metric_value(summary_metadata, ENTITY_ID_ALIASES)),
        ("Sample types", _metric_value(meta, SAMPLE_TYPE_ALIASES)),
        ("Data types", len(availability_rows)),
    ]
)
st.subheader("Dataset availability")
if availability_rows:
    st.dataframe(
        pd.DataFrame(availability_rows),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No analysis-ready omics data is available for the active dataset.")

st.subheader("Patient timeline")
metadata_source = st.selectbox(
    "Metadata source",
    METADATA_SOURCE_OPTIONS,
    index=METADATA_SOURCE_OPTIONS.index("Both"),
    key="patient_overview_metadata_source",
)
plot_meta, source_fields, skipped_source_fields = _timeline_metadata_for_source(
    meta,
    clinical_metadata,
    metadata_source,
)
entity_col = _entity_column(plot_meta)
date_col = _date_column(plot_meta)
sample_col = _sample_id_column(plot_meta)
if date_col is None or entity_col is None or sample_col is None:
    st.info("No longitudinal sample metadata is available for the active dataset.")
else:
    excluded = {
        column
        for column in [
            sample_col,
            entity_col,
            date_col,
            _first_existing(plot_meta.columns, ("pair_id", "experiment_id")),
        ]
        if column is not None
    }
    selectable_fields = [
        column
        for column in plot_meta.columns
        if column not in excluded
        and (metadata_source == "Sample metadata" or column in source_fields)
    ]
    selectable_metadata = plot_meta[selectable_fields]
    categorical_fields = categorical_metadata_columns(selectable_metadata)
    numeric_fields = numeric_metadata_columns(selectable_metadata)
    source_priority_fields = set(source_fields or selectable_fields)
    patient_categorical_fields = _patient_level_fields(
        plot_meta, entity_col, categorical_fields
    )
    arrange_options = [
        "None",
        *_rank_fields(
            patient_categorical_fields,
            source_priority_fields,
            patient_categorical_fields,
        ),
    ]
    color_options = [
        "None",
        *_rank_fields(
            categorical_fields, source_priority_fields, patient_categorical_fields
        ),
    ]
    size_options = ["None", *_rank_fields(numeric_fields, source_priority_fields)]
    display_choice, arrange_choice, color_choice, size_choice = st.columns(4)
    with display_choice:
        display = st.segmented_control(
            "Display",
            ["Dots", "Dots + line"],
            default="Dots + line",
            key="patient_overview_display",
        )
    with arrange_choice:
        arrange_by = st.selectbox(
            "Group patients by",
            arrange_options,
            index=0,
            format_func=lambda value: (
                "None" if value == "None" else display_label(value)
            ),
            key=f"patient_overview_arrange_{metadata_source}",
        )
    with color_choice:
        color_by = st.selectbox(
            "Color by",
            color_options,
            index=0,
            format_func=lambda value: (
                "None" if value == "None" else display_label(value)
            ),
            key=f"patient_overview_color_{metadata_source}",
        )
    with size_choice:
        size_by = st.selectbox(
            "Size by",
            size_options,
            index=0,
            format_func=lambda value: (
                "None" if value == "None" else display_label(value)
            ),
            key=f"patient_overview_size_{metadata_source}",
        )
    patient_order, patient_group_labels = _patient_grouping(
        plot_meta, entity_col, arrange_by
    )
    sample_type_col = _sample_type_column(plot_meta)
    preferred_hover_fields = [
        "sampling_stage",
        "treatment_group",
        "treatment_status",
        "relative_timepoint",
        "drug_auc",
    ]
    hover_cols = [
        field
        for field in dict.fromkeys(
            [
                entity_col,
                sample_col,
                sample_type_col,
                date_col,
                *preferred_hover_fields,
                arrange_by if arrange_by != "None" else None,
                color_by if color_by != "None" else None,
                size_by if size_by != "None" else None,
                *color_options[1:4],
                *size_options[1:4],
            ]
        )
        if field is not None and field in plot_meta.columns
    ]
    fig = build_longitudinal_timeline(
        plot_meta,
        entity_col=entity_col,
        date_col=date_col,
        sample_col=sample_col,
        sample_type_col=sample_type_col,
        color_col=None if color_by == "None" else color_by,
        size_col=None if size_by == "None" else size_by,
        connect_points=display == "Dots + line",
        patient_order=patient_order,
        patient_group_labels=patient_group_labels,
        grouping_title=None if arrange_by == "None" else display_label(arrange_by),
        hover_cols=hover_cols,
    )
    st.plotly_chart(fig, use_container_width=True)
    if skipped_source_fields:
        st.caption(
            "Some clinical fields were unavailable for timeline controls because they "
            "could not be joined without duplicating biological samples."
        )
    missing_dates = pd.to_datetime(plot_meta[date_col], errors="coerce").isna().sum()
    st.caption(
        f"{plot_meta[entity_col].nunique():,} entities · "
        f"{plot_meta[sample_col].nunique():,} biological samples"
        + (
            f" · {missing_dates:,} samples without valid collection dates"
            if missing_dates
            else ""
        )
    )
