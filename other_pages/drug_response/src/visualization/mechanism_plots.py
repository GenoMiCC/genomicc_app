import plotly.graph_objects as go
import pandas as pd


def candidate_flow(
    drug: str, metabolite: str, associations: pd.DataFrame, max_species: int = 8
) -> go.Figure:
    top = associations.reindex(
        associations.rho.abs().sort_values(ascending=False).index
    ).head(max_species)
    labels = [drug, metabolite, *top.species.tolist()]
    source = [0, *([1] * len(top))]
    target = [1, *range(2, len(labels))]
    values = [1, *top.rho.abs().clip(lower=0.05).tolist()]
    return go.Figure(
        go.Sankey(
            node=dict(label=labels),
            link=dict(source=source, target=target, value=values),
        ),
        layout_title_text="Candidate association flow (not a causal pathway)",
    )
