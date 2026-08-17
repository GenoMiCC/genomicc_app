import pandas as pd
import plotly.express as px


def score_plot(
    scores: pd.DataFrame, metadata: pd.DataFrame, x: str, y: str, color: str
):
    d = scores.merge(metadata, on="sample_id")
    return px.scatter(
        d,
        x=x,
        y=y,
        color=color,
        symbol="donor_id",
        hover_data=["sample_id", "treatment_id", "donor_id"],
    )
