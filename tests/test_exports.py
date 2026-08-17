from pathlib import Path
import pandas as pd
import plotly.express as px
import yaml
from src.services.exports import (
    build_analysis_metadata,
    dataframe_csv,
    export_filename,
    figure_html,
    metadata_yaml,
    sanitize_filename,
)
from src.visualization.network_plots import graphml_bytes, matrix_network_tables


def test_dataset_aware_filename_is_sanitized():
    name = export_filename("example_P1_001", "HMDB enrichment", "Drug 05", "csv")
    assert (
        name == "example_P1_001_HMDB_enrichment_Drug_05.csv"
        and "results.csv" not in name
    )


def test_analysis_metadata_is_serializable():
    metadata = build_analysis_metadata(
        dataset_id="example_P1_001",
        analysis="pcoa",
        project="P1",
        parameters={"distance_metric": "braycurtis"},
    )
    assert (
        yaml.safe_load(metadata_yaml(metadata))["parameters"]["distance_metric"]
        == "braycurtis"
    )


def test_exports_are_in_memory_and_do_not_change_source(tmp_path):
    source = tmp_path / "source.csv"
    source.write_text("a\n1\n")
    before = source.read_bytes()
    data = dataframe_csv(pd.DataFrame({"a": [1]}))
    html = figure_html(px.scatter(x=[1], y=[2]))
    assert (
        data
        and html
        and source.read_bytes() == before
        and list(tmp_path.iterdir()) == [source]
    )


def test_thresholded_network_tables_and_graphml():
    matrix = pd.DataFrame(
        [[1, 0.8, 0.2], [0.8, 1, 0.7], [0.2, 0.7, 1]],
        index=list("ABC"),
        columns=list("ABC"),
    )
    nodes, edges = matrix_network_tables(matrix, 0.75)
    assert (
        len(nodes) == 3
        and len(edges) == 1
        and b"graphml" in graphml_bytes(nodes, edges)
    )
