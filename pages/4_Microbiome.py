"""Compact, metadata-driven microbiome analysis workspace."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import f_oneway, kruskal, mannwhitneyu, ttest_ind

from src.analysis.diversity import alpha_diversity
from src.analysis.ordination import pcoa_with_distance, pca_result
from src.components.downloads import download_results
from src.components.dataset_selector import (
    analysis_dataset_selector,
    sequencing_role_selector,
)
from src.data.loaders import load_dataset_matrix, load_dataset_role
from src.components.metadata_filters import apply_metadata_filters
from src.data.metadata_semantics import display_label as _display_label
from src.services.exports import (
    build_analysis_metadata,
)
from src.visualization.ordination_plots import (
    ordination_missing_metadata_caption,
    ordination_metadata_availability,
    ordination_scatter_figure,
)

st.title("Microbiome")


ANALYSIS_DESCRIPTIONS = {
    "Alpha diversity": (
        "Measures microbial diversity within each sample. Outputs: diversity values, "
        "grouped visualization, and optional group comparisons."
    ),
    "Beta diversity / Ordination": (
        "Compares overall microbiome composition between samples. Outputs: PCoA or "
        "PCA scores, ordination plots, and explained variance."
    ),
    "Taxonomic composition": (
        "Shows the relative contribution of microbial taxa across samples or metadata groups."
    ),
}


@st.cache_data(show_spinner=False)
def cached_alpha(data: pd.DataFrame) -> pd.DataFrame:
    return alpha_diversity(data)


@st.cache_data(show_spinner=False)
def cached_pcoa(
    data: pd.DataFrame, metric: str, transform: str | None, n_components: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    return pcoa_with_distance(data, metric, transform, n_components)


@st.cache_data(show_spinner=False)
def cached_pca(
    data: pd.DataFrame, transform: str, n_components: int
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str]]:
    return pca_result(data, transform, n_components)


def _sample_id_column(data: pd.DataFrame) -> pd.DataFrame:
    """Keep sample_id as a normal column, never both index and column."""
    result = data.copy()
    index_names = set(result.index.names)
    if "sample_id" in result.columns:
        if "sample_id" in index_names:
            return result.reset_index(drop=True)
        return result
    if "sample_id" in index_names:
        return result.reset_index()
    return result


def _load_metadata(dataset: dict) -> pd.DataFrame:
    metadata = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "sample_metadata"
    ).copy()
    if metadata.empty or "sample_id" not in metadata:
        return pd.DataFrame(columns=["sample_id"])

    clinical = load_dataset_role(
        dataset["dataset_path"], dataset["files"], "clinical_metadata"
    )
    if not clinical.empty and "sample_id" in clinical:
        extra = [
            column
            for column in clinical.columns
            if column not in metadata.columns or column == "sample_id"
        ]
        metadata = metadata.merge(
            clinical[extra].drop_duplicates("sample_id"),
            on="sample_id",
            how="left",
        )
    if "treatment" in metadata.columns and "treatment_id" not in metadata.columns:
        metadata["treatment_id"] = metadata["treatment"]
    return _sample_id_column(metadata)


def _selected_metadata(dataset: dict, metadata: pd.DataFrame) -> pd.DataFrame:
    selected_dataset_id = st.session_state.get("selected_dataset_id")
    selected_sample_ids = st.session_state.get("selected_sample_ids")
    if (
        selected_sample_ids
        and selected_dataset_id == dataset.get("dataset_id")
        and "sample_id" in metadata
    ):
        return metadata[
            metadata.sample_id.astype(str).isin(map(str, selected_sample_ids))
        ].copy()
    return metadata.copy()


def _eligible_metadata(metadata: pd.DataFrame) -> list[str]:
    excluded = {
        "sample_id",
        "pat_id",
        "patient_id",
        "stool_sample_id",
        "experiment_id",
        "replicate",
        "pair_id",
    }
    eligible = []
    for column in metadata.columns:
        if column in excluded or "date" in column.lower() or "time" in column.lower():
            continue
        series = metadata[column].dropna()
        if series.empty or series.nunique() < 2:
            continue
        if series.nunique() > min(20, max(10, int(len(metadata) * 0.5))):
            continue
        if pd.api.types.is_numeric_dtype(series) and series.nunique() > 12:
            continue
        eligible.append(column)
    return eligible


def _ordination_metadata_fields(metadata: pd.DataFrame) -> list[str]:
    excluded = {
        "sample_id",
        "pat_id",
        "patient_id",
        "stool_sample_id",
        "experiment_id",
        "pair_id",
    }
    fields = []
    for column in metadata.columns:
        if column in excluded or column.endswith("_unit"):
            continue
        if "date" in column.lower() or "time" in column.lower():
            continue
        series = metadata[column].dropna()
        if series.empty or series.nunique() < 2:
            continue
        if "id" in column.lower() and series.nunique() > 20:
            continue
        fields.append(column)
    return fields


def _taxonomy_levels(taxonomy: pd.DataFrame) -> list[str]:
    if taxonomy.empty or "feature_id" not in taxonomy:
        return []
    levels = []
    for column in taxonomy.columns:
        if column == "feature_id":
            continue
        values = taxonomy[column].dropna().astype(str)
        if values.empty or values.nunique() < 2:
            continue
        if not values.str.lower().isin({"not provided", "unknown", "nan"}).all():
            levels.append(column)
    return levels


def _aggregate_taxonomy(
    abundance: pd.DataFrame, taxonomy: pd.DataFrame, level: str | None
) -> pd.DataFrame:
    if not level or level == "Feature / ASV" or taxonomy.empty:
        return abundance
    if level not in taxonomy or "feature_id" not in taxonomy:
        return abundance
    annotated = abundance.merge(
        taxonomy[["feature_id", level]], on="feature_id", how="left"
    )
    annotated[level] = annotated[level].fillna("Unassigned")
    return (
        annotated.groupby(["sample_id", level], as_index=False)["value"]
        .sum()
        .rename(columns={level: "feature_id"})
    )


def _default_group(fields: list[str]) -> str | None:
    for preferred in (
        "treatment_id",
        "treatment",
        "experimental_group",
        "sampling_stage",
        "diagnosis",
    ):
        if preferred in fields:
            return preferred
    return None


def _plot_metadata_options(fields: list[str]) -> list[str]:
    return ["None", *fields]


def _metadata_value(metadata: pd.DataFrame, field: str | None) -> str | None:
    return field if field and field != "None" and field in metadata.columns else None


def _alpha_test(
    values: pd.DataFrame, metric: str, group_field: str
) -> tuple[str, float] | None:
    grouped = [
        group[metric].dropna().to_numpy() for _, group in values.groupby(group_field)
    ]
    grouped = [group for group in grouped if len(group) >= 2]
    if len(grouped) < 2:
        return None
    if len(grouped) == 2:
        stat, p_value = mannwhitneyu(grouped[0], grouped[1], alternative="two-sided")
        return "Mann–Whitney", float(p_value)
    stat, p_value = kruskal(*grouped)
    return "Kruskal–Wallis", float(p_value)


dataset = analysis_dataset_selector({"microbiome"}, "micro_dataset")
dataset_id = dataset["dataset_id"]
project_id = dataset.get("project_id", "")
sequencing_role = sequencing_role_selector(dataset, "micro_sequencing_role")
metadata = _load_metadata(dataset)
micro = load_dataset_matrix(dataset["dataset_path"], dataset["files"], sequencing_role)
taxonomy = load_dataset_role(dataset["dataset_path"], dataset["files"], "taxonomy")
selected_metadata = _selected_metadata(dataset, metadata)
selected_metadata = _sample_id_column(selected_metadata)
selected_ids = (
    set(selected_metadata.sample_id.astype(str))
    if "sample_id" in selected_metadata
    else set()
)
micro = _sample_id_column(micro)
micro = micro[micro.sample_id.astype(str).isin(selected_ids)]

if micro.empty:
    st.warning("No microbiome samples match the active cohort.")
    st.stop()

base_sample_total = selected_metadata.sample_id.nunique()
st.caption(f"{project_id} · {dataset.get('dataset_name', 'Selected dataset')}")
selected_metadata, active_filters = apply_metadata_filters(
    selected_metadata, "micro_analysis", True
)
cohort_ids = set(selected_metadata.sample_id.astype(str))
micro = micro[micro.sample_id.astype(str).isin(cohort_ids)]

if micro.empty:
    st.warning("No microbiome samples match the active filters.")
    st.stop()

total_samples = base_sample_total
selected_samples = micro.sample_id.nunique()
feature_count = micro.feature_id.nunique()
cohort_text = (
    f"{selected_samples:,} selected samples · {feature_count:,} microbial features"
    if selected_samples == total_samples
    else f"{selected_samples:,} of {total_samples:,} samples selected · {feature_count:,} microbial features"
)
st.markdown(f"**{cohort_text}**")

metadata_fields = _eligible_metadata(selected_metadata)
ordination_metadata_fields = _ordination_metadata_fields(selected_metadata)
taxonomy_fields = _taxonomy_levels(taxonomy)

overview_tab, preprocessing_tab, alpha_tab, beta_tab, composition_tab = st.tabs(
    [
        "Overview",
        "Preprocessing",
        "Alpha diversity",
        "Beta diversity",
        "Taxonomic composition",
    ]
)

with overview_tab:
    st.markdown("**Microbiome dataset summary**")
    metrics = st.columns(4)
    metrics[0].metric("Selected samples", f"{selected_samples:,}")
    metrics[1].metric("Total samples", f"{total_samples:,}")
    metrics[2].metric("Microbial features", f"{feature_count:,}")
    metrics[3].metric("Taxonomy levels", f"{len(taxonomy_fields):,}")

    overview_rows = [
        {"Field": "Dataset", "Value": dataset.get("dataset_name", "Selected dataset")},
        {"Field": "Project", "Value": project_id or "Not specified"},
        {"Field": "Data layer", "Value": sequencing_role},
        {
            "Field": "Taxonomy / feature annotation",
            "Value": ", ".join(_display_label(level) for level in taxonomy_fields)
            if taxonomy_fields
            else "Not available",
        },
        {
            "Field": "Metadata fields available for ordination annotation",
            "Value": f"{len(ordination_metadata_fields):,}",
        },
    ]
    st.dataframe(pd.DataFrame(overview_rows), use_container_width=True, hide_index=True)

with preprocessing_tab:
    st.info("Microbiome preprocessing options will be available here.")

with alpha_tab:
    st.caption(ANALYSIS_DESCRIPTIONS["Alpha diversity"])
    alpha = _sample_id_column(cached_alpha(micro)).merge(
        _sample_id_column(selected_metadata), on="sample_id", how="left"
    )
    group_default = _default_group(metadata_fields)
    default_group_index = (
        0 if group_default is None else metadata_fields.index(group_default) + 1
    )
    control_cols = st.columns(3)
    metric = control_cols[0].selectbox(
        "Metric", ["Shannon", "Simpson", "Observed taxa"], key="micro_alpha_metric"
    )
    group_choice = control_cols[1].selectbox(
        "Visualize by",
        _plot_metadata_options(metadata_fields),
        index=default_group_index,
        format_func=lambda value: "None" if value == "None" else _display_label(value),
        key="micro_alpha_group",
    )
    style = control_cols[2].selectbox(
        "Plot style",
        ["Points", "Box plot + points", "Violin + points"],
        index=1 if group_choice != "None" else 0,
        key="micro_alpha_style",
    )
    group_field = _metadata_value(selected_metadata, group_choice)
    if group_field:
        alpha = alpha.dropna(subset=[group_field])
        if style == "Points":
            figure = px.strip(
                alpha,
                x=group_field,
                y=metric,
                color=group_field,
                hover_data=["sample_id"],
                title=f"{metric} diversity by {_display_label(group_field)}",
            )
        elif style == "Violin + points":
            figure = go.Figure()
            palette = px.colors.qualitative.Set2
            group_names = []
            for index, (group_name, group_data) in enumerate(
                alpha.groupby(group_field, sort=False)
            ):
                color = palette[index % len(palette)]
                group_names.append(str(group_name))
                x_position = index
                figure.add_trace(
                    go.Violin(
                        x=[x_position] * len(group_data),
                        y=group_data[metric],
                        name=str(group_name),
                        points=False,
                        box_visible=True,
                        line_color=color,
                        fillcolor=(
                            color.replace("rgb", "rgba")
                            if color.startswith("rgb")
                            else color
                        ),
                        opacity=0.8,
                        hoverinfo="skip",
                    )
                )
                # Render points after the violin body so the translucent fill
                # cannot hide individual samples. Numeric x positions let us
                # apply controlled jitter while retaining categorical labels.
                rng = np.random.default_rng(index + 7919)
                jitter = rng.uniform(-0.16, 0.16, len(group_data))
                figure.add_trace(
                    go.Scatter(
                        x=x_position + jitter,
                        y=group_data[metric],
                        mode="markers",
                        name=f"{group_name} samples",
                        marker={
                            "color": color,
                            "size": 7,
                            "line": {"color": "white", "width": 0.7},
                        },
                        customdata=group_data[["sample_id"]],
                        hovertemplate=(
                            f"{_display_label(group_field)}: {group_name}<br>"
                            f"{metric}: %{{y:.3f}}<br>sample_id: %{{customdata[0]}}<extra></extra>"
                        ),
                        showlegend=False,
                    )
                )
            figure.update_layout(
                title=f"{metric} diversity by {_display_label(group_field)}",
                xaxis_title=_display_label(group_field),
                yaxis_title=metric,
                xaxis={
                    "tickmode": "array",
                    "tickvals": list(range(len(group_names))),
                    "ticktext": group_names,
                },
            )
        else:
            figure = go.Figure()
            palette = px.colors.qualitative.Set2
            for index, (group_name, group_data) in enumerate(
                alpha.groupby(group_field, sort=False)
            ):
                figure.add_trace(
                    go.Box(
                        x=[group_name] * len(group_data),
                        y=group_data[metric],
                        name=str(group_name),
                        boxpoints="all",
                        jitter=0.35,
                        pointpos=0,
                        marker={"color": palette[index % len(palette)], "size": 6},
                        line={"color": palette[index % len(palette)]},
                        customdata=group_data[["sample_id"]],
                        hovertemplate=(
                            f"{_display_label(group_field)}: %{{x}}<br>"
                            f"{metric}: %{{y:.3f}}<br>sample_id: %{{customdata[0]}}<extra></extra>"
                        ),
                    )
                )
            figure.update_layout(
                title=f"{metric} diversity by {_display_label(group_field)}",
                xaxis_title=_display_label(group_field),
                yaxis_title=metric,
            )
    else:
        alpha = alpha.sort_values("sample_id").reset_index(drop=True)
        alpha["sample_index"] = np.arange(1, len(alpha) + 1)
        figure = px.scatter(
            alpha,
            x="sample_index",
            y=metric,
            hover_data=["sample_id"],
            title=f"{metric} diversity across selected samples",
        )

    median = alpha[metric].median()
    q1, q3 = alpha[metric].quantile([0.25, 0.75])
    st.caption(
        f"{metric} diversity · {len(alpha):,} samples · median {median:.2f} · IQR {q1:.2f}–{q3:.2f}"
    )
    comparison = _alpha_test(alpha, metric, group_field) if group_field else None
    if comparison:
        st.caption(
            f"{_display_label(group_field)} groups · {comparison[0]} · p = {comparison[1]:.3g}"
        )

    output_columns = ["sample_id"]
    if group_field:
        output_columns.append(group_field)
    output_columns.append(metric)
    result = alpha[output_columns]
    st.markdown("**Results**")
    result_tabs = st.tabs(["Figure", "Data"])
    with result_tabs[0]:
        st.plotly_chart(figure, use_container_width=True)
    with result_tabs[1]:
        st.dataframe(result, use_container_width=True, hide_index=True)
    download_results(
        dataset_id=dataset_id,
        analysis="microbiome_alpha_diversity",
        selection=metric,
        figure=figure,
        displayed=result,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="alpha_diversity",
            project=project_id,
            parameters={"metric": metric, "group_by": group_field, "plot_style": style},
        ),
        key="micro_alpha",
    )

with beta_tab:
    st.caption(ANALYSIS_DESCRIPTIONS["Beta diversity / Ordination"])
    levels = ["Feature / ASV", *taxonomy_fields]
    controls = st.columns(3)
    level = (
        controls[0].selectbox(
            "Taxonomic level",
            levels,
            index=1 if taxonomy_fields else 0,
            key="micro_beta_level",
        )
        if taxonomy_fields
        else "Feature / ASV"
    )
    distance_labels = {
        "Bray-Curtis": "braycurtis",
        "Jaccard": "jaccard",
        "Aitchison": "euclidean",
        "Canberra": "canberra",
        "Euclidean → PCA": "euclidean",
    }
    distance_label = controls[1].selectbox(
        "Distance / method", list(distance_labels), key="micro_beta_distance"
    )
    color_choice = controls[2].selectbox(
        "Color by",
        _plot_metadata_options(ordination_metadata_fields),
        index=(
            (ordination_metadata_fields.index(_default_group(metadata_fields)) + 1)
            if _default_group(metadata_fields) in ordination_metadata_fields
            else 0
        ),
        format_func=lambda value: "None" if value == "None" else _display_label(value),
        key="micro_beta_color",
    )
    color_field = _metadata_value(selected_metadata, color_choice)
    transformed = _aggregate_taxonomy(micro, taxonomy, level)
    if distance_label == "Euclidean → PCA":
        transform = st.selectbox(
            "PCA transformation",
            ["CLR", "Relative abundance", "Hellinger"],
            key="micro_pca_transform",
        )
        transform_map = {
            "CLR": "clr",
            "Relative abundance": "relative",
            "Hellinger": "hellinger",
        }
        n_components = min(10, max(1, transformed.sample_id.nunique() - 1))
        scores, loadings, explained, component_names = cached_pca(
            transformed, transform_map[transform], n_components
        )
        scores = _sample_id_column(scores)
        axis_cols = st.columns(2)
        x_axis = axis_cols[0].selectbox(
            "X axis", component_names, index=0, key="micro_pca_x"
        )
        y_axis = axis_cols[1].selectbox(
            "Y axis",
            component_names,
            index=min(1, len(component_names) - 1),
            key="micro_pca_y",
        )
        plot_data = _sample_id_column(scores).merge(
            _sample_id_column(selected_metadata), on="sample_id", how="left"
        )
        available_count, plot_total, availability_text = ordination_metadata_availability(
            plot_data,
            selected_metadata,
            color_field,
        )
        missing_caption = ordination_missing_metadata_caption(plot_data, color_field)
        figure = ordination_scatter_figure(
            plot_data,
            selected_metadata,
            x_axis,
            y_axis,
            color_field,
            title=f"PCA of selected microbiome samples",
        )
        explained_pct = dict(
            zip(explained["component"], explained["proportion_explained"])
        )
        figure.update_layout(
            xaxis_title=f"{x_axis} ({explained_pct.get(x_axis, 0):.1f}%)",
            yaxis_title=f"{y_axis} ({explained_pct.get(y_axis, 0):.1f}%)",
        )
        tabs = st.tabs(["Scores", "Loadings", "Explained variance"])
        with tabs[0]:
            st.caption(
                f"Ordination cohort: {plot_total:,} samples · "
                f"{transformed.feature_id.nunique():,} microbial features"
            )
            if availability_text:
                st.caption(availability_text)
            if missing_caption:
                st.caption(missing_caption)
            st.plotly_chart(figure, use_container_width=True)
            st.dataframe(
                plot_data[["sample_id", *component_names]],
                use_container_width=True,
                hide_index=True,
            )
        with tabs[1]:
            component = st.selectbox(
                "Component", component_names, key="micro_pca_component"
            )
            if component not in loadings.columns:
                st.error(f"{component} is not available in the PCA loadings.")
                st.stop()
            top_n = st.number_input(
                "Top features", 5, min(50, len(loadings)), 20, key="micro_pca_top"
            )
            ranking = st.selectbox(
                "Ranking",
                ["Absolute loading", "Positive loading", "Negative loading"],
                key="micro_pca_ranking",
            )
            ranked = loadings.copy()
            ranked["abs_loading"] = ranked[component].abs()
            ranked["_rank"] = (
                ranked["abs_loading"]
                if ranking == "Absolute loading"
                else ranked[component]
            )
            if ranking == "Negative loading":
                ranked["_rank"] = -ranked[component]
            ranked = ranked.sort_values("_rank", ascending=False).head(int(top_n))
            st.plotly_chart(
                px.bar(
                    ranked.sort_values(component),
                    x=component,
                    y="Feature",
                    orientation="h",
                ),
                use_container_width=True,
            )
            st.dataframe(loadings, use_container_width=True, hide_index=True)
        with tabs[2]:
            variance_figure = px.bar(
                explained,
                x="component",
                y="proportion_explained",
                title="PCA explained variance",
            )
            variance_figure.update_yaxes(title="Explained variance (%)")
            st.plotly_chart(variance_figure, use_container_width=True)
            st.dataframe(explained, use_container_width=True, hide_index=True)
        download_results(
            dataset_id=dataset_id,
            analysis="microbiome_pca",
            selection=transform,
            figure=figure,
            displayed=scores,
            parameters=build_analysis_metadata(
                dataset_id=dataset_id,
                analysis="pca",
                project=project_id,
                parameters={
                    "taxonomic_level": level,
                    "transformation": transform,
                    "color_by": color_field,
                },
            ),
            key="micro_pca",
        )
    else:
        transform = None
        n_components = min(10, max(1, transformed.sample_id.nunique() - 1))
        scores, distance = cached_pcoa(
            transformed, distance_labels[distance_label], transform, n_components
        )
        scores = _sample_id_column(scores)
        explained = scores.attrs.get("explained_variance", pd.DataFrame())
        component_names = [
            column for column in scores.columns if column.startswith("PCo")
        ]
        axis_cols = st.columns(2)
        x_axis = axis_cols[0].selectbox(
            "X axis", component_names, index=0, key="micro_pcoa_x"
        )
        y_axis = axis_cols[1].selectbox(
            "Y axis",
            component_names,
            index=min(1, len(component_names) - 1),
            key="micro_pcoa_y",
        )
        plot_data = _sample_id_column(scores).merge(
            _sample_id_column(selected_metadata), on="sample_id", how="left"
        )
        available_count, plot_total, availability_text = ordination_metadata_availability(
            plot_data,
            selected_metadata,
            color_field,
        )
        missing_caption = ordination_missing_metadata_caption(plot_data, color_field)
        figure = ordination_scatter_figure(
            plot_data,
            selected_metadata,
            x_axis,
            y_axis,
            color_field,
            title=f"{distance_label} ordination of selected samples",
        )
        explained_pct = dict(
            zip(explained["component"], explained["proportion_explained"] * 100)
        )
        figure.update_layout(
            xaxis_title=f"{x_axis} ({explained_pct.get(x_axis, 0):.1f}%)",
            yaxis_title=f"{y_axis} ({explained_pct.get(y_axis, 0):.1f}%)",
        )
        tabs = st.tabs(["Ordination", "Scores", "Explained variance"])
        with tabs[0]:
            st.caption(
                f"Ordination cohort: {plot_total:,} samples · "
                f"{transformed.feature_id.nunique():,} microbial features"
            )
            if availability_text:
                st.caption(availability_text)
            if missing_caption:
                st.caption(missing_caption)
            st.plotly_chart(figure, use_container_width=True)
        with tabs[1]:
            st.dataframe(
                plot_data[["sample_id", *component_names]],
                use_container_width=True,
                hide_index=True,
            )
        with tabs[2]:
            variance_figure = px.bar(
                explained,
                x="component",
                y="proportion_explained",
                title="PCoA explained variance",
            )
            variance_figure.update_yaxes(tickformat=".0%")
            st.plotly_chart(variance_figure, use_container_width=True)
            st.dataframe(explained, use_container_width=True, hide_index=True)
        download_results(
            dataset_id=dataset_id,
            analysis="microbiome_pcoa",
            selection=distance_label,
            figure=figure,
            displayed=scores,
            parameters=build_analysis_metadata(
                dataset_id=dataset_id,
                analysis="pcoa",
                project=project_id,
                parameters={
                    "taxonomic_level": level,
                    "distance_method": distance_label,
                    "color_by": color_field,
                },
            ),
            key="micro_pcoa",
        )

with composition_tab:
    st.caption(ANALYSIS_DESCRIPTIONS["Taxonomic composition"])
    if not taxonomy_fields:
        st.info("Taxonomy annotation is unavailable; showing feature-level composition.")

    composition_levels = taxonomy_fields or ["Feature / ASV"]
    controls = st.columns(3)
    level = controls[0].selectbox(
        "Taxonomic level", composition_levels, key="micro_composition_level"
    )
    top_n = controls[1].number_input("Top taxa", 5, 50, 15, key="micro_composition_top")
    group_choice = controls[2].selectbox(
        "Group by",
        _plot_metadata_options(metadata_fields),
        index=(
            (metadata_fields.index(_default_group(metadata_fields)) + 1)
            if _default_group(metadata_fields) in metadata_fields
            else 0
        ),
        format_func=lambda value: "None" if value == "None" else _display_label(value),
        key="micro_composition_group",
    )
    group_field = _metadata_value(selected_metadata, group_choice)
    composition = _aggregate_taxonomy(micro, taxonomy, level)
    composition["value"] = (
        composition["value"]
        .div(
            composition.groupby("sample_id")["value"]
            .transform("sum")
            .replace(0, np.nan)
        )
        .fillna(0)
    )
    top_taxa = (
        composition.groupby("feature_id")["value"].mean().nlargest(int(top_n)).index
    )
    composition["feature_id"] = composition["feature_id"].where(
        composition.feature_id.isin(top_taxa), "Other"
    )
    if group_field:
        composition = composition.merge(
            selected_metadata[["sample_id", group_field]], on="sample_id", how="left"
        )
        composition = composition.groupby(
            [group_field, "feature_id"], as_index=False
        ).value.mean()
        x_axis = group_field
    else:
        x_axis = "sample_id"
    figure = px.bar(
        composition,
        x=x_axis,
        y="value",
        color="feature_id",
        title=f"Top {top_n} taxa at {_display_label(level)} level",
    )
    figure.update_yaxes(tickformat=".0%", title="Relative abundance")
    st.markdown("**Results**")
    tabs = st.tabs(["Figure", "Data"])
    with tabs[0]:
        st.plotly_chart(figure, use_container_width=True)
    with tabs[1]:
        st.dataframe(composition, use_container_width=True, hide_index=True)
    download_results(
        dataset_id=dataset_id,
        analysis="microbiome_composition",
        selection=level,
        figure=figure,
        displayed=composition,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="taxonomic_composition",
            project=project_id,
            parameters={
                "taxonomic_level": level,
                "top_taxa": int(top_n),
                "group_by": group_field,
            },
        ),
        key="micro_composition",
    )
