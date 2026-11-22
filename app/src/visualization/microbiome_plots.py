import pandas as pd
import plotly.express as px


def paired_plot(data: pd.DataFrame, metric: str, treatment: str):
    d = data[data.treatment_id.isin(["DMSO", treatment])].copy()
    d["condition"] = d.treatment_id.map({"DMSO": "Control", treatment: "Treatment"})
    return px.line(
        d,
        x="condition",
        y=metric,
        line_group="pair_id",
        markers=True,
        color="donor_id",
        hover_data=["sample_id"],
        title=f"{metric}: matched pairs",
    )


def composition_plot(
    long: pd.DataFrame,
    metadata: pd.DataFrame,
    taxonomy: pd.DataFrame,
    level: str = "genus",
    top_n: int = 20,
):
    d = long.merge(
        metadata[["sample_id", "treatment_id", "donor_id"]], on="sample_id"
    ).merge(taxonomy[["feature_id", level]], on="feature_id")
    top = d.groupby(level).value.mean().nlargest(top_n).index
    d[level] = d[level].where(d[level].isin(top), "Other")
    d = d.groupby(
        ["sample_id", "treatment_id", "donor_id", level], as_index=False
    ).value.sum()
    return px.bar(
        d,
        x="sample_id",
        y="value",
        color=level,
        facet_row="donor_id",
        hover_data=["treatment_id"],
        title=f"Top {top_n} taxa at {level} level",
    )
