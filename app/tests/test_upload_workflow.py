from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
from streamlit.runtime.forward_msg_cache import populate_hash_if_needed
from streamlit.runtime.memory_uploaded_file_manager import MemoryUploadedFileManager
from streamlit.runtime.uploaded_file_manager import UploadedFileRec
from streamlit.testing.v1 import AppTest

from src.components.upload_session import configure_upload_privacy
from src.data.ingestion import (
    build_temporary_dataset,
    canonicalize_microbe_metabolite_table,
    detect_microbe_metabolite_structure,
    load_example_upload_bundle,
    read_processed_file,
    suggest_microbe_metabolite_column,
    validate_microbe_metabolite_experiment,
    validate_upload_bundle,
)
from src.data.loaders import load_dataset_matrix, load_dataset_role


def frames():
    meta = pd.DataFrame(
        {
            "sample_id": ["S1", "S2", "S3"],
            "project_id": "P1",
            "donor_id": ["D1", "D1", "D2"],
        }
    )
    micro = pd.DataFrame(
        {
            "sample_id": ["S1", "S2", "S3"],
            "ASV1": [0.2, 0.3, 0.4],
            "ASV2": [0.8, 0.7, 0.6],
        }
    )
    met = pd.DataFrame(
        {"sample_id": ["S2", "S3", "S4"], "M1": [1.0, 2.0, 3.0], "M2": [4.0, 5.0, 6.0]}
    )
    return meta, micro, met


def test_microbiome_only_missing_taxonomy_is_warning_not_error():
    meta, micro, _ = frames()
    report = validate_upload_bundle(meta, microbiome=micro)
    assert report["valid"]
    assert report["capabilities"]["microbiome_alpha_diversity"]
    assert not report["capabilities"]["microbiome_composition"]
    assert any("Taxonomy not supplied" in x for x in report["warnings"])


def test_metabolomics_only_without_annotations_keeps_ordination():
    meta, _, met = frames()
    met = met[met.sample_id.isin(meta.sample_id)]
    report = validate_upload_bundle(meta, metabolomics=met)
    assert report["valid"]
    assert report["capabilities"]["metabolomics_ordination"]
    assert not report["capabilities"]["hmdb_enrichment"]


def test_multiomics_keeps_only_samples_connected_across_every_file():
    meta, micro, met = frames()
    report = validate_upload_bundle(meta, microbiome=micro, metabolomics=met)
    assert report["valid"]
    assert report["overlap"] == {
        "metadata_samples": 3,
        "connected_samples": 2,
        "input_samples": {"microbiome": 3, "metabolomics": 3},
        "dropped_samples": {"metadata": 1, "microbiome": 1, "metabolomics": 1},
    }
    assert set(report["tables"]["sample_metadata"].sample_id) == {"S2", "S3"}
    assert (
        len(report["tables"]["microbiome"]) == 2
        and len(report["tables"]["metabolomics"]) == 2
    )


def test_annotation_feature_mismatch_warns():
    meta, micro, _ = frames()
    tax = pd.DataFrame({"feature_id": ["ASV1"], "genus": ["A"]})
    report = validate_upload_bundle(meta, microbiome=micro, taxonomy=tax)
    assert report["valid"] and any(
        "missing annotations for 1" in x for x in report["warnings"]
    )


def test_duplicate_and_non_numeric_features_are_errors():
    meta, micro, _ = frames()
    bad = pd.concat([meta, meta.iloc[[0]]], ignore_index=True)
    assert not validate_upload_bundle(bad, microbiome=micro)["valid"]
    micro["ASV2"] = "bad"
    assert not validate_upload_bundle(meta, microbiome=micro)["valid"]


def test_long_abundance_is_normalized():
    meta, _, _ = frames()
    long = pd.DataFrame(
        {
            "sample_id": ["S1", "S1", "S2", "S2"],
            "feature_id": ["A", "B", "A", "B"],
            "value": [1, 2, 3, 4],
        }
    )
    report = validate_upload_bundle(meta, metabolomics=long)
    assert report["valid"] and list(report["tables"]["metabolomics"].columns) == [
        "sample_id",
        "A",
        "B",
    ]


def test_temporary_dataset_uses_in_memory_loader(monkeypatch):
    def reject_disk_write(*args, **kwargs):
        raise AssertionError("Creating an upload record must not write to disk")

    monkeypatch.setattr("tempfile.mkdtemp", reject_disk_write)
    monkeypatch.setattr(pd.DataFrame, "to_csv", reject_disk_write)
    monkeypatch.setattr(pd.DataFrame, "to_parquet", reject_disk_write)
    meta, micro, _ = frames()
    report = validate_upload_bundle(meta, microbiome=micro)
    record = build_temporary_dataset(
        dataset_name="Upload",
        validated=report,
    )
    loaded = load_dataset_matrix(record, "microbiome")
    loaded_meta = load_dataset_role(record, "sample_metadata")
    assert (
        record["dataset_id"].startswith("temporary_")
        and "dataset_path" not in record
        and len(loaded) == 6
        and len(loaded_meta) == 3
    )
    assert loaded["processing_version"].eq("uploaded").all()
    loaded_meta.loc[0, "sample_id"] = "edited"
    assert load_dataset_role(record, "sample_metadata").loc[0, "sample_id"] != "edited"


def test_multiomics_accepts_a_session_record_without_a_project_id():
    example = load_example_upload_bundle()
    report = validate_upload_bundle(
        example["sample_metadata"],
        amplicon=example["amplicon"],
        metabolomics=example["metabolomics"],
    )
    record = build_temporary_dataset(dataset_name="Multi-omics upload", validated=report)
    assert record.pop("project_id") == "P1"

    app = AppTest.from_file("app.py", default_timeout=15).run()
    app.session_state["temporary_datasets"] = [record]
    app.session_state["multi_dataset"] = record["dataset_id"]
    app.switch_page("pages/8_Multi_Omics_Integration.py").run()

    assert not app.exception
    assert app.selectbox(key="multi_dataset").value == record["dataset_id"]
    assert "Strongest associations" in {header.value for header in app.subheader}


def test_clear_upload_removes_session_tables_results_and_raw_files(monkeypatch):
    manager = MemoryUploadedFileManager("/mock/upload")
    raw = UploadedFileRec("file", "example.csv", "text/csv", b"sample_id\nS1\n")
    manager.add_file("test session id", raw)
    manager.add_file("separate session", raw)
    monkeypatch.setattr(
        "streamlit.testing.v1.local_script_runner.MemoryUploadedFileManager",
        lambda _: manager,
    )
    meta, micro, _ = frames()
    report = validate_upload_bundle(meta, microbiome=micro)
    record = build_temporary_dataset(dataset_name="Upload", validated=report)

    app = AppTest.from_file("app.py", default_timeout=15).run()
    app.switch_page("pages/2_Upload_And_Explore.py")
    app.session_state["temporary_datasets"] = [record]
    app.session_state["active_temporary_dataset_id"] = record["dataset_id"]
    app.session_state["upload_workspace"] = {"validation": report}
    app.session_state["met_pca_result"] = {"scores": micro}
    app.run()
    assert not app.exception
    old_file_widgets = {widget.proto.id for widget in app.get("file_uploader")}
    assert old_file_widgets

    app.sidebar.button(key="clear_upload_session").click().run()

    assert not app.exception
    assert "temporary_datasets" not in app.session_state
    assert "upload_workspace" not in app.session_state
    assert "met_pca_result" not in app.session_state
    assert app.session_state["upload_generation"] == 1
    new_file_widgets = {widget.proto.id for widget in app.get("file_uploader")}
    assert new_file_widgets and old_file_widgets.isdisjoint(new_file_widgets)
    assert manager.get_files("test session id", [raw.file_id]) == []
    assert manager.get_files("separate session", [raw.file_id]) == [raw]


def test_streamlit_shuts_down_disconnected_sessions_and_bypasses_message_cache(monkeypatch):
    manager = SimpleNamespace(disconnect_session=Mock(), close_session=Mock())
    monkeypatch.setattr("src.components.upload_session.exists", lambda: True)
    monkeypatch.setattr(
        "src.components.upload_session.get_instance",
        lambda: SimpleNamespace(_session_mgr=manager),
    )
    configure_upload_privacy()

    manager.disconnect_session("upload session")
    manager.close_session.assert_called_once_with("upload session")
    message = ForwardMsg()
    message.delta.new_element.text.body = "Synthetic table contents " * 1000
    populate_hash_if_needed(message)
    assert not message.metadata.cacheable


def test_amplicon_wgs_metabolomics_and_proteomics_are_supported():
    example = load_example_upload_bundle()
    report = validate_upload_bundle(
        example["sample_metadata"],
        amplicon=example["amplicon"],
        wgs=example["wgs"],
        metabolomics=example["metabolomics"],
        proteomics=example["proteomics"],
    )
    assert report["valid"]
    assert report["overlap"]["connected_samples"] == 6
    assert report["capabilities"]["proteomics_preview"]
    assert report["capabilities"]["multiomics_association"]


def test_preloaded_examples_have_six_linked_samples_and_eight_features():
    example = load_example_upload_bundle()
    assert set(example) == {
        "sample_metadata",
        "amplicon",
        "wgs",
        "metabolomics",
        "proteomics",
    }
    assert len(example["sample_metadata"]) == 6
    assert (example["sample_metadata"].treatment == "DMSO").sum() == 3
    assert (example["sample_metadata"].treatment == "example_treatment").sum() == 3
    assert all(
        table.shape == (6, 9)
        for role, table in example.items()
        if role != "sample_metadata"
    )
    assert all(
        set(table.sample_id) == set(example["sample_metadata"].sample_id)
        for role, table in example.items()
        if role != "sample_metadata"
    )


def test_at_least_one_omics_table_is_required():
    meta, _, _ = frames()
    report = validate_upload_bundle(meta)
    assert not report["valid"]
    assert "at least one" in report["errors"][0].lower()


def microbe_metabolite_examples():
    strains = [f"Strain {i:02d}" for i in range(1, 21)]
    metabolites = [f"Metabolite {i:02d}" for i in range(1, 11)]
    rows = []
    for strain_index, strain in enumerate(strains, start=1):
        for replicate in ["Rep1", "Rep2"]:
            for metabolite_index, metabolite in enumerate(metabolites, start=1):
                rows.append(
                    {
                        "compound": metabolite,
                        "species": strain,
                        "replicate": replicate,
                        "index_column": strain,
                        "concentration_uM": float(strain_index + metabolite_index),
                    }
                )
    long = pd.DataFrame(rows)
    wide = long.pivot(
        index=["species", "replicate", "index_column"],
        columns="compound",
        values="concentration_uM",
    ).reset_index()
    wide.columns.name = None
    metadata = pd.DataFrame(
        {
            "index_column": strains,
            "growth_condition": ["Anaerobic", "Aerobic"] * 10,
        }
    )
    return long, wide, metadata


def test_microbe_metabolite_long_and_wide_canonicalize_equivalently():
    long, wide, _ = microbe_metabolite_examples()
    long_mapping = {
        "metabolite": "compound",
        "measurement_value": "concentration_uM",
        "species_or_strain": "species",
        "connection_id": "index_column",
        "replicate": "replicate",
        "sample_name": None,
    }
    wide_mapping = {
        "species_or_strain": "species",
        "connection_id": "index_column",
        "replicate": "replicate",
        "sample_name": None,
        "metabolite_columns": [col for col in wide.columns if col.startswith("Metabolite")],
    }
    long_canonical = canonicalize_microbe_metabolite_table(long, "long", long_mapping)
    wide_canonical = canonicalize_microbe_metabolite_table(wide, "wide", wide_mapping)
    sort_cols = ["species_or_strain", "replicate", "metabolite"]
    pd.testing.assert_frame_equal(
        long_canonical.sort_values(sort_cols).reset_index(drop=True),
        wide_canonical.sort_values(sort_cols).reset_index(drop=True),
    )
    report = validate_microbe_metabolite_experiment(long_canonical)
    assert report["valid"]
    assert report["microbe_metabolite_summary"]["strains"] == 20
    assert report["microbe_metabolite_summary"]["metabolites"] == 10
    assert any("Metadata not supplied" in x for x in report["information"])


def test_microbe_metabolite_metadata_connection_is_optional_and_counted():
    long, _, metadata = microbe_metabolite_examples()
    canonical = canonicalize_microbe_metabolite_table(
        long,
        "long",
        {
            "metabolite": "compound",
            "measurement_value": "concentration_uM",
            "species_or_strain": "species",
            "connection_id": "index_column",
            "replicate": "replicate",
        },
    )
    report = validate_microbe_metabolite_experiment(
        canonical, metadata, metadata_connection_col="index_column"
    )
    assert report["valid"]
    assert report["overlap"]["metadata_matched"] == 20
    assert report["overlap"]["metadata_unmatched"] == 0


def test_microbe_metabolite_detection_and_suggestions_are_rule_based():
    long, wide, _ = microbe_metabolite_examples()
    assert detect_microbe_metabolite_structure(long)["format"] == "long"
    assert detect_microbe_metabolite_structure(wide)["format"] == "wide"
    assert (
        suggest_microbe_metabolite_column(["abundance", "concentration"], "measurement_value")
        == "concentration"
    )
    assert suggest_microbe_metabolite_column(["species_name"], "species_or_strain") == "species_name"


def test_excel_processed_file_loader_is_shared():
    _, wide, _ = microbe_metabolite_examples()
    buffer = BytesIO()
    wide.to_excel(buffer, index=False)
    loaded = read_processed_file("microbe_metabolite_wide_example.xlsx", buffer.getvalue())
    assert loaded.shape == wide.shape
    assert list(loaded.columns) == list(wide.columns)


def test_navigation_titles_are_explicitly_capitalized():
    source = Path("app.py").read_text()
    expected = [
        "Home",
        "Data Explorer",
        "Upload & Explore",
        "Metadata Overview",
        "Cross-Dataset Overview",
        "Microbiome",
        "Metabolomics",
        "Multi-Omics Integration",
        "Metabolite-Microbe Explorer",
        "Help And Data Guide",
    ]
    assert all(f'title="{title}"' in source for title in expected)
    assert 'title="Overview"' not in source
    assert Path("pages/2_Upload_And_Explore.py").exists()
