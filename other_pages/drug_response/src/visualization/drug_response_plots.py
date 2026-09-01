import pandas as pd
import plotly.express as px


def question(text: str) -> None:
    import streamlit as st

    st.markdown(f"**Biological question**  \n{text}")


def pair_group_plot(summary: pd.DataFrame):
    return px.box(
        summary,
        x="structural_group",
        y="mean_bray_curtis",
        points="all",
        hover_data=["drug_1", "drug_2", "n_donors", "tanimoto_similarity"],
        labels={
            "mean_bray_curtis": "Mean within-donor Bray–Curtis",
            "structural_group": "Structural group",
        },
    )


def donor_variability_plot(data: pd.DataFrame, metric: str):
    if metric == "Shannon":
        x, y = "mean_delta_shannon", "sd_delta_shannon"
    else:
        x, y = "mean_bray_curtis", "sd_bray_curtis"
    return px.scatter(
        data,
        x=x,
        y=y,
        hover_name="drug",
        hover_data=["n_donors"],
        labels={x: "Mean response", y: "Between-donor variability (SD)"},
    )


def ranked_associations(data: pd.DataFrame, label: str = "candidate_metabolite"):
    return px.bar(
        data.sort_values("rho"),
        x="rho",
        y=label,
        orientation="h",
        color="fdr",
        color_continuous_scale="Blues_r",
    )
