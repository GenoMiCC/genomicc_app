"""General-purpose metabolomics analysis prototype."""

from __future__ import annotations

import math
from itertools import combinations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.stats import (
    f_oneway,
    kruskal,
    mannwhitneyu,
    rankdata,
    ttest_ind,
    ttest_rel,
    wilcoxon,
)
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests

from src.analysis.ordination import pcoa_with_distance
from src.components.dataset_selector import analysis_dataset_selector
from src.components.downloads import download_button, download_results
from src.components.metadata_filters import apply_metadata_filters
from src.data.loaders import load_dataset_matrix, load_dataset_role
from src.data.metadata_semantics import display_label as _display_label
from src.services.exports import (
    build_analysis_metadata,
    dataframe_csv,
    export_filename,
    matrix_csv,
    metadata_yaml,
)
from src.visualization.ordination_plots import (
    ordination_missing_metadata_caption,
    ordination_metadata_availability,
    ordination_scatter_figure,
)

st.title("Metabolomics")


STAGE_LABELS = {
    "raw": "Raw data",
    "blank_filtered": "Blank-filtered data",
    "feature_filtered": "Feature-filtered data",
    "imputed": "Missingness-handled / imputed data",
    "normalized": "Normalized data",
    "transformed": "Transformed data",
}
METABOLOMICS_SECTIONS = ["Overview", "Preprocessing", "Ordination"]


def _sample_id_column(data: pd.DataFrame) -> pd.DataFrame:
    """Keep sample_id as a normal column, never both index and column."""
    result = data.copy()
    if "sample_id" in result.columns:
        if "sample_id" in set(result.index.names):
            return result.reset_index(drop=True)
        return result
    if "sample_id" in set(result.index.names):
        return result.reset_index()
    return result


def _load_metadata(dataset: dict) -> pd.DataFrame:
    metadata = load_dataset_role(dataset, "sample_metadata")
    if metadata.empty or "sample_id" not in metadata:
        return pd.DataFrame(columns=["sample_id"])

    if dataset.get("is_temporary"):
        clinical = load_dataset_role(dataset, "clinical_metadata")
        if not clinical.empty and "sample_id" in clinical:
            extra = [
                column
                for column in clinical.columns
                if column not in metadata.columns or column == "sample_id"
            ]
            metadata = metadata.merge(
                clinical[extra].drop_duplicates("sample_id"), on="sample_id", how="left"
            )
    if "treatment" in metadata.columns and "treatment_id" not in metadata.columns:
        metadata = metadata.rename(columns={"treatment": "treatment_id"})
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


def _load_annotations(dataset: dict) -> pd.DataFrame:
    annotations = load_dataset_role(dataset, "metabolite_annotations")
    if annotations.empty:
        return pd.DataFrame(columns=["feature_id"])
    return annotations.rename(
        columns={
            "HMDB_id": "hmdb_id",
            "HMDB_superclass": "hmdb_superclass",
            "HMDB_class": "hmdb_class",
            "HMDB_subclass": "hmdb_subclass",
        }
    )


def _long_to_wide(long: pd.DataFrame) -> pd.DataFrame:
    wide = long.pivot(index="sample_id", columns="feature_id", values="value")
    return wide.apply(pd.to_numeric, errors="coerce")


def _wide_to_long(wide: pd.DataFrame) -> pd.DataFrame:
    return (
        wide.reset_index()
        .melt(id_vars="sample_id", var_name="feature_id", value_name="value")
        .dropna(subset=["value"])
    )


def _metadata_fields(metadata: pd.DataFrame) -> list[str]:
    excluded = {"sample_id", "pat_id", "patient_id", "stool_sample_id", "pair_id"}
    fields = []
    for column in metadata.columns:
        if (
            column in excluded
            or column.endswith("_unit")
            or "date" in column.lower()
            or "time" in column.lower()
        ):
            continue
        values = metadata[column].dropna()
        if values.empty or values.nunique() < 2:
            continue
        fields.append(column)
    return fields


def _categorical_fields(metadata: pd.DataFrame) -> list[str]:
    fields = []
    for column in _metadata_fields(metadata):
        values = metadata[column].dropna()
        if not pd.api.types.is_numeric_dtype(values) or values.nunique() <= 12:
            if values.nunique() <= min(30, max(12, int(len(metadata) * 0.6))):
                fields.append(column)
    return fields


def _numeric_fields(metadata: pd.DataFrame) -> list[str]:
    fields = []
    for column in _metadata_fields(metadata):
        values = pd.to_numeric(metadata[column], errors="coerce").dropna()
        if len(values) and values.nunique() > 2:
            fields.append(column)
    return fields


def _default_group(fields: list[str]) -> str | None:
    for preferred in (
        "treatment_id",
        "treatment",
        "experimental_group",
        "diagnosis",
        "sample_type",
        "control_type",
    ):
        if preferred in fields:
            return preferred
    return fields[0] if fields else None


def _plot_metadata_options(fields: list[str]) -> list[str]:
    return ["None", *fields]


def _metadata_value(choice: str | None, metadata: pd.DataFrame) -> str | None:
    return (
        choice if choice and choice != "None" and choice in metadata.columns else None
    )


def _missing_percent(data: pd.DataFrame) -> float:
    if data.empty:
        return 0.0
    return float(data.isna().sum().sum() / data.size * 100)


def _half_min_value(data: pd.DataFrame) -> float:
    values = data.to_numpy(dtype=float)
    values = values[np.isfinite(values)]
    values = values[values != 0]
    if len(values) == 0:
        return 0.0
    return float(np.nanmin(values) / 2)


def _impute(data: pd.DataFrame, method: str) -> pd.DataFrame:
    if method == "None":
        return data.copy()
    result = data.copy()
    if method == "Half minimum":
        return result.fillna(_half_min_value(result))
    if method == "Feature-wise half minimum":
        fallback = _half_min_value(result)
        for column in result.columns:
            values = result[column].dropna()
            nonzero = values[values != 0]
            fill = float(nonzero.min() / 2) if len(nonzero) else fallback
            result[column] = result[column].fillna(fill)
        return result
    if method == "Median":
        return result.fillna(result.median()).fillna(0)
    return result


def _normalize(data: pd.DataFrame, method: str) -> pd.DataFrame:
    if method == "None":
        return data.copy()
    result = data.copy()
    if method == "Total-sum / TIC normalization":
        totals = result.sum(axis=1, skipna=True).replace(0, np.nan)
        target = float(totals.median()) if totals.notna().any() else 1.0
        return result.div(totals, axis=0).mul(target)
    if method == "Median normalization":
        medians = (
            result.replace(0, np.nan).median(axis=1, skipna=True).replace(0, np.nan)
        )
        target = float(medians.median()) if medians.notna().any() else 1.0
        return result.div(medians, axis=0).mul(target)
    return result


def _transform(data: pd.DataFrame, method: str) -> tuple[pd.DataFrame, str | None]:
    if method == "None":
        return data.copy(), None
    finite = data.to_numpy(dtype=float)
    invalid = np.isfinite(finite) & (finite <= 0)
    if invalid.any():
        return data.copy(), (
            f"{method} transformation requires strictly positive values. "
            "Handle zeros or negative values before transforming."
        )
    if method == "log2":
        return np.log2(data), None
    if method == "log10":
        return np.log10(data), None
    return data.copy(), None


def _scale_for_pca(data: pd.DataFrame, scaling: str) -> pd.DataFrame:
    result = data.copy()
    if scaling in {"Mean centered", "Autoscaled / unit variance", "Pareto"}:
        result = result - result.mean(axis=0)
    if scaling == "Autoscaled / unit variance":
        result = result.div(result.std(axis=0, ddof=1).replace(0, np.nan), axis=1)
    if scaling == "Pareto":
        result = result.div(
            np.sqrt(result.std(axis=0, ddof=1).replace(0, np.nan)), axis=1
        )
    return result.replace([np.inf, -np.inf], np.nan).dropna(axis=1, how="any")


def _calculate_pca(
    data: pd.DataFrame, scaling: str, n_components: int
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str]]:
    x = _scale_for_pca(data, scaling)
    if x.shape[0] < 2 or x.shape[1] < 2:
        raise ValueError("PCA requires at least two samples and two complete features.")
    n_components = max(1, min(n_components, x.shape[0], x.shape[1]))
    u, s, vt = np.linalg.svd(x.to_numpy(dtype=float), full_matrices=False)
    component_names = [f"PC{i + 1}" for i in range(n_components)]
    scores = pd.DataFrame(
        u[:, :n_components] * s[:n_components],
        index=x.index,
        columns=component_names,
    )
    scores.insert(0, "sample_id", x.index.to_numpy())
    scores = _sample_id_column(scores)
    loadings = pd.DataFrame(
        vt[:n_components, :].T, index=x.columns, columns=component_names
    )
    loadings.index.name = "feature_id"
    loadings = loadings.reset_index()
    variance = (s**2) / max(x.shape[0] - 1, 1)
    total_variance = variance.sum()
    explained = pd.DataFrame(
        {
            "component": component_names,
            "proportion_explained": (
                variance[:n_components] / total_variance * 100 if total_variance else 0
            ),
        }
    )
    return scores, loadings, explained, component_names


def _ordination_plot_data(
    scores: pd.DataFrame, metadata: pd.DataFrame, color_field: str | None
) -> tuple[pd.DataFrame, int]:
    scores = _sample_id_column(scores).copy()
    metadata = _sample_id_column(metadata).copy()
    scores["sample_id"] = scores["sample_id"].astype(str)
    metadata["sample_id"] = metadata["sample_id"].astype(str)
    plot_data = scores.merge(metadata, on="sample_id", how="left")
    total = len(plot_data)
    return plot_data.reset_index(drop=True), total


def _permanova(
    distance: pd.DataFrame,
    metadata: pd.DataFrame,
    factor: str,
    permutations: int,
    seed: int = 77,
) -> pd.DataFrame:
    metadata = _sample_id_column(metadata).copy()
    metadata["sample_id"] = metadata["sample_id"].astype(str)
    distance = distance.copy()
    distance.index = distance.index.astype(str)
    distance.columns = distance.columns.astype(str)
    joined = metadata[["sample_id", factor]].dropna()
    ids = [
        sample
        for sample in distance.index.astype(str)
        if sample in set(joined.sample_id.astype(str))
    ]
    joined = joined.set_index("sample_id").loc[ids]
    groups = joined[factor].astype(str).to_numpy()
    unique = np.unique(groups)
    if len(unique) < 2 or len(ids) < 3:
        return pd.DataFrame()
    d2 = distance.loc[ids, ids].to_numpy(dtype=float) ** 2
    n = len(ids)
    ss_total = d2.sum() / n

    def pseudo_f(labels: np.ndarray) -> tuple[float, float]:
        ss_within = 0.0
        for group in np.unique(labels):
            idx = np.where(labels == group)[0]
            if len(idx):
                ss_within += d2[np.ix_(idx, idx)].sum() / len(idx)
        ss_between = ss_total - ss_within
        df_between = len(np.unique(labels)) - 1
        df_within = n - len(np.unique(labels))
        if df_between <= 0 or df_within <= 0 or ss_within <= 0:
            return np.nan, np.nan
        return (ss_between / df_between) / (ss_within / df_within), (
            ss_between / ss_total if ss_total else np.nan
        )

    observed_f, r2 = pseudo_f(groups)
    rng = np.random.default_rng(seed)
    permuted = np.array(
        [pseudo_f(rng.permutation(groups))[0] for _ in range(permutations)]
    )
    p_value = (np.sum(permuted >= observed_f) + 1) / (permutations + 1)
    return pd.DataFrame(
        {
            "factor": [factor],
            "sample_size": [len(ids)],
            "number_of_groups": [len(unique)],
            "pseudo_F": [observed_f],
            "R2": [r2],
            "p_value": [p_value],
            "permutations": [permutations],
        }
    )


def _p_adjust(values: pd.Series, method_label: str) -> np.ndarray:
    method = "fdr_by" if method_label == "Benjamini-Yekutieli" else "fdr_bh"
    return multipletests(
        np.nan_to_num(values.to_numpy(dtype=float), nan=1.0), method=method
    )[1]


def _local_transform(
    data: pd.DataFrame, method: str
) -> tuple[pd.DataFrame, str | None]:
    return _transform(data, method)


def _two_group_differential(
    matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    group_field: str,
    group1: str,
    group2: str,
    method: str,
    correction: str,
    pair_field: str | None,
) -> pd.DataFrame:
    meta = metadata[metadata[group_field].astype(str).isin([group1, group2])].copy()
    meta = meta[meta.sample_id.astype(str).isin(matrix.index.astype(str))]
    x = matrix.loc[meta.sample_id.astype(str)]
    rows = []
    paired = method in {"Paired t-test", "Wilcoxon signed-rank"} and pair_field
    for feature in x.columns:
        values = pd.DataFrame(
            {"sample_id": x.index, "value": x[feature].to_numpy()}
        ).merge(
            meta[["sample_id", group_field] + ([pair_field] if pair_field else [])],
            on="sample_id",
            how="left",
        )
        if paired:
            pivot = values.pivot_table(
                index=pair_field, columns=group_field, values="value", aggfunc="mean"
            )
            if group1 not in pivot or group2 not in pivot:
                p_value = np.nan
            else:
                pair_values = pivot[[group1, group2]].dropna()
                if len(pair_values) < 2:
                    p_value = np.nan
                elif method == "Paired t-test":
                    _, p_value = ttest_rel(
                        pair_values[group1], pair_values[group2], nan_policy="omit"
                    )
                else:
                    try:
                        _, p_value = wilcoxon(pair_values[group1], pair_values[group2])
                    except ValueError:
                        p_value = np.nan
                a = pair_values[group1]
                b = pair_values[group2]
        else:
            a = values.loc[values[group_field].astype(str) == group1, "value"].dropna()
            b = values.loc[values[group_field].astype(str) == group2, "value"].dropna()
            if len(a) < 2 or len(b) < 2:
                p_value = np.nan
            elif method == "Mann-Whitney U":
                _, p_value = mannwhitneyu(a, b, alternative="two-sided")
            else:
                _, p_value = ttest_ind(a, b, equal_var=False, nan_policy="omit")
        mean1 = float(a.mean()) if len(a) else np.nan
        mean2 = float(b.mean()) if len(b) else np.nan
        log2fc = (
            np.log2((mean2 + 1e-12) / (mean1 + 1e-12))
            if mean1 > 0 and mean2 > 0
            else np.nan
        )
        rows.append(
            {
                "feature_id": feature,
                "group_1": group1,
                "group_2": group2,
                "mean_group_1": mean1,
                "mean_group_2": mean2,
                "log2FC": log2fc,
                "p_value": p_value,
            }
        )
    result = pd.DataFrame(rows)
    result["adjusted_p_value"] = _p_adjust(result["p_value"], correction)
    return result.sort_values("adjusted_p_value")


def _dunn_posthoc(
    values: pd.DataFrame, group_field: str, value_column: str, correction: str
) -> pd.DataFrame:
    clean = values[[group_field, value_column]].dropna().copy()
    if clean[group_field].nunique() < 2:
        return pd.DataFrame()
    clean["_rank"] = rankdata(clean[value_column])
    n = len(clean)
    rank_var = n * (n + 1) / 12
    rows = []
    grouped = clean.groupby(group_field)
    for left, right in combinations(sorted(clean[group_field].astype(str).unique()), 2):
        a = grouped.get_group(left)
        b = grouped.get_group(right)
        z = (a["_rank"].mean() - b["_rank"].mean()) / np.sqrt(
            rank_var * (1 / len(a) + 1 / len(b))
        )
        p_value = float(2 * (1 - 0.5 * (1 + math.erf(abs(z) / np.sqrt(2)))))
        rows.append({"group_1": left, "group_2": right, "z": z, "p_value": p_value})
    out = pd.DataFrame(rows)
    out["adjusted_p_value"] = _p_adjust(out["p_value"], correction)
    return out


def _multi_group_differential(
    matrix: pd.DataFrame,
    metadata: pd.DataFrame,
    group_field: str,
    groups: list[str],
    method: str,
    correction: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    meta = metadata[metadata[group_field].astype(str).isin(groups)].copy()
    meta = meta[meta.sample_id.astype(str).isin(matrix.index.astype(str))]
    x = matrix.loc[meta.sample_id.astype(str)]
    rows = []
    posthoc_rows = []
    for feature in x.columns:
        values = pd.DataFrame(
            {"sample_id": x.index, "value": x[feature].to_numpy()}
        ).merge(meta[["sample_id", group_field]], on="sample_id", how="left")
        arrays = [
            values.loc[values[group_field].astype(str) == group, "value"].dropna()
            for group in groups
        ]
        valid = [array for array in arrays if len(array) >= 2]
        if len(valid) < 2:
            p_value = np.nan
            statistic = np.nan
        elif method == "Kruskal-Wallis":
            statistic, p_value = kruskal(*valid)
        else:
            statistic, p_value = f_oneway(*valid)
        rows.append({"feature_id": feature, "statistic": statistic, "p_value": p_value})
        if np.isfinite(p_value):
            try:
                if method == "One-way ANOVA":
                    tukey_values = values[["value", group_field]].dropna()
                    tukey = pairwise_tukeyhsd(
                        tukey_values["value"], tukey_values[group_field].astype(str)
                    )
                    posthoc = pd.DataFrame(
                        tukey.summary().data[1:],
                        columns=[
                            "group_1",
                            "group_2",
                            "mean_diff",
                            "p_value",
                            "lower",
                            "upper",
                            "reject",
                        ],
                    )
                else:
                    posthoc = _dunn_posthoc(values, group_field, "value", correction)
                posthoc.insert(0, "feature_id", feature)
                posthoc_rows.append(posthoc)
            except Exception:
                pass
    result = pd.DataFrame(rows)
    result["adjusted_p_value"] = _p_adjust(result["p_value"], correction)
    posthoc_result = (
        pd.concat(posthoc_rows, ignore_index=True) if posthoc_rows else pd.DataFrame()
    )
    return result.sort_values("adjusted_p_value"), posthoc_result


def _merge_annotations(result: pd.DataFrame, annotations: pd.DataFrame) -> pd.DataFrame:
    if annotations.empty or "feature_id" not in annotations:
        return result
    keep = [
        column
        for column in annotations.columns
        if column == "feature_id" or annotations[column].notna().any()
    ]
    return result.merge(
        annotations[keep].drop_duplicates("feature_id"), on="feature_id", how="left"
    )


def _volcano(
    result: pd.DataFrame, fdr_threshold: float, fc_threshold: float, label_count: int
) -> go.Figure:
    data = result.copy()
    data["minus_log10_fdr"] = -np.log10(data["adjusted_p_value"].clip(lower=1e-300))
    data["significant"] = (data["adjusted_p_value"] <= fdr_threshold) & (
        data["log2FC"].abs() >= fc_threshold
    )
    data["label"] = ""
    if label_count:
        top = data.sort_values("adjusted_p_value").head(int(label_count)).index
        label_source = "metabolite_name" if "metabolite_name" in data else "feature_id"
        data.loc[top, "label"] = data.loc[top, label_source].astype(str)
    fig = px.scatter(
        data,
        x="log2FC",
        y="minus_log10_fdr",
        color="significant",
        text="label",
        hover_data=["feature_id", "p_value", "adjusted_p_value"],
        color_discrete_map={True: "#bf3f3f", False: "#566573"},
        title="Differential metabolite volcano plot",
    )
    fig.add_hline(y=-np.log10(fdr_threshold), line_dash="dash", line_color="#7f8c8d")
    if fc_threshold > 0:
        fig.add_vline(x=fc_threshold, line_dash="dot", line_color="#7f8c8d")
        fig.add_vline(x=-fc_threshold, line_dash="dot", line_color="#7f8c8d")
    fig.update_traces(textposition="top center")
    fig.update_layout(
        xaxis_title="log2 fold change", yaxis_title="-log10 adjusted p-value"
    )
    return fig


def _feature_distribution_plot(
    data: pd.DataFrame, group_field: str, style: str, title: str
) -> go.Figure:
    plot_data = data.dropna(subset=["value", group_field]).copy()
    if style == "Violin + points":
        figure = go.Figure()
        palette = px.colors.qualitative.Set2
        group_names = []
        for index, (group_name, group_data) in enumerate(
            plot_data.groupby(group_field, sort=False)
        ):
            color = palette[index % len(palette)]
            group_names.append(str(group_name))
            figure.add_trace(
                go.Violin(
                    x=[index] * len(group_data),
                    y=group_data["value"],
                    name=str(group_name),
                    points=False,
                    box_visible=True,
                    line_color=color,
                    fillcolor=color,
                    opacity=0.55,
                    hoverinfo="skip",
                )
            )
            rng = np.random.default_rng(index + 2039)
            figure.add_trace(
                go.Scatter(
                    x=index + rng.uniform(-0.16, 0.16, len(group_data)),
                    y=group_data["value"],
                    mode="markers",
                    name=f"{group_name} samples",
                    marker={
                        "color": color,
                        "size": 7,
                        "line": {"color": "white", "width": 0.7},
                    },
                    customdata=group_data[["sample_id"]],
                    hovertemplate=f"{_display_label(group_field)}: {group_name}<br>value: %{{y:.3g}}<br>sample_id: %{{customdata[0]}}<extra></extra>",
                    showlegend=False,
                )
            )
        figure.update_layout(
            xaxis={
                "tickmode": "array",
                "tickvals": list(range(len(group_names))),
                "ticktext": group_names,
            },
            xaxis_title=_display_label(group_field),
            yaxis_title="Value",
            title=title,
        )
        return figure
    figure = go.Figure()
    palette = px.colors.qualitative.Set2
    for index, (group_name, group_data) in enumerate(
        plot_data.groupby(group_field, sort=False)
    ):
        color = palette[index % len(palette)]
        figure.add_trace(
            go.Box(
                x=[group_name] * len(group_data),
                y=group_data["value"],
                name=str(group_name),
                boxpoints="all",
                jitter=0.35,
                pointpos=0,
                marker={"color": color, "size": 6},
                line={"color": color},
                customdata=group_data[["sample_id"]],
                hovertemplate=f"{_display_label(group_field)}: %{{x}}<br>value: %{{y:.3g}}<br>sample_id: %{{customdata[0]}}<extra></extra>",
            )
        )
    figure.update_layout(
        title=title, xaxis_title=_display_label(group_field), yaxis_title="Value"
    )
    return figure


def _feature_labels(features: list[str], annotations: pd.DataFrame) -> dict[str, str]:
    if annotations.empty or "feature_id" not in annotations:
        return {feature: feature for feature in features}
    labels = {}
    ann = annotations.drop_duplicates("feature_id").set_index("feature_id")
    name_columns = [
        column
        for column in [
            "metabolite_name",
            "feature_name",
            "name",
            "hmdb_id",
            "kegg_id",
            "mz",
            "rt",
        ]
        if column in ann.columns
    ]
    for feature in features:
        parts = [feature]
        if feature in ann.index:
            for column in name_columns:
                value = ann.at[feature, column]
                if pd.notna(value) and str(value).strip():
                    parts.append(str(value))
        labels[feature] = " | ".join(dict.fromkeys(parts))
    return labels


def _annotation_display(feature_id: str, annotations: pd.DataFrame) -> pd.DataFrame:
    if annotations.empty or "feature_id" not in annotations:
        return pd.DataFrame({"Field": ["feature_id"], "Value": [feature_id]})
    row = annotations[annotations.feature_id.astype(str) == str(feature_id)]
    if row.empty:
        return pd.DataFrame({"Field": ["feature_id"], "Value": [feature_id]})
    record = row.iloc[0].dropna()
    record = record[record.astype(str).str.strip() != ""]
    return pd.DataFrame({"Field": record.index, "Value": record.astype(str).values})


dataset = analysis_dataset_selector({"metabolomics"}, "met_dataset")
dataset_id = dataset["dataset_id"]
project_id = dataset.get("project_id", "")
metadata = _load_metadata(dataset)
if metadata.empty:
    st.warning(
        "The selected dataset needs a sample metadata table with a sample_id column."
    )
    st.stop()

metabolomics = load_dataset_matrix(dataset, "metabolomics")
annotations = _load_annotations(dataset)

if metabolomics.empty:
    st.warning("No metabolomics matrix is available for the selected dataset.")
    st.stop()

metabolomics = _sample_id_column(metabolomics)
base_metadata = _selected_metadata(dataset, metadata)
base_metadata = _sample_id_column(base_metadata)
base_metadata["sample_id"] = base_metadata["sample_id"].astype(str)
metabolomics["sample_id"] = metabolomics["sample_id"].astype(str)
metadata_sample_ids = set(base_metadata.sample_id.astype(str))
metabolomics = metabolomics[
    metabolomics.sample_id.astype(str).isin(metadata_sample_ids)
]

if metabolomics.empty:
    st.warning("No metabolomics samples match the active dataset cohort.")
    st.stop()

st.caption(f"{project_id} · {dataset.get('dataset_name', 'Selected dataset')}")

current_section = st.session_state.get("met_section", "Overview")
if current_section not in METABOLOMICS_SECTIONS:
    current_section = "Overview"
    st.session_state["met_section"] = current_section
section = st.segmented_control(
    "Section",
    METABOLOMICS_SECTIONS,
    default=current_section,
    key="met_section",
)

cohort_metadata, active_filters = apply_metadata_filters(
    base_metadata, "met_overview", section == "Overview"
)
cohort_metadata = _sample_id_column(cohort_metadata)
cohort_metadata["sample_id"] = cohort_metadata["sample_id"].astype(str)
cohort_ids = set(cohort_metadata.sample_id.astype(str))
cohort_long = metabolomics[metabolomics.sample_id.astype(str).isin(cohort_ids)]
raw_matrix = _long_to_wide(cohort_long)
raw_matrix.index = raw_matrix.index.astype(str)
raw_matrix.columns = raw_matrix.columns.astype(str)

if raw_matrix.empty:
    st.warning("No metabolomics samples match the active filters.")
    st.stop()

total_samples = base_metadata.sample_id.nunique()
selected_samples = raw_matrix.shape[0]
feature_count = raw_matrix.shape[1]
st.markdown(
    f"**Analysis cohort**  {selected_samples:,} / {total_samples:,} samples · "
    f"{feature_count:,} metabolite features"
)

if section == "Overview":
    st.markdown("**Cohort summary**")
    metrics = st.columns(4)
    metrics[0].metric("Selected samples", f"{selected_samples:,}")
    metrics[1].metric("Total samples", f"{total_samples:,}")
    metrics[2].metric("Metabolite features", f"{feature_count:,}")
    metrics[3].metric(
        "Excluded by filters", f"{max(total_samples - selected_samples, 0):,}"
    )
    if active_filters:
        st.dataframe(
            pd.DataFrame(
                {
                    "filter": active_filters.keys(),
                    "selection": map(str, active_filters.values()),
                }
            ),
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.caption("No metadata filters are currently applied.")


with st.sidebar:
    st.markdown("**Metabolomics workflow state**")


# Keep intermediate matrices and settings available for analyses and downloads.
preprocessing_settings: dict[str, object] = {"filters": active_filters}
stages: dict[str, pd.DataFrame] = {"raw": raw_matrix.copy()}
available_stage_keys: list[str] = ["raw"]
stage_notes: list[dict[str, object]] = [
    {
        "stage": STAGE_LABELS["raw"],
        "samples": raw_matrix.shape[0],
        "features": raw_matrix.shape[1],
        "missing_percent": _missing_percent(raw_matrix),
    }
]

categorical_fields = _categorical_fields(cohort_metadata)

blank_enabled = False
blank_filtered = raw_matrix.copy()
blank_filter_performed = False
if categorical_fields:
    if section == "Preprocessing":
        blank_enabled = st.checkbox(
            "Remove blank-enriched features", key="met_blank_enabled"
        )
    else:
        blank_enabled = bool(st.session_state.get("met_blank_enabled", False))
    if blank_enabled:
        saved_blank_field = st.session_state.get("met_blank_field")
        default_blank_field = (
            saved_blank_field
            if saved_blank_field in categorical_fields
            else (
                "sample_type"
                if "sample_type" in categorical_fields
                else categorical_fields[0]
            )
        )
        if section == "Preprocessing":
            blank_cols = st.columns(4)
            blank_field = blank_cols[0].selectbox(
                "Metadata field identifying blanks",
                categorical_fields,
                index=categorical_fields.index(default_blank_field),
                key="met_blank_field",
            )
        else:
            blank_field = default_blank_field
        blank_values = sorted(
            cohort_metadata[blank_field].dropna().astype(str).unique()
        )
        saved_blank_category = st.session_state.get("met_blank_category")
        default_blank_category = (
            saved_blank_category
            if saved_blank_category in blank_values
            else blank_values[0]
        )
        if section == "Preprocessing":
            blank_category = blank_cols[1].selectbox(
                "Blank category",
                blank_values,
                index=blank_values.index(default_blank_category),
                key="met_blank_category",
            )
        else:
            blank_category = default_blank_category
        bio_defaults = [value for value in blank_values if value != blank_category]
        saved_bio = st.session_state.get("met_bio_categories", bio_defaults)
        biological_categories = [
            value
            for value in saved_bio
            if value in blank_values and value != blank_category
        ] or bio_defaults
        if section == "Preprocessing":
            biological_categories = blank_cols[2].multiselect(
                "Biological sample categories",
                blank_values,
                default=biological_categories,
                key="met_bio_categories",
            )
            threshold = blank_cols[3].number_input(
                "Blank/sample intensity threshold",
                min_value=0.0,
                value=float(st.session_state.get("met_blank_threshold", 0.2)),
                step=0.1,
                key="met_blank_threshold",
            )
        else:
            threshold = float(st.session_state.get("met_blank_threshold", 0.2))
        blank_ids = cohort_metadata.loc[
            cohort_metadata[blank_field].astype(str) == blank_category, "sample_id"
        ].astype(str)
        bio_ids = cohort_metadata.loc[
            cohort_metadata[blank_field].astype(str).isin(biological_categories),
            "sample_id",
        ].astype(str)
        if len(blank_ids) and len(bio_ids):
            blank_mean = raw_matrix.loc[
                raw_matrix.index.astype(str).isin(blank_ids)
            ].mean(axis=0, skipna=True)
            bio_mean = raw_matrix.loc[raw_matrix.index.astype(str).isin(bio_ids)].mean(
                axis=0, skipna=True
            )
            keep = (blank_mean.fillna(0) < (bio_mean.fillna(0) * threshold)) | (
                bio_mean.fillna(0) == 0
            )
            blank_filtered = raw_matrix.loc[
                raw_matrix.index.astype(str).isin(bio_ids), keep
            ]
            blank_filter_performed = True
            preprocessing_settings["blank_filtering"] = {
                "enabled": True,
                "metadata_field": blank_field,
                "blank_category": blank_category,
                "biological_categories": biological_categories,
                "blank_sample_threshold": threshold,
                "removed_features": int((~keep).sum()),
            }
        elif section == "Preprocessing":
            st.info("No blank samples are available for blank filtering.")
else:
    if section == "Preprocessing":
        st.info("No blank samples are available for blank filtering.")
stages["blank_filtered"] = blank_filtered.copy()
if blank_filter_performed:
    available_stage_keys.append("blank_filtered")
    stage_notes.append(
        {
            "stage": STAGE_LABELS["blank_filtered"],
            "samples": blank_filtered.shape[0],
            "features": blank_filtered.shape[1],
            "missing_percent": _missing_percent(blank_filtered),
        }
    )

if section == "Preprocessing":
    feature_filtering_enabled = st.checkbox(
        "Apply prevalence / variance filtering",
        value=bool(st.session_state.get("met_feature_filtering_enabled", True)),
        key="met_feature_filtering_enabled",
    )
    filter_cols = st.columns(3)
    prevalence = filter_cols[0].slider(
        "Minimum prevalence",
        0.0,
        1.0,
        float(st.session_state.get("met_prevalence", 0.2)),
        0.05,
        key="met_prevalence",
        help="Minimum proportion of selected samples in which a feature must be present to be retained.",
        disabled=not feature_filtering_enabled,
    )
    remove_zero_variance = (
        filter_cols[1].selectbox(
            "Remove zero-variance features",
            ["Yes", "No"],
            index=(
                0
                if st.session_state.get("met_remove_zero_variance_choice", "No")
                == "Yes"
                else 1
            ),
            key="met_remove_zero_variance_choice",
            disabled=not feature_filtering_enabled,
        )
        == "Yes"
    )
    min_variance = filter_cols[2].number_input(
        "Minimum variance threshold",
        min_value=0.0,
        value=float(st.session_state.get("met_min_variance", 0.0)),
        step=0.01,
        key="met_min_variance",
        disabled=not feature_filtering_enabled,
    )
    use_min_variance = min_variance > 0
else:
    feature_filtering_enabled = bool(
        st.session_state.get("met_feature_filtering_enabled", True)
    )
    prevalence = float(st.session_state.get("met_prevalence", 0.2))
    remove_zero_variance = (
        st.session_state.get("met_remove_zero_variance_choice", "No") == "Yes"
    )
    min_variance = float(st.session_state.get("met_min_variance", 0.0))
    use_min_variance = min_variance > 0
if feature_filtering_enabled:
    present = blank_filtered.notna() & (blank_filtered != 0)
    prevalence_keep = present.sum(axis=0) / max(len(blank_filtered), 1) >= prevalence
    variance = blank_filtered.var(axis=0, skipna=True)
    variance_keep = pd.Series(True, index=blank_filtered.columns)
    if remove_zero_variance:
        variance_keep &= variance.fillna(0) > 0
    if use_min_variance:
        variance_keep &= variance.fillna(0) >= min_variance
    feature_filtered = blank_filtered.loc[:, prevalence_keep & variance_keep]
else:
    feature_filtered = blank_filtered.copy()
feature_filter_performed = feature_filtering_enabled
preprocessing_settings["feature_filtering"] = {
    "enabled": feature_filtering_enabled,
    "minimum_prevalence": prevalence,
    "remove_zero_variance": remove_zero_variance,
    "minimum_variance": min_variance if use_min_variance else None,
    "removed_features": int(blank_filtered.shape[1] - feature_filtered.shape[1]),
}
stages["feature_filtered"] = feature_filtered.copy()
if feature_filter_performed:
    available_stage_keys.append("feature_filtered")
    stage_notes.append(
        {
            "stage": STAGE_LABELS["feature_filtered"],
            "samples": feature_filtered.shape[0],
            "features": feature_filtered.shape[1],
            "missing_percent": _missing_percent(feature_filtered),
        }
    )

if section == "Preprocessing":
    processing_cols = st.columns(3)
    missing_method = processing_cols[0].selectbox(
        "Missing-value method",
        ["None", "Half minimum", "Feature-wise half minimum", "Median"],
        key="met_missing_method",
    )
else:
    missing_method = st.session_state.get("met_missing_method", "None")
missing_before = _missing_percent(feature_filtered)
imputed = _impute(feature_filtered, missing_method)
missing_after = _missing_percent(imputed)
preprocessing_settings["missing_value_handling"] = {
    "method": missing_method,
    "missing_percent_before": missing_before,
    "missing_percent_after": missing_after,
}
stages["imputed"] = imputed.copy()
if missing_method != "None":
    available_stage_keys.append("imputed")
    stage_notes.append(
        {
            "stage": STAGE_LABELS["imputed"],
            "samples": imputed.shape[0],
            "features": imputed.shape[1],
            "missing_percent": missing_after,
        }
    )

if section == "Preprocessing":
    normalization_method = processing_cols[1].selectbox(
        "Normalization",
        ["None", "Total-sum / TIC normalization", "Median normalization"],
        key="met_normalization_method",
    )
else:
    normalization_method = st.session_state.get("met_normalization_method", "None")
normalized = _normalize(imputed, normalization_method)
preprocessing_settings["normalization"] = normalization_method
stages["normalized"] = normalized.copy()
if normalization_method != "None":
    available_stage_keys.append("normalized")
    stage_notes.append(
        {
            "stage": STAGE_LABELS["normalized"],
            "samples": normalized.shape[0],
            "features": normalized.shape[1],
            "missing_percent": _missing_percent(normalized),
        }
    )

if section == "Preprocessing":
    transformation_method = processing_cols[2].selectbox(
        "Transformation",
        ["None", "log2", "log10"],
        key="met_transformation_method",
    )
else:
    transformation_method = st.session_state.get("met_transformation_method", "None")
transformed, transform_error = _transform(normalized, transformation_method)
preprocessing_settings["transformation"] = {
    "method": transformation_method,
    "error": transform_error,
}
stages["transformed"] = transformed.copy()
if transformation_method != "None" and not transform_error:
    available_stage_keys.append("transformed")
    stage_notes.append(
        {
            "stage": STAGE_LABELS["transformed"],
            "samples": transformed.shape[0],
            "features": transformed.shape[1],
            "missing_percent": _missing_percent(transformed),
        }
    )

st.session_state["met_preprocessing_stages"] = stages
st.session_state["met_available_preprocessing_stages"] = available_stage_keys
st.session_state["met_preprocessing_settings"] = preprocessing_settings

if section == "Preprocessing":
    if transform_error:
        st.error(transform_error)
    removed = raw_matrix.shape[1] - transformed.shape[1]
    st.caption(
        f"{transformed.shape[0]:,} samples x {transformed.shape[1]:,} features · "
        f"{removed:,} features removed · {max(missing_before - missing_after, 0):.1f}% values imputed · "
        f"{normalization_method.lower()} · {transformation_method} transformed"
    )
    download_cols = st.columns([1.5, 1, 1])
    selected_stage = download_cols[0].selectbox(
        "Data version",
        available_stage_keys,
        format_func=lambda key: STAGE_LABELS[key],
        key="met_preprocessing_download_stage",
    )
    # The HTML badges use stage names and colors defined in this page.
    chip_styles = {
        "raw": ("#f3f4f6", "#9ca3af", "#374151", "#e5e7eb", "#6b7280"),
        "blank_filtered": ("#eff6ff", "#60a5fa", "#1d4ed8", "#dbeafe", "#3b82f6"),
        "feature_filtered": ("#eff6ff", "#3b82f6", "#1e40af", "#dbeafe", "#2563eb"),
        "imputed": ("#ecfeff", "#22d3ee", "#0e7490", "#cffafe", "#06b6d4"),
        "normalized": ("#f5f3ff", "#a78bfa", "#6d28d9", "#ede9fe", "#8b5cf6"),
        "transformed": ("#faf5ff", "#c084fc", "#7e22ce", "#f3e8ff", "#a855f7"),
    }
    path_html = '<div style="display:flex;flex-wrap:wrap;gap:.28rem;align-items:center;margin:.3rem 0 .7rem 0;">'
    for index, stage_key in enumerate(available_stage_keys):
        if index:
            path_html += '<span style="color:#9ca3af;font-size:.78rem;">→</span>'
        fill, border, text, active_fill, active_border = chip_styles.get(
            stage_key, ("#f9fafb", "#d1d5db", "#374151", "#e5e7eb", "#6b7280")
        )
        is_active = stage_key == selected_stage
        path_html += (
            '<span style="display:inline-flex;align-items:center;'
            f"border:1px solid {active_border if is_active else border};"
            "border-radius:999px;"
            "padding:.08rem .45rem;"
            "font-size:.76rem;"
            "line-height:1.35;"
            "font-weight:"
            f"{'650' if is_active else '500'};"
            f"background:{active_fill if is_active else fill};"
            f"color:{text};"
            f"box-shadow:{'inset 0 0 0 1px rgba(0,0,0,.03)' if is_active else 'none'};"
            '">'
            f"{STAGE_LABELS[stage_key]}</span>"
        )
    path_html += "</div>"

    st.markdown('')
    st.markdown(path_html, unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(stage_notes), use_container_width=True, hide_index=True)

    with download_cols[1]:
        st.markdown(
            "<div style='font-size:14px; margin-bottom:5px;'>Data</div>",
            unsafe_allow_html=True,
        )
        download_button(
            st,
            dataset_id,
            "Download CSV",
            matrix_csv(stages[selected_stage]),
            export_filename(
                dataset_id,
                f"metabolomics_{selected_stage}",
                None,
                "csv",
            ),
            "text/csv",
            key="met_download_selected_stage",
            use_container_width=True,
        )

    with download_cols[2]:
        st.markdown(
            "<div style='font-size:14px; margin-bottom:5px;'>Settings</div>",
            unsafe_allow_html=True,
        )
        download_button(
            st,
            dataset_id,
            "Download YAML",
            metadata_yaml(preprocessing_settings),
            export_filename(
                dataset_id,
                "metabolomics_preprocessing_settings",
                None,
                "yaml",
            ),
            "application/x-yaml",
            key="met_download_settings",
            use_container_width=True,
        )

if section == "Ordination":
    ordination_mode = st.radio(
        "Ordination", ["PCA", "PCoA"], horizontal=True, key="met_ord_mode"
    )
    categorical_ordination_fields = _categorical_fields(cohort_metadata)
    fields = sorted(
        set(categorical_ordination_fields + _numeric_fields(cohort_metadata))
    )
    if ordination_mode == "PCA":
        pca_input = stages["imputed"]
        if pca_input.isna().any().any():
            st.warning(
                "PCA cannot be calculated because the selected matrix still contains missing values. Handle missing values in Preprocessing first."
            )
            st.stop()
        controls = st.columns(4)
        scaling = controls[0].selectbox(
            "PCA scaling",
            ["None", "Mean centered", "Autoscaled / unit variance", "Pareto"],
            index=2,
            key="met_pca_scaling",
        )
        color_choice = controls[1].selectbox(
            "Color by",
            _plot_metadata_options(fields),
            index=(
                _plot_metadata_options(fields).index(_default_group(fields))
                if _default_group(fields) in fields
                else 0
            ),
            format_func=lambda value: (
                "None" if value == "None" else _display_label(value)
            ),
            key="met_pca_color",
        )
        color_field = _metadata_value(color_choice, cohort_metadata)
        n_components = min(10, max(1, pca_input.shape[0], pca_input.shape[1]))
        try:
            scores, loadings, explained, components = _calculate_pca(
                pca_input, scaling, n_components
            )
        except ValueError as error:
            st.error(str(error))
            st.stop()
        scores = _sample_id_column(scores)
        scores["sample_id"] = scores["sample_id"].astype(str)
        pca_metadata = _sample_id_column(cohort_metadata)
        pca_metadata["sample_id"] = pca_metadata["sample_id"].astype(str)
        x_axis = controls[2].selectbox("X axis", components, key="met_pca_x")
        y_axis = controls[3].selectbox(
            "Y axis", components, index=min(1, len(components) - 1), key="met_pca_y"
        )
        plot_data, pca_plot_total = _ordination_plot_data(
            scores, pca_metadata, color_field
        )
        available_count, plot_total, availability_text = (
            ordination_metadata_availability(plot_data, pca_metadata, color_field)
        )
        missing_caption = ordination_missing_metadata_caption(plot_data, color_field)
        st.session_state["met_pca_result"] = {
            "scores": scores,
            "plot_scores": plot_data[["sample_id", *components]].copy(),
            "loadings": loadings,
            "explained": explained,
            "scaling": scaling,
            "color_by": color_field,
        }
        explained_pct = dict(zip(explained.component, explained.proportion_explained))
        figure = ordination_scatter_figure(
            plot_data,
            pca_metadata,
            x_axis,
            y_axis,
            color_field,
            title="PCA of selected metabolomics samples",
        )
        figure.update_layout(
            xaxis_title=f"{x_axis} ({explained_pct.get(x_axis, 0):.1f}%)",
            yaxis_title=f"{y_axis} ({explained_pct.get(y_axis, 0):.1f}%)",
        )
        tabs = st.tabs(["Scores", "Loadings", "Explained variance"])
        pca_parameters = build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="pca",
            project=project_id,
            filters=active_filters,
            parameters={
                "input_stage": "missingness-handled / imputed data",
                "scaling": scaling,
                "color_by": color_field,
            },
        )
        with tabs[0]:
            st.caption(
                f"Ordination cohort: {pca_plot_total:,} samples · "
                f"{pca_input.shape[1]:,} metabolite features"
            )
            if availability_text:
                st.caption(availability_text)
            if missing_caption:
                st.caption(missing_caption)
            st.plotly_chart(figure, use_container_width=True)
            # st.dataframe(scores, use_container_width=True, hide_index=True)
            download_cols = st.columns(2)
            download_button(
                download_cols[0],
                dataset_id,
                "Download Scores as CSV",
                dataframe_csv(plot_data[["sample_id", *components]]),
                export_filename(dataset_id, "metabolomics_pca_scores", scaling, "csv"),
                "text/csv",
                key="met_pca_scores_csv",
            )
            download_button(
                download_cols[1],
                dataset_id,
                "Parameters YAML",
                metadata_yaml(pca_parameters),
                export_filename(
                    dataset_id,
                    "metabolomics_pca_scores",
                    f"{scaling}_parameters",
                    "yaml",
                ),
                "application/x-yaml",
                key="met_pca_scores_yaml",
            )
        with tabs[1]:
            loading_cols = st.columns(2)
            component = loading_cols[0].selectbox(
                "Component", components, key="met_pca_component"
            )
            top_n = loading_cols[1].number_input(
                "Top features", 5, min(50, len(loadings)), 20, key="met_pca_top"
            )
            ranked = loadings[["feature_id", component]].copy()
            ranked["absolute_loading"] = ranked[component].abs()
            ranked = _merge_annotations(
                ranked.sort_values("absolute_loading", ascending=False), annotations
            )
            st.plotly_chart(
                px.bar(
                    ranked.head(int(top_n)).sort_values(component),
                    x=component,
                    y="feature_id",
                    orientation="h",
                    title=f"Top {component} loadings",
                ),
                use_container_width=True,
            )
            st.dataframe(ranked, use_container_width=True, hide_index=True)
            download_cols = st.columns(2)
            download_button(
                download_cols[0],
                dataset_id,
                "Download Loadings as CSV",
                dataframe_csv(ranked),
                export_filename(
                    dataset_id, "metabolomics_pca_loadings", component, "csv"
                ),
                "text/csv",
                key="met_pca_loadings_csv",
            )
            download_button(
                download_cols[1],
                dataset_id,
                "Parameters YAML",
                metadata_yaml(pca_parameters),
                export_filename(
                    dataset_id,
                    "metabolomics_pca_loadings",
                    f"{component}_parameters",
                    "yaml",
                ),
                "application/x-yaml",
                key="met_pca_loadings_yaml",
            )
        with tabs[2]:
            variance_figure = px.bar(
                explained,
                x="component",
                y="proportion_explained",
                title="PCA explained variance",
            )
            variance_figure.update_yaxes(title="Explained variance (%)")
            explained_display = pd.concat(
                [
                    explained,
                    pd.DataFrame(
                        {
                            "component": ["Total (PC1-PC10)"],
                            "proportion_explained": [
                                explained["proportion_explained"].sum()
                            ],
                        }
                    ),
                ],
                ignore_index=True,
            )
            variance_cols = st.columns([1.4, 1])
            variance_cols[0].plotly_chart(variance_figure, use_container_width=True)
            variance_cols[1].dataframe(
                explained_display, use_container_width=True, hide_index=True
            )
    else:
        controls = st.columns(5)
        metric_label = controls[0].selectbox(
            "Distance metric",
            ["Euclidean", "Bray-Curtis", "Manhattan"],
            key="met_pcoa_metric",
        )
        metric_map = {
            "Euclidean": "euclidean",
            "Bray-Curtis": "braycurtis",
            "Manhattan": "cityblock",
        }
        color_choice = controls[1].selectbox(
            "Color by",
            _plot_metadata_options(fields),
            index=(
                _plot_metadata_options(fields).index(_default_group(fields))
                if _default_group(fields) in fields
                else 0
            ),
            format_func=lambda value: (
                "None" if value == "None" else _display_label(value)
            ),
            key="met_pcoa_color",
        )
        color_field = _metadata_value(color_choice, cohort_metadata)
        input_stage = controls[2].selectbox(
            "Input stage",
            ["imputed", "normalized", "transformed"],
            format_func=lambda key: STAGE_LABELS[key],
            key="met_pcoa_stage",
        )
        pcoa_matrix = stages[input_stage]
        if pcoa_matrix.isna().any().any():
            st.warning(
                "PCoA cannot be calculated because the selected matrix still contains missing values."
            )
            st.stop()
        pcoa_long = _wide_to_long(pcoa_matrix)
        n_components = min(10, max(1, pcoa_matrix.shape[0] - 1))
        try:
            scores, distance = pcoa_with_distance(
                pcoa_long, metric=metric_map[metric_label], n_components=n_components
            )
        except ValueError as error:
            st.error(str(error))
            st.stop()
        explained = scores.attrs.get("explained_variance", pd.DataFrame())
        scores = _sample_id_column(scores)
        scores["sample_id"] = scores["sample_id"].astype(str)
        pcoa_metadata = _sample_id_column(cohort_metadata)
        pcoa_metadata["sample_id"] = pcoa_metadata["sample_id"].astype(str)
        components = [column for column in scores.columns if column.startswith("PCo")]
        x_axis = controls[3].selectbox("X axis", components, key="met_pcoa_x")
        y_axis = controls[4].selectbox(
            "Y axis", components, index=min(1, len(components) - 1), key="met_pcoa_y"
        )
        plot_data, pcoa_plot_total = _ordination_plot_data(
            scores, pcoa_metadata, color_field
        )
        available_count, plot_total, availability_text = (
            ordination_metadata_availability(plot_data, pcoa_metadata, color_field)
        )
        missing_caption = ordination_missing_metadata_caption(plot_data, color_field)
        st.session_state["met_pcoa_result"] = {
            "scores": scores,
            "plot_scores": plot_data[["sample_id", *components]].copy(),
            "distance": distance,
            "explained": explained,
            "metric": metric_label,
            "color_by": color_field,
        }
        explained_pct = (
            dict(zip(explained.component, explained.proportion_explained * 100))
            if not explained.empty
            else {}
        )
        figure = ordination_scatter_figure(
            plot_data,
            pcoa_metadata,
            x_axis,
            y_axis,
            color_field,
            title=f"{metric_label} PCoA of selected metabolomics samples",
        )
        figure.update_layout(
            xaxis_title=f"{x_axis} ({explained_pct.get(x_axis, 0):.1f}%)",
            yaxis_title=f"{y_axis} ({explained_pct.get(y_axis, 0):.1f}%)",
        )
        tabs = st.tabs(["Scores", "Explained variance"])
        pcoa_parameters = build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="pcoa",
            project=project_id,
            filters=active_filters,
            parameters={
                "input_stage": input_stage,
                "distance_metric": metric_label,
                "color_by": color_field,
            },
        )
        with tabs[0]:
            st.caption(
                f"Ordination cohort: {pcoa_plot_total:,} samples · "
                f"{pcoa_matrix.shape[1]:,} metabolite features"
            )
            if availability_text:
                st.caption(availability_text)
            if missing_caption:
                st.caption(missing_caption)
            st.plotly_chart(figure, use_container_width=True)
            # st.dataframe(scores, use_container_width=True, hide_index=True)
            download_cols = st.columns(2)
            download_button(
                download_cols[0],
                dataset_id,
                "Download Scores as CSV",
                dataframe_csv(plot_data[["sample_id", *components]]),
                export_filename(
                    dataset_id, "metabolomics_pcoa_scores", metric_label, "csv"
                ),
                "text/csv",
                key="met_pcoa_scores_csv",
            )
            download_button(
                download_cols[1],
                dataset_id,
                "Parameters YAML",
                metadata_yaml(pcoa_parameters),
                export_filename(
                    dataset_id,
                    "metabolomics_pcoa_scores",
                    f"{metric_label}_parameters",
                    "yaml",
                ),
                "application/x-yaml",
                key="met_pcoa_scores_yaml",
            )
            if color_field and color_field in categorical_ordination_fields:
                permanova = _permanova(
                    distance, plot_data[["sample_id", color_field]], color_field, 999
                )
                if not permanova.empty:
                    row = permanova.iloc[0]
                    st.markdown("**PERMANOVA results**")
                    permanova_display = pd.DataFrame(
                        [
                            {
                                "method name": "sample size",
                                "value": int(row["sample_size"]),
                                "Meaning": "Samples included",
                            },
                            {
                                "method name": "number of groups",
                                "value": int(row["number_of_groups"]),
                                "Meaning": "Groups compared",
                            },
                            {
                                "method name": "pseudo-F",
                                "value": row["pseudo_F"],
                                "Meaning": "Between- vs within-group variation",
                            },
                            {
                                "method name": "p-value",
                                "value": row["p_value"],
                                "Meaning": "Significance of group differences",
                            },
                            {
                                "method name": "permutations",
                                "value": int(row["permutations"]),
                                "Meaning": "Permutation tests performed",
                            },
                            {
                                "method name": "R²",
                                "value": row["R2"],
                                "Meaning": "Variance explained by grouping",
                            },
                        ]
                    )
                    st.dataframe(
                        permanova_display, use_container_width=True, hide_index=True
                    )
                else:
                    st.info("PERMANOVA requires at least two groups and three samples.")
            elif color_field:
                st.info("PERMANOVA is available for categorical metadata annotations.")
            else:
                st.info(
                    "Select a metadata category in Color by to calculate PERMANOVA."
                )
        with tabs[1]:
            if not explained.empty:
                explained_display = explained.copy()
                explained_display["proportion_explained"] = (
                    explained_display["proportion_explained"] * 100
                )
                variance_figure = px.bar(
                    explained_display,
                    x="component",
                    y="proportion_explained",
                    title="PCoA explained variance",
                )
                variance_figure.update_yaxes(title="Explained variance (%)")
                explained_display = pd.concat(
                    [
                        explained_display,
                        pd.DataFrame(
                            {
                                "component": ["Total (PCo1-PCo10)"],
                                "proportion_explained": [
                                    explained_display["proportion_explained"].sum()
                                ],
                            }
                        ),
                    ],
                    ignore_index=True,
                )
                variance_cols = st.columns([1.4, 1])
                variance_cols[0].plotly_chart(variance_figure, use_container_width=True)
                variance_cols[1].dataframe(
                    explained_display, use_container_width=True, hide_index=True
                )


if section == "Differential analysis":
    fields = _categorical_fields(cohort_metadata)
    if not fields:
        st.info("Differential analysis requires a categorical sample metadata field.")
        st.stop()
    controls = st.columns(4)
    input_stage = controls[0].selectbox(
        "Input matrix",
        ["imputed", "normalized", "transformed"],
        index=2,
        format_func=lambda key: STAGE_LABELS[key],
        key="met_diff_stage",
    )
    local_transform = controls[1].selectbox(
        "Local transformation", ["None", "log2", "log10"], key="met_diff_transform"
    )
    group_field = controls[2].selectbox(
        "Group metadata",
        fields,
        index=(
            fields.index(_default_group(fields))
            if _default_group(fields) in fields
            else 0
        ),
        format_func=_display_label,
        key="met_diff_group_field",
    )
    correction = controls[3].selectbox(
        "FDR correction",
        ["Benjamini-Hochberg", "Benjamini-Yekutieli"],
        key="met_diff_correction",
    )
    matrix, local_error = _local_transform(stages[input_stage], local_transform)
    if local_error:
        st.error(local_error)
        st.stop()
    available_groups = sorted(
        cohort_metadata[group_field].dropna().astype(str).unique()
    )
    selected_groups = st.multiselect(
        "Groups to compare",
        available_groups,
        default=available_groups[: min(2, len(available_groups))],
        key="met_diff_groups",
    )
    if len(selected_groups) < 2:
        st.info("Select at least two groups.")
        st.stop()
    pair_candidates = [
        field
        for field in cohort_metadata.columns
        if field != group_field and cohort_metadata[field].nunique() >= 2
    ]
    valid_pair_field = st.selectbox(
        "Pairing field", ["None", *pair_candidates], key="met_pair_field"
    )
    pair_field = None if valid_pair_field == "None" else valid_pair_field
    if len(selected_groups) == 2:
        methods = ["Welch's t-test", "Mann-Whitney U"]
        if pair_field:
            methods.extend(["Paired t-test", "Wilcoxon signed-rank"])
        method = st.selectbox("Test", methods, key="met_two_group_method")
        result = _two_group_differential(
            matrix,
            cohort_metadata,
            group_field,
            selected_groups[0],
            selected_groups[1],
            method,
            correction,
            pair_field,
        )
        result = _merge_annotations(result, annotations)
        fdr_threshold = st.slider(
            "FDR threshold", 0.001, 0.25, 0.05, key="met_diff_fdr"
        )
        fc_threshold = st.number_input(
            "Absolute log2FC threshold", 0.0, 10.0, 0.0, 0.25, key="met_diff_fc"
        )
        label_count = st.number_input(
            "Top labelled features", 0, 30, 8, key="met_diff_labels"
        )
        significant = result[
            (result.adjusted_p_value <= fdr_threshold)
            & (result.log2FC.abs() >= fc_threshold)
        ]
        st.session_state["met_differential_result"] = {
            "result": result,
            "significant": significant,
            "context": f"{selected_groups[1]} vs {selected_groups[0]} · FDR < {fdr_threshold:g} · {len(significant):,} significant features",
            "input_stage": input_stage,
        }
        figure = _volcano(result, fdr_threshold, fc_threshold, int(label_count))
        st.plotly_chart(figure, use_container_width=True)
        st.dataframe(result, use_container_width=True, hide_index=True)
        if not result.empty:
            feature = st.selectbox(
                "Inspect feature",
                result.feature_id.astype(str).tolist(),
                key="met_diff_feature",
            )
            style = st.radio(
                "Feature plot style",
                ["Box + points", "Violin + points"],
                horizontal=True,
                key="met_diff_feature_style",
            )
            plot_values = pd.DataFrame(
                {
                    "sample_id": matrix.index.astype(str),
                    "value": matrix[feature].to_numpy(),
                }
            ).merge(
                cohort_metadata[["sample_id", group_field]], on="sample_id", how="left"
            )
            plot_values = plot_values[
                plot_values[group_field].astype(str).isin(selected_groups)
            ]
            st.plotly_chart(
                _feature_distribution_plot(plot_values, group_field, style, feature),
                use_container_width=True,
            )
        download_results(
            dataset_id=dataset_id,
            analysis="metabolomics_differential",
            selection=f"{selected_groups[1]}_vs_{selected_groups[0]}",
            figure=figure,
            displayed=significant,
            full=result,
            parameters=build_analysis_metadata(
                dataset_id=dataset_id,
                analysis="differential_metabolites",
                project=project_id,
                filters=active_filters,
                parameters={
                    "input_stage": input_stage,
                    "local_transform": local_transform,
                    "group_field": group_field,
                    "groups": selected_groups,
                    "test": method,
                    "fdr_method": correction,
                },
            ),
            key="met_diff",
        )
    else:
        method = st.selectbox(
            "Test", ["One-way ANOVA", "Kruskal-Wallis"], key="met_multi_group_method"
        )
        result, posthoc = _multi_group_differential(
            matrix, cohort_metadata, group_field, selected_groups, method, correction
        )
        result = _merge_annotations(result, annotations)
        fdr_threshold = st.slider(
            "FDR threshold", 0.001, 0.25, 0.05, key="met_multi_fdr"
        )
        significant = result[result.adjusted_p_value <= fdr_threshold]
        st.session_state["met_differential_result"] = {
            "result": result,
            "significant": significant,
            "context": f"{method} across {len(selected_groups)} groups · FDR < {fdr_threshold:g} · {len(significant):,} significant features",
            "input_stage": input_stage,
        }
        st.dataframe(result, use_container_width=True, hide_index=True)
        if not posthoc.empty:
            with st.expander("Post-hoc results"):
                st.dataframe(posthoc, use_container_width=True, hide_index=True)
        feature_options = (
            significant.feature_id.astype(str).tolist()
            or result.feature_id.astype(str).head(50).tolist()
        )
        if feature_options:
            feature = st.selectbox(
                "Inspect feature", feature_options, key="met_multi_feature"
            )
            plot_values = pd.DataFrame(
                {
                    "sample_id": matrix.index.astype(str),
                    "value": matrix[feature].to_numpy(),
                }
            ).merge(
                cohort_metadata[["sample_id", group_field]], on="sample_id", how="left"
            )
            plot_values = plot_values[
                plot_values[group_field].astype(str).isin(selected_groups)
            ]
            st.plotly_chart(
                _feature_distribution_plot(
                    plot_values, group_field, "Box + points", feature
                ),
                use_container_width=True,
            )
        download_button(
            st,
            dataset_id,
            "Results CSV",
            dataframe_csv(result),
            export_filename(
                dataset_id, "metabolomics_multi_group_differential", method, "csv"
            ),
            "text/csv",
            key="met_multi_download",
        )
        if not posthoc.empty:
            download_button(
                st,
                dataset_id,
                "Post-hoc CSV",
                dataframe_csv(posthoc),
                export_filename(dataset_id, "metabolomics_posthoc", method, "csv"),
                "text/csv",
                key="met_posthoc_download",
            )


if section == "Heatmap":
    controls = st.columns(4)
    input_stage = controls[0].selectbox(
        "Input matrix",
        ["imputed", "normalized", "transformed"],
        index=2,
        format_func=lambda key: STAGE_LABELS[key],
        key="met_heat_stage",
    )
    source = controls[1].selectbox(
        "Feature source",
        [
            "Top variable metabolites/features",
            "Significant metabolites from Differential analysis",
            "Manually selected metabolites",
        ],
        key="met_heat_source",
    )
    scale = controls[2].selectbox(
        "Visualization scaling", ["None", "Row z-score"], key="met_heat_scale"
    )
    annotation = controls[3].selectbox(
        "Metadata annotation",
        _plot_metadata_options(_categorical_fields(cohort_metadata)),
        key="met_heat_annotation",
    )
    matrix = stages[input_stage]
    if source == "Top variable metabolites/features":
        top_n = st.number_input(
            "Number of features",
            5,
            min(200, matrix.shape[1]),
            min(40, matrix.shape[1]),
            key="met_heat_top",
        )
        features = matrix.var(axis=0, skipna=True).nlargest(int(top_n)).index.tolist()
    elif source == "Significant metabolites from Differential analysis":
        diff = st.session_state.get("met_differential_result")
        if not diff or diff.get("significant", pd.DataFrame()).empty:
            st.info("Run Differential analysis first to use significant metabolites.")
            st.stop()
        st.caption(diff.get("context", "Significant differential metabolites"))
        features = diff["significant"].feature_id.astype(str).tolist()
    else:
        labels = _feature_labels(matrix.columns.astype(str).tolist(), annotations)
        selected = st.multiselect(
            "Metabolites/features",
            list(labels),
            format_func=lambda value: labels[value],
            key="met_heat_manual",
        )
        features = selected
    if not features:
        st.info("Select at least one feature for the heatmap.")
        st.stop()
    heatmap = matrix.loc[
        :, [feature for feature in features if feature in matrix.columns]
    ].copy()
    if scale == "Row z-score":
        heatmap_t = heatmap.T
        heatmap_t = heatmap_t.sub(heatmap_t.mean(axis=1), axis=0).div(
            heatmap_t.std(axis=1, ddof=1).replace(0, np.nan), axis=0
        )
        heatmap = heatmap_t.T
    cluster_features = st.checkbox(
        "Cluster metabolites/features", value=True, key="met_cluster_features"
    )
    cluster_samples = st.checkbox(
        "Cluster samples", value=True, key="met_cluster_samples"
    )
    if cluster_samples and heatmap.shape[0] > 2:
        sample_linkage = linkage(
            heatmap.fillna(0).to_numpy(), method="average", metric="euclidean"
        )
        sample_order = heatmap.index[leaves_list(sample_linkage)]
        heatmap = heatmap.loc[sample_order]
    if cluster_features and heatmap.shape[1] > 2:
        feature_linkage = linkage(
            heatmap.fillna(0).T.to_numpy(), method="average", metric="euclidean"
        )
        feature_order = heatmap.columns[leaves_list(feature_linkage)]
        heatmap = heatmap.loc[:, feature_order]
    display = heatmap.T
    figure = px.imshow(
        display,
        aspect="auto",
        color_continuous_scale="Viridis",
        title="Metabolomics heatmap",
    )
    figure.update_layout(xaxis_title="Sample", yaxis_title="Feature")
    st.plotly_chart(figure, use_container_width=True)
    download_results(
        dataset_id=dataset_id,
        analysis="metabolomics_heatmap",
        selection=source,
        figure=figure,
        matrix=heatmap,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="heatmap",
            project=project_id,
            filters=active_filters,
            parameters={
                "input_stage": input_stage,
                "feature_source": source,
                "scaling": scale,
                "metadata_annotation": annotation,
            },
        ),
        key="met_heatmap",
    )


if section == "Feature explorer":
    input_stage = st.selectbox(
        "Input matrix",
        ["imputed", "normalized", "transformed"],
        index=2,
        format_func=lambda key: STAGE_LABELS[key],
        key="met_feature_stage",
    )
    matrix = stages[input_stage]
    labels = _feature_labels(matrix.columns.astype(str).tolist(), annotations)
    feature = st.selectbox(
        "Feature",
        list(labels),
        format_func=lambda value: labels[value],
        key="met_feature_selected",
    )
    st.session_state["met_selected_feature"] = {
        "feature_id": feature,
        "input_stage": input_stage,
    }
    info = _annotation_display(feature, annotations)
    title = (
        labels.get(feature, feature).split(" | ")[1]
        if " | " in labels.get(feature, feature)
        else feature
    )
    st.markdown(f"**{title}**")
    st.dataframe(info, use_container_width=True, hide_index=True)
    fields = _categorical_fields(cohort_metadata)
    if not fields:
        st.info("No categorical metadata field is available for distribution plotting.")
        st.stop()
    controls = st.columns(2)
    group_field = controls[0].selectbox(
        "Visualize by",
        fields,
        index=(
            fields.index(_default_group(fields))
            if _default_group(fields) in fields
            else 0
        ),
        format_func=_display_label,
        key="met_feature_group",
    )
    style = controls[1].selectbox(
        "Plot style", ["Box + points", "Violin + points"], key="met_feature_style"
    )
    plot_data = pd.DataFrame(
        {"sample_id": matrix.index.astype(str), "value": matrix[feature].to_numpy()}
    ).merge(cohort_metadata[["sample_id", group_field]], on="sample_id", how="left")
    st.caption(
        f"{len(plot_data):,} samples · median {plot_data.value.median():.3g} · "
        f"IQR {plot_data.value.quantile(0.25):.3g}-{plot_data.value.quantile(0.75):.3g}"
    )
    figure = _feature_distribution_plot(plot_data, group_field, style, title)
    st.plotly_chart(figure, use_container_width=True)
    download_results(
        dataset_id=dataset_id,
        analysis="metabolomics_feature_explorer",
        selection=feature,
        figure=figure,
        displayed=plot_data,
        parameters=build_analysis_metadata(
            dataset_id=dataset_id,
            analysis="feature_explorer",
            project=project_id,
            filters=active_filters,
            parameters={
                "input_stage": input_stage,
                "feature_id": feature,
                "group_by": group_field,
            },
        ),
        key="met_feature_download",
    )
