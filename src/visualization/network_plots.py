from __future__ import annotations
import networkx as nx
import pandas as pd
import plotly.graph_objects as go
from io import BytesIO


def matrix_network(
    matrix: pd.DataFrame, threshold: float = 0.6, bipartite: bool = False
) -> go.Figure:
    g = nx.Graph()
    labels = list(matrix.index)
    g.add_nodes_from(labels)
    if bipartite:
        g.add_nodes_from(matrix.columns)
        for i in matrix.index:
            for j in matrix.columns:
                if abs(matrix.loc[i, j]) >= threshold:
                    g.add_edge(i, j, weight=matrix.loc[i, j])
    else:
        for i in range(len(labels)):
            for j in range(i):
                if matrix.iloc[i, j] >= threshold:
                    g.add_edge(labels[i], labels[j], weight=matrix.iloc[i, j])
    pos = nx.spring_layout(g, seed=42)
    ex = []
    ey = []
    for a, b in g.edges:
        ex += [pos[a][0], pos[b][0], None]
        ey += [pos[a][1], pos[b][1], None]
    edge = go.Scatter(
        x=ex,
        y=ey,
        mode="lines",
        line=dict(width=0.8, color="#a9b2b8"),
        hoverinfo="none",
    )
    node = go.Scatter(
        x=[pos[n][0] for n in g],
        y=[pos[n][1] for n in g],
        mode="markers+text",
        text=list(g),
        textposition="top center",
        marker=dict(size=10, color="#2e6687"),
    )
    return go.Figure(
        [edge, node],
        layout=go.Layout(
            showlegend=False,
            margin=dict(l=10, r=10, t=30, b=10),
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
        ),
    )


def matrix_network_tables(
    matrix: pd.DataFrame, threshold: float = 0.6, bipartite: bool = False
) -> tuple[pd.DataFrame, pd.DataFrame]:
    nodes = []
    edges = []
    if bipartite:
        nodes = [{"node_id": x, "node_type": "source"} for x in matrix.index] + [
            {"node_id": x, "node_type": "target"} for x in matrix.columns
        ]
        edges = [
            {"source": i, "target": j, "weight": float(matrix.loc[i, j])}
            for i in matrix.index
            for j in matrix.columns
            if abs(matrix.loc[i, j]) >= threshold
        ]
    else:
        nodes = [{"node_id": x, "node_type": "node"} for x in matrix.index]
        edges = [
            {
                "source": matrix.index[i],
                "target": matrix.index[j],
                "weight": float(matrix.iloc[i, j]),
            }
            for i in range(len(matrix))
            for j in range(i)
            if matrix.iloc[i, j] >= threshold
        ]
    return pd.DataFrame(nodes), pd.DataFrame(
        edges, columns=["source", "target", "weight"]
    )


def graphml_bytes(nodes: pd.DataFrame, edges: pd.DataFrame) -> bytes:
    graph = nx.Graph()
    for row in nodes.itertuples(index=False):
        graph.add_node(str(row.node_id), node_type=str(row.node_type))
    for row in edges.itertuples(index=False):
        graph.add_edge(str(row.source), str(row.target), weight=float(row.weight))
    stream = BytesIO()
    nx.write_graphml(graph, stream)
    return stream.getvalue()
