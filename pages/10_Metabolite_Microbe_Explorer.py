"""Descriptive explorer for uploaded metabolite-by-microbe experiments."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy.cluster.hierarchy import dendrogram, leaves_list, linkage

from src.components.downloads import download_results
from src.data.loaders import load_dataset_role

st.title("Metabolite-Microbe Explorer")


CANONICAL_COLUMN_ORDER = [
    "metabolite",
    "measurement_value",
    "species_or_strain",
    "connection_id",
    "replicate",
    "sample_name",
]
CANONICAL_COLUMNS = set(CANONICAL_COLUMN_ORDER)


def display_label(value: str) -> str:
    return str(value).replace("_", " ").replace("id", "ID").title()


def load_workspace_dataset() -> dict | None:
    workspace = st.session_state.get("upload_workspace") or {}
    report = workspace.get("validation") or {}
    tables = report.get("tables") or {}
    measurements = tables.get("microbe_metabolite")
    if measurements is None or measurements.empty:
        return None
    dataset_info = workspace.get("dataset_info") or {}
    return {
        "dataset_id": "current_upload",
        "dataset_name": dataset_info.get("dataset_name") or "Current upload",
        "measurements": measurements.copy(),
        "metadata": tables.get("strain_metadata", pd.DataFrame()).copy(),
        "is_temporary": True,
    }


def load_temporary_datasets() -> list[dict]:
    datasets = []
    for record in st.session_state.get("temporary_datasets", []):
        files = record.get("files", {})
        if "microbe_metabolite" not in files:
            continue
        measurements = load_dataset_role(
            record["dataset_path"], files, "microbe_metabolite"
        )
        if measurements.empty:
            continue
        datasets.append(
            {
                "dataset_id": record["dataset_id"],
                "dataset_name": record.get("dataset_name", record["dataset_id"]),
                "measurements": measurements,
                "metadata": load_dataset_role(
                    record["dataset_path"], files, "strain_metadata"
                ),
                "is_temporary": record.get("is_temporary", False),
            }
        )
    return datasets


def compatible_datasets() -> list[dict]:
    datasets = []
    workspace = load_workspace_dataset()
    if workspace is not None:
        datasets.append(workspace)
    datasets.extend(load_temporary_datasets())
    return datasets


def clean_measurements(data: pd.DataFrame) -> pd.DataFrame:
    missing = CANONICAL_COLUMNS - set(data.columns)
    for column in missing:
        data[column] = pd.NA
    result = data[CANONICAL_COLUMN_ORDER].copy()
    result["measurement_value"] = pd.to_numeric(
        result["measurement_value"], errors="coerce"
    )
    result = result.dropna(
        subset=["metabolite", "species_or_strain", "connection_id"]
    ).copy()
    result["metabolite"] = result["metabolite"].astype(str)
    result["species_or_strain"] = result["species_or_strain"].astype(str)
    result["connection_id"] = result["connection_id"].astype(str)
    result["replicate"] = result["replicate"].fillna("Unlabelled replicate").astype(str)
    result["sample_name"] = result["sample_name"].fillna("").astype(str)
    return result


def connected_metadata(measurements: pd.DataFrame, metadata: pd.DataFrame) -> pd.DataFrame:
    if metadata.empty or "connection_id" not in metadata:
        result = measurements.copy()
        result["strain_display"] = result["species_or_strain"]
        return result
    extra_columns = [column for column in metadata.columns if column != "connection_id"]
    if not extra_columns:
        result = measurements.copy()
        result["strain_display"] = result["species_or_strain"]
        return result
    meta = metadata[["connection_id", *extra_columns]].drop_duplicates("connection_id")
    result = measurements.merge(meta, on="connection_id", how="left")
    species_column = next(
        (
            column
            for column in result.columns
            if column != "species_or_strain"
            and column.lower() in {"species", "species_name", "taxon", "organism"}
        ),
        None,
    )
    if species_column:
        species = result[species_column].fillna("").astype(str)
        primary = result["species_or_strain"].astype(str)
        result["strain_display"] = np.where(
            species.str.len().gt(0) & species.ne(primary),
            primary + " - " + species,
            primary,
        )
    else:
        result["strain_display"] = result["species_or_strain"]
    return result


def eligible_filter_columns(data: pd.DataFrame) -> list[str]:
    excluded = CANONICAL_COLUMNS | {"connection_id", "strain_display"}
    fields = []
    for column in data.columns:
        if column in excluded or column.endswith("_unit"):
            continue
        values = data[column].dropna()
        if values.empty or values.nunique() <= 1:
            continue
        if "id" in column.lower() and values.nunique() > 20:
            continue
        if pd.api.types.is_numeric_dtype(values):
            fields.append(column)
        elif "date" in column.lower():
            fields.append(column)
        elif values.nunique() <= 30:
            fields.append(column)
    return fields


def apply_metadata_filters(data: pd.DataFrame, fields: list[str]) -> tuple[pd.DataFrame, dict]:
    if not fields:
        st.info("Connected metadata is not available for filtering.")
        return data.copy(), {}

    selected_fields = st.multiselect(
        "Metadata filters",
        fields,
        key="mm_filter_fields",
        help="Filters apply to all visualizations below.",
    )
    filtered = data.copy()
    filters = {}
    if selected_fields:
        for offset in range(0, len(selected_fields), 3):
            columns = st.columns(3)
            for container, field in zip(columns, selected_fields[offset : offset + 3]):
                series = data[field]
                with container:
                    if pd.api.types.is_numeric_dtype(series):
                        values = pd.to_numeric(series, errors="coerce").dropna()
                        if values.empty or values.min() == values.max():
                            continue
                        selected = st.slider(
                            display_label(field),
                            min_value=float(values.min()),
                            max_value=float(values.max()),
                            value=(float(values.min()), float(values.max())),
                            key=f"mm_filter_{field}",
                        )
                        numeric = pd.to_numeric(filtered[field], errors="coerce")
                        filtered = filtered[numeric.between(selected[0], selected[1])]
                        filters[field] = selected
                    elif "date" in field.lower():
                        dates = pd.to_datetime(series, errors="coerce").dropna()
                        if dates.empty:
                            continue
                        selected = st.date_input(
                            display_label(field),
                            value=(dates.min().date(), dates.max().date()),
                            key=f"mm_filter_{field}",
                        )
                        if isinstance(selected, tuple) and len(selected) == 2:
                            parsed = pd.to_datetime(filtered[field], errors="coerce")
                            low = pd.to_datetime(selected[0])
                            high = pd.to_datetime(selected[1])
                            filtered = filtered[parsed.between(low, high)]
                            filters[field] = [str(selected[0]), str(selected[1])]
                    else:
                        options = sorted(series.dropna().astype(str).unique())
                        selected = st.multiselect(
                            display_label(field),
                            options,
                            default=options,
                            key=f"mm_filter_{field}",
                        )
                        filtered = filtered[filtered[field].astype(str).isin(selected)]
                        if len(selected) != len(options):
                            filters[field] = selected
    return filtered, filters


def cohort_text(data: pd.DataFrame) -> str:
    replicate_samples = data[["strain_display", "replicate"]].drop_duplicates()
    return (
        f"**Analysis cohort:** {data['strain_display'].nunique():,} strains · "
        f"{data['metabolite'].nunique():,} metabolites · "
        f"{len(replicate_samples):,} replicate samples"
    )


def aggregate_measurements(
    data: pd.DataFrame, method: str = "Mean"
) -> pd.DataFrame:
    summary = (
        data.dropna(subset=["measurement_value"])
        .groupby(["metabolite", "strain_display"], as_index=False)
        .agg(
            measurement_value=(
                "measurement_value",
                "median" if method == "Median" else "mean",
            ),
            replicate_count=("measurement_value", "count"),
        )
    )
    return summary


def limit_categories(
    data: pd.DataFrame,
    category_col: str,
    value_col: str,
    mode: str,
    selected: list[str] | None,
    top_n: int,
) -> pd.DataFrame:
    if mode == "Selected" and selected:
        return data[data[category_col].isin(selected)].copy()
    if mode == "Top N":
        top = (
            data.groupby(category_col)[value_col]
            .median()
            .sort_values(ascending=False)
            .head(top_n)
            .index
        )
        return data[data[category_col].isin(top)].copy()
    return data.copy()


def sort_categories(data: pd.DataFrame, category_col: str, value_col: str, sort: str) -> list[str]:
    if sort == "Measurement ascending":
        return data.groupby(category_col)[value_col].median().sort_values().index.tolist()
    if sort == "Measurement descending":
        return (
            data.groupby(category_col)[value_col]
            .median()
            .sort_values(ascending=False)
            .index.tolist()
        )
    return sorted(data[category_col].dropna().astype(str).unique())


def heatmap_matrix(data: pd.DataFrame, method: str) -> pd.DataFrame:
    summary = aggregate_measurements(data, method)
    return summary.pivot(
        index="metabolite", columns="strain_display", values="measurement_value"
    )


def transformed_matrix(matrix: pd.DataFrame, view: str) -> pd.DataFrame:
    if view == "Log-transformed":
        positive = matrix.where(matrix >= 0)
        return np.log10(positive + 1)
    if view == "Metabolite-wise scaled (z-score)":
        means = matrix.mean(axis=1, skipna=True)
        stds = matrix.std(axis=1, skipna=True).replace(0, np.nan)
        return matrix.sub(means, axis=0).div(stds, axis=0)
    return matrix.copy()


def clustering_input(matrix: pd.DataFrame, axis: int) -> tuple[np.ndarray, list[str]]:
    working = matrix.copy()
    fill_value = working.stack().median()
    if pd.isna(fill_value):
        fill_value = 0
    working = working.fillna(fill_value)
    values = working.to_numpy() if axis == 0 else working.T.to_numpy()
    labels = working.index.tolist() if axis == 0 else working.columns.tolist()
    return values, labels


def clustered_order(matrix: pd.DataFrame, axis: int) -> tuple[list[str], np.ndarray | None]:
    if matrix.shape[axis] <= 1:
        labels = matrix.index.tolist() if axis == 0 else matrix.columns.tolist()
        return labels, None
    values, labels = clustering_input(matrix, axis)
    try:
        tree = linkage(values, method="average", metric="euclidean")
        return [labels[index] for index in leaves_list(tree)], tree
    except Exception:
        return labels, None


def dendrogram_segments(tree: np.ndarray | None) -> tuple[list[list[float]], list[list[float]]]:
    if tree is None:
        return [], []
    try:
        layout = dendrogram(tree, no_plot=True)
    except Exception:
        return [], []
    return layout["icoord"], layout["dcoord"]


def clustered_heatmap_figure(
    matrix: pd.DataFrame,
    *,
    view: str,
    palette: str,
    cluster_strains: bool,
    cluster_metabolites: bool,
) -> go.Figure:
    row_order, row_tree = clustered_order(matrix, axis=0) if cluster_metabolites else (matrix.index.tolist(), None)
    col_order, col_tree = clustered_order(matrix, axis=1) if cluster_strains else (matrix.columns.tolist(), None)
    ordered = matrix.loc[row_order, col_order]

    has_top = cluster_strains and col_tree is not None
    has_left = cluster_metabolites and row_tree is not None
    heatmap_kwargs = {}
    if view == "Metabolite-wise scaled (z-score)":
        heatmap_kwargs.update(zmid=0)
    heatmap = go.Heatmap(
        z=ordered.to_numpy(),
        x=ordered.columns,
        y=ordered.index,
        colorscale=palette,
        colorbar=dict(title=view),
        hovertemplate="Metabolite: %{y}<br>Strain: %{x}<br>Value: %{z}<extra></extra>",
        **heatmap_kwargs,
    )

    if not has_top and not has_left:
        fig = go.Figure(heatmap)
        fig.update_layout(
            height=max(420, 24 * len(ordered.index) + 120),
            margin=dict(l=8, r=8, t=12, b=80),
        )
        fig.update_xaxes(tickangle=45)
        return fig

    if has_top and has_left:
        fig = make_subplots(
            rows=2,
            cols=2,
            row_heights=[0.22, 0.78],
            column_widths=[0.18, 0.82],
            horizontal_spacing=0.01,
            vertical_spacing=0.01,
            specs=[[None, {"type": "scatter"}], [{"type": "scatter"}, {"type": "heatmap"}]],
        )
        heatmap_position = (2, 2)
        top_position = (1, 2)
        left_position = (2, 1)
    elif has_top:
        fig = make_subplots(
            rows=2,
            cols=1,
            row_heights=[0.22, 0.78],
            vertical_spacing=0.01,
            specs=[[{"type": "scatter"}], [{"type": "heatmap"}]],
        )
        heatmap_position = (2, 1)
        top_position = (1, 1)
        left_position = None
    else:
        fig = make_subplots(
            rows=1,
            cols=2,
            column_widths=[0.18, 0.82],
            horizontal_spacing=0.01,
            specs=[[{"type": "scatter"}, {"type": "heatmap"}]],
        )
        heatmap_position = (1, 2)
        top_position = None
        left_position = (1, 1)

    if has_top:
        icoord, dcoord = dendrogram_segments(col_tree)
        for x, y in zip(icoord, dcoord):
            fig.add_trace(
                go.Scatter(x=x, y=y, mode="lines", line=dict(color="#475569", width=1), showlegend=False, hoverinfo="skip"),
                row=top_position[0],
                col=top_position[1],
            )
        fig.update_xaxes(visible=False, row=top_position[0], col=top_position[1])
        fig.update_yaxes(visible=False, row=top_position[0], col=top_position[1])

    if has_left:
        icoord, dcoord = dendrogram_segments(row_tree)
        for y, x in zip(icoord, dcoord):
            fig.add_trace(
                go.Scatter(x=x, y=y, mode="lines", line=dict(color="#475569", width=1), showlegend=False, hoverinfo="skip"),
                row=left_position[0],
                col=left_position[1],
            )
        fig.update_xaxes(visible=False, autorange="reversed", row=left_position[0], col=left_position[1])
        fig.update_yaxes(visible=False, row=left_position[0], col=left_position[1])

    fig.add_trace(heatmap, row=heatmap_position[0], col=heatmap_position[1])
    fig.update_layout(
        height=max(460, 26 * len(ordered.index) + (110 if has_top else 80)),
        margin=dict(l=8, r=8, t=12, b=80),
        showlegend=False,
    )
    fig.update_xaxes(tickangle=45, row=heatmap_position[0], col=heatmap_position[1])
    return fig


def replicate_qc_table(data: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (metabolite, strain), group in data.groupby(["metabolite", "strain_display"]):
        values = pd.to_numeric(group["measurement_value"], errors="coerce").dropna()
        replicate_values = ", ".join(f"{value:.4g}" for value in values.tolist())
        mean = values.mean() if len(values) else np.nan
        sd = values.std(ddof=1) if len(values) >= 2 else np.nan
        cv_percent = (
            (sd / abs(mean)) * 100
            if len(values) >= 2 and pd.notna(mean) and abs(mean) >= 1e-12
            else np.nan
        )
        rows.append(
            {
                "metabolite": metabolite,
                "strain_display": strain,
                "replicate_values": replicate_values,
                "mean": mean,
                "sd": sd,
                "cv_percent": cv_percent,
                "replicate_count": len(values),
            }
        )
    return pd.DataFrame(rows)


def qc_heatmap_figure(qc: pd.DataFrame, metric_col: str, metric_label: str, threshold: float | None) -> go.Figure:
    matrix = qc.pivot(index="metabolite", columns="strain_display", values=metric_col)
    hover = qc.pivot(index="metabolite", columns="strain_display", values="replicate_values").reindex(index=matrix.index, columns=matrix.columns)
    mean = qc.pivot(index="metabolite", columns="strain_display", values="mean").reindex(index=matrix.index, columns=matrix.columns)
    sd = qc.pivot(index="metabolite", columns="strain_display", values="sd").reindex(index=matrix.index, columns=matrix.columns)
    cv = qc.pivot(index="metabolite", columns="strain_display", values="cv_percent").reindex(index=matrix.index, columns=matrix.columns)
    custom = np.stack([hover.to_numpy(), mean.to_numpy(), sd.to_numpy(), cv.to_numpy()], axis=-1)
    fig = go.Figure(
        go.Heatmap(
            z=matrix.to_numpy(),
            x=matrix.columns,
            y=matrix.index,
            colorscale="YlOrRd" if metric_col == "cv_percent" else "Viridis",
            colorbar=dict(title=f"Lower variability <- {metric_label} -> Higher variability"),
            customdata=custom,
            hovertemplate=(
                "Metabolite: %{y}<br>Strain: %{x}<br>"
                "Replicate values: %{customdata[0]}<br>"
                "Mean: %{customdata[1]:.4g}<br>SD: %{customdata[2]:.4g}<br>"
                "CV (%): %{customdata[3]:.3g}<extra></extra>"
            ),
        )
    )
    if threshold is not None:
        flagged = qc[qc[metric_col] > threshold]
        fig.add_trace(
            go.Scatter(
                x=flagged["strain_display"],
                y=flagged["metabolite"],
                mode="markers",
                marker=dict(symbol="x", size=9, color="#0f172a", line=dict(width=1)),
                name=f">{threshold:g}% CV",
                hoverinfo="skip",
            )
        )
    fig.update_layout(
        height=max(440, 26 * matrix.shape[0] + 120),
        margin=dict(l=8, r=8, t=16, b=80),
    )
    fig.update_xaxes(tickangle=45)
    return fig


def download_table(
    dataset_id: str,
    analysis: str,
    selection: str,
    data: pd.DataFrame,
    key: str,
    matrix: pd.DataFrame | None = None,
    parameters: dict | None = None,
) -> None:
    download_results(
        dataset_id=dataset_id,
        analysis=analysis,
        selection=selection,
        displayed=data,
        matrix=matrix,
        parameters=parameters,
        key=key,
    )


datasets = compatible_datasets()
if not datasets:
    st.info(
        "No compatible microbe-metabolite dataset is loaded. Upload a "
        "Microbe-metabolite experiment in Upload & Explore, then return here."
    )
    st.page_link("pages/2_Upload_And_Explore.py", label="Open Upload & Explore")
    st.stop()

dataset_lookup = {dataset["dataset_id"]: dataset for dataset in datasets}
selected_dataset_id = st.selectbox(
    "Dataset",
    list(dataset_lookup),
    format_func=lambda key: dataset_lookup[key]["dataset_name"],
    key="mm_dataset",
)
dataset = dataset_lookup[selected_dataset_id]
measurements = clean_measurements(dataset["measurements"])
data = connected_metadata(measurements, dataset["metadata"])

st.subheader("Filter samples for analysis")
eligible_filters = eligible_filter_columns(data)
filtered, active_filters = apply_metadata_filters(data, eligible_filters)

valid_measurements = filtered.dropna(subset=["measurement_value"]).copy()
if valid_measurements.empty:
    st.warning("Filtering left no usable metabolite measurements.")
    st.stop()

st.markdown(cohort_text(valid_measurements))

metabolites = sorted(valid_measurements["metabolite"].unique())
strains = sorted(valid_measurements["strain_display"].unique())

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Metabolite across strains",
        "Strain metabolite profile",
        "Heatmap",
        "Replicate QC",
    ]
)

with tab1:
    c1, c2, c3, c4 = st.columns([2, 1.2, 1.6, 1])
    metabolite = c1.selectbox("Metabolite", metabolites, key="mm_t1_metabolite")
    strain_mode = c2.radio(
        "Strains", ["All", "Selected", "Top N"], horizontal=True, key="mm_t1_mode"
    )
    sort = c3.selectbox(
        "Sort",
        ["Name order", "Measurement ascending", "Measurement descending"],
        key="mm_t1_sort",
    )
    selected_strains = None
    top_n = len(strains)
    if strain_mode == "Selected":
        selected_strains = st.multiselect(
            "Selected strains",
            strains,
            default=strains[: min(12, len(strains))],
            key="mm_t1_selected",
        )
    elif strain_mode == "Top N":
        top_n = c4.number_input(
            "Top N", min_value=1, max_value=max(1, len(strains)), value=min(20, len(strains)), key="mm_t1_topn"
        )

    plot_data = valid_measurements[valid_measurements["metabolite"] == metabolite]
    plot_data = limit_categories(
        plot_data,
        "strain_display",
        "measurement_value",
        strain_mode,
        selected_strains,
        int(top_n),
    )
    order = sort_categories(plot_data, "strain_display", "measurement_value", sort)
    fig = px.box(
        plot_data,
        x="strain_display",
        y="measurement_value",
        points="all",
        category_orders={"strain_display": order},
        hover_data=["replicate", "sample_name", "connection_id"],
        labels={"strain_display": "Strain/species", "measurement_value": "Measurement value"},
    )
    fig.update_layout(height=520, margin=dict(l=8, r=8, t=24, b=120), showlegend=False)
    fig.update_xaxes(tickangle=45)
    st.plotly_chart(fig, use_container_width=True)
    download_table(
        dataset["dataset_id"],
        "metabolite_across_strains",
        metabolite,
        plot_data,
        "mm_t1_download",
        parameters={"filters": active_filters, "sort": sort, "strain_mode": strain_mode},
    )

with tab2:
    c1, c2, c3, c4 = st.columns([2, 1.2, 1.6, 1])
    strain = c1.selectbox("Strain/species", strains, key="mm_t2_strain")
    metabolite_mode = c2.radio(
        "Metabolites", ["All", "Selected", "Top N"], horizontal=True, key="mm_t2_mode"
    )
    sort = c3.selectbox(
        "Sort",
        ["Name order", "Measurement ascending", "Measurement descending"],
        key="mm_t2_sort",
    )
    selected_metabolites = None
    top_n = len(metabolites)
    if metabolite_mode == "Selected":
        selected_metabolites = st.multiselect(
            "Selected metabolites",
            metabolites,
            default=metabolites[: min(12, len(metabolites))],
            key="mm_t2_selected",
        )
    elif metabolite_mode == "Top N":
        top_n = c4.number_input(
            "Top N", min_value=1, max_value=max(1, len(metabolites)), value=min(20, len(metabolites)), key="mm_t2_topn"
        )

    plot_data = valid_measurements[valid_measurements["strain_display"] == strain]
    plot_data = limit_categories(
        plot_data,
        "metabolite",
        "measurement_value",
        metabolite_mode,
        selected_metabolites,
        int(top_n),
    )
    order = sort_categories(plot_data, "metabolite", "measurement_value", sort)
    fig = px.box(
        plot_data,
        x="metabolite",
        y="measurement_value",
        points="all",
        category_orders={"metabolite": order},
        hover_data=["replicate", "sample_name", "connection_id"],
        labels={"metabolite": "Metabolite", "measurement_value": "Measurement value"},
    )
    fig.update_layout(
        height=520,
        margin=dict(l=8, r=8, t=24, b=120),
        showlegend=False,
    )
    fig.update_xaxes(tickangle=45)
    st.plotly_chart(fig, use_container_width=True)
    download_table(
        dataset["dataset_id"],
        "strain_metabolite_profile",
        strain,
        plot_data,
        "mm_t2_download",
        parameters={"filters": active_filters, "sort": sort, "metabolite_mode": metabolite_mode},
    )

with tab3:
    c1, c2, c3, c4 = st.columns([1.7, 1, 1, 1.2])
    view = c1.selectbox(
        "Display values",
        ["Raw", "Log-transformed", "Metabolite-wise scaled (z-score)"],
        key="mm_t3_view",
    )
    cluster_strains = c2.checkbox("Cluster strains", value=False, key="mm_t3_cluster_strains")
    cluster_metabolites = c3.checkbox(
        "Cluster metabolites", value=False, key="mm_t3_cluster_metabolites"
    )
    default_palette = "RdBu" if view == "Metabolite-wise scaled (z-score)" else "Viridis"
    palette = c4.selectbox(
        "Color palette",
        ["Viridis", "RdBu", "Blue-Red", "Plasma"],
        index=["Viridis", "RdBu", "Blue-Red", "Plasma"].index(default_palette),
        key=f"mm_t3_palette_{view}",
    )
    palette_map = {"Blue-Red": "Bluered", "RdBu": "RdBu", "Viridis": "Viridis", "Plasma": "Plasma"}
    with st.expander("How are heatmap values and clustering calculated?", expanded=False):
        st.write(
            "**Raw:** measured concentration/intensity in the original scale. "
            "**Log-transformed:** log10(value + 1) for positive measurements, useful "
            "for compressing large differences. **Metabolite-wise scaled (z-score):** "
            "each metabolite is standardized across strains; positive values are above "
            "that metabolite's average and negative values are below it."
        )
        st.write(
            "Clustering groups similar profiles and reorders the heatmap. The "
            "dendrogram shows the hierarchical relationships. This prototype uses "
            "Euclidean distance with average linkage; missing values are filled with "
            "the matrix median for clustering order only."
        )
    aggregate = "Mean"
    raw_matrix = heatmap_matrix(valid_measurements, aggregate)
    matrix = transformed_matrix(raw_matrix, view)
    fig = clustered_heatmap_figure(
        matrix,
        view=view,
        palette=palette_map[palette],
        cluster_strains=cluster_strains,
        cluster_metabolites=cluster_metabolites,
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Missing values remain missing. Log-transformed and z-score scaled "
        "views affect this heatmap only."
    )
    download_table(
        dataset["dataset_id"],
        "metabolite_microbe_heatmap",
        view,
        matrix.reset_index(),
        "mm_t3_download",
        matrix=matrix,
        parameters={
            "filters": active_filters,
            "aggregation": aggregate,
            "view": view,
            "cluster_strains": cluster_strains,
            "cluster_metabolites": cluster_metabolites,
        },
    )

with tab4:
    c1, c2, c3 = st.columns([1, 2, 1])
    metric = c1.radio("Metric", ["CV (%)", "SD"], horizontal=True, key="mm_t4_metric")
    metabolite_choice = c2.selectbox(
        "Metabolite", ["All metabolites", *metabolites], key="mm_t4_metabolite"
    )
    threshold = None
    if metric == "CV (%)":
        threshold = c3.number_input(
            "Higher-variability threshold",
            min_value=0.0,
            value=20.0,
            step=1.0,
            key="mm_t4_cv_threshold",
        )

    qc = replicate_qc_table(valid_measurements)
    metric_col = "cv_percent" if metric == "CV (%)" else "sd"
    metric_label = "CV (%)" if metric == "CV (%)" else "SD"

    with st.expander("How is replicate variability calculated?", expanded=False):
        st.write(
            "**CV (%)** expresses replicate variation relative to the mean measurement. "
            "**SD** shows the absolute spread between replicate measurements in the "
            "original measurement units. The default 20% CV threshold highlights "
            "measurements for review and is not a universal pass/fail standard. With "
            "two replicates, these metrics are descriptive QC indicators."
        )

    if metric == "CV (%)":
        usable = qc["cv_percent"].notna()
        flagged = qc["cv_percent"] > threshold
        st.markdown(
            f"**{int(flagged.sum()):,} of {int(usable.sum()):,} measurements show higher replicate variability**"
        )
        st.caption(f"Higher variability: CV > {threshold:g}%")

    if metabolite_choice == "All metabolites":
        plot_data = qc.copy()
        fig = qc_heatmap_figure(
            plot_data,
            metric_col,
            metric_label,
            threshold if metric == "CV (%)" else None,
        )
        st.plotly_chart(fig, use_container_width=True)
        download_selection = f"all_{metric_label}"
    else:
        plot_data = qc[qc["metabolite"] == metabolite_choice].copy()
        plot_data = plot_data.sort_values(metric_col)
        available = plot_data.dropna(subset=[metric_col])
        if available.empty:
            st.info(
                "Variability is unavailable because fewer than two valid replicate "
                "measurements are present per strain or the mean is near zero for CV."
            )
        else:
            fig = px.bar(
                available,
                x="strain_display",
                y=metric_col,
                hover_data=[
                    "replicate_values",
                    "mean",
                    "sd",
                    "cv_percent",
                    "replicate_count",
                ],
                labels={"strain_display": "Strain/species", metric_col: metric_label},
            )
            if metric == "CV (%)":
                fig.add_hline(
                    y=threshold,
                    line_dash="dash",
                    line_color="#dc2626",
                    annotation_text=f"CV > {threshold:g}%",
                    annotation_position="top left",
                )
            fig.update_layout(
                height=460,
                margin=dict(l=8, r=8, t=24, b=120),
                showlegend=False,
            )
            fig.update_xaxes(tickangle=45)
            st.plotly_chart(fig, use_container_width=True)
        download_selection = f"{metabolite_choice}_{metric_label}"

    download_table(
        dataset["dataset_id"],
        "replicate_qc",
        download_selection,
        plot_data,
        "mm_t4_download",
        parameters={
            "filters": active_filters,
            "metabolite": metabolite_choice,
            "metric": metric,
            "higher_variability_threshold": threshold,
        },
    )
