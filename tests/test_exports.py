from base64 import b64encode
from contextlib import nullcontext
from csv import QUOTE_NONNUMERIC, reader
from io import StringIO
from pathlib import Path
import pandas as pd
import plotly.express as px
import yaml
from src.components.downloads import download_button
from src.services.exports import (
    build_analysis_metadata,
    dataframe_csv,
    export_filename,
    figure_html,
    matrix_csv,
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


def test_csv_exports_protect_text_and_preserve_numeric_measurements():
    formula_like = [
        "=1+1",
        " +1+1",
        "-1+1",
        "@label",
        "\tlabel",
        "\rlabel",
        "\nlabel",
        "\x00label",
        "\ufeff＝1＋1",
    ]
    ordinary = 'Section, "one"\rcontinued'
    data = pd.DataFrame(
        {
            "=Label": pd.Series([*formula_like, ordinary], dtype="string"),
            "value": -2.5,
        }
    )
    original = data.copy()

    rows = list(
        reader(
            StringIO(dataframe_csv(data).decode(), newline=""),
            quoting=QUOTE_NONNUMERIC,
        )
    )

    assert rows == [
        ["'=Label", "value"],
        *[["'" + value, -2.5] for value in formula_like],
        [ordinary, -2.5],
    ]
    pd.testing.assert_frame_equal(data, original)


def test_matrix_csv_protects_row_and_column_levels_and_names():
    data = pd.DataFrame(
        [[-3]],
        index=pd.MultiIndex.from_tuples([("=Run", "@Sample")], names=["-Batch", "=ID"]),
        columns=pd.MultiIndex.from_tuples(
            [("=Feature", "+Unit")], names=["+Group", "-Scale"]
        ),
    )

    rows = list(
        reader(StringIO(matrix_csv(data).decode(), newline=""), quoting=QUOTE_NONNUMERIC)
    )

    assert rows == [
        ["'+Group", "", "'=Feature"],
        ["'-Scale", "", "'+Unit"],
        ["'-Batch", "'=ID", ""],
        ["'=Run", "'@Sample", -3.0],
    ]


def test_upload_download_is_delivered_without_a_shared_media_url(monkeypatch):
    frames = []
    monkeypatch.setattr(
        "src.components.downloads.components.html",
        lambda html, **kwargs: frames.append(html),
    )
    payload = b"sample_id\nS1\n"
    download_button(
        nullcontext(),
        "temporary_upload",
        "Results CSV",
        payload,
        "results.csv",
        "text/csv",
        key="download",
    )
    (frame,) = frames
    assert f"data:text/csv;base64,{b64encode(payload).decode('ascii')}" in frame
    assert 'download="results.csv"' in frame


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
