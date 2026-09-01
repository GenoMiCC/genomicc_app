import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def volcano(results: pd.DataFrame, title: str = "Volcano plot") -> go.Figure:
    d = results.copy()
    d["-log10(FDR)"] = -np.log10(d.fdr.clip(lower=1e-300))
    d["Significant"] = d.fdr < 0.05
    return px.scatter(
        d,
        x="effect_size",
        y="-log10(FDR)",
        color="Significant",
        hover_name="feature_id",
        title=title,
        color_discrete_map={True: "#b33b31", False: "#83919a"},
    )


def heatmap(matrix: pd.DataFrame, title: str = "Heatmap") -> go.Figure:
    return px.imshow(
        matrix, aspect="auto", color_continuous_scale="RdBu_r", title=title
    )
