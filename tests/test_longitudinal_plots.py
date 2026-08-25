import pandas as pd

from src.visualization.longitudinal_plots import (
    MISSING_LABEL,
    build_longitudinal_timeline,
    categorical_metadata_columns,
    display_label,
    longitudinal_plot_data,
    numeric_metadata_columns,
    patient_order_values,
)


def test_longitudinal_plot_data_parses_dates_and_orders_patients():
    metadata = pd.DataFrame(
        {
            "sample_id": ["s2", "s1", "s3"],
            "patient_id": ["Patient_02", "Patient_01", "Patient_01"],
            "collection_date": ["2024-05-01", "2024-01-01", None],
            "treatment_status": ["Post-chemo", None, "Pre-chemo"],
            "sample_type": ["Blood", "Stool", "Stool"],
            "drug_auc": [12.5, None, 9.1],
        }
    )

    data = longitudinal_plot_data(metadata)

    assert patient_order_values(data) == ["Patient_01", "Patient_02"]
    assert data["_collection_date"].notna().sum() == 2


def test_metadata_column_detection_separates_categorical_and_numeric_fields():
    metadata = pd.DataFrame(
        {
            "sample_id": ["s1", "s2", "s3"],
            "patient_id": ["p1", "p2", "p3"],
            "treatment_status": ["Pre-chemo", "Post-chemo", None],
            "sample_type": ["Stool", "Stool", "Blood"],
            "drug_auc": [11.0, 14.2, None],
            "binary_numeric": [0, 1, 1],
        }
    )

    assert "treatment_status" in categorical_metadata_columns(metadata)
    assert "sample_type" in categorical_metadata_columns(metadata)
    assert "drug_auc" in numeric_metadata_columns(metadata)
    assert "binary_numeric" not in numeric_metadata_columns(metadata)
    assert display_label("drug_auc") == "Drug AUC"
    assert display_label("patient_id") == "Patient ID"
    assert (
        display_label("drug_concentration_clinical_md")
        == "Drug Concentration (Clinical metadata)"
    )


def test_timeline_handles_missing_dates_and_missing_color_values():
    metadata = pd.DataFrame(
        {
            "sample_id": ["s1", "s2", "s3"],
            "patient_id": ["Patient_01", "Patient_01", "Patient_02"],
            "collection_date": ["2024-01-01", "2024-03-01", None],
            "treatment_status": ["Pre-chemo", None, "Control"],
            "relative_timepoint": ["Day_-35", "Day_24", None],
            "sample_type": ["Stool", "Stool", "Blood"],
            "days_from_treatment_start": [-35, 24, None],
        }
    )

    fig = build_longitudinal_timeline(
        metadata,
        color_col="treatment_status",
        connect_points=True,
    )

    scatter_names = {trace.name for trace in fig.data if trace.mode == "markers"}
    assert MISSING_LABEL in scatter_names
    assert any(trace.mode == "lines" for trace in fig.data)
    assert "Patient:" in fig.data[0].hovertemplate
    assert "Relative Timepoint:" in fig.data[0].hovertemplate
    assert "Days From Treatment Start:" in fig.data[0].hovertemplate


def test_timeline_adds_original_value_size_legend():
    metadata = pd.DataFrame(
        {
            "sample_id": ["s1", "s2", "s3", "s4"],
            "patient_id": ["Patient_01", "Patient_01", "Patient_02", "Patient_02"],
            "collection_date": [
                "2024-01-01",
                "2024-03-01",
                "2024-01-15",
                "2024-04-01",
            ],
            "diet_sample_md": ["vegetarian", "vegetarian", "omnivore", "omnivore"],
            "drug_concentration_clinical_md": [1.2, 4.5, 8.0, 12.3],
            "sample_type_sample_md": ["Stool", "Stool", "Stool", "Stool"],
        }
    )

    fig = build_longitudinal_timeline(
        metadata,
        sample_type_col="sample_type_sample_md",
        color_col="diet_sample_md",
        size_col="drug_concentration_clinical_md",
        connect_points=True,
    )

    size_traces = [trace for trace in fig.data if trace.legendgroup == "size_legend"]
    assert len(size_traces) == 4
    assert size_traces[0].legendgrouptitle.text == (
        "Drug Concentration (Clinical metadata)"
    )
    assert [trace.name for trace in size_traces] == ["1.2", "4.5", "8", "12.3"]
    assert fig.layout.legend.title.text == "Diet (Sample metadata)"


def test_timeline_displays_compact_patient_group_headers():
    metadata = pd.DataFrame(
        {
            "sample_id": ["s1", "s2", "s3", "s4"],
            "patient_id": ["Patient_01", "Patient_02", "Patient_03", "Patient_04"],
            "collection_date": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"],
            "sex": ["Female", "Female", "Male", None],
            "sample_type": ["Stool", "Stool", "Blood", "Stool"],
        }
    )

    fig = build_longitudinal_timeline(
        metadata,
        patient_order=["Patient_01", "Patient_02", "Patient_03", "Patient_04"],
        patient_group_labels={
            "Patient_01": "Female",
            "Patient_02": "Female",
            "Patient_03": "Male",
            "Patient_04": MISSING_LABEL,
        },
        grouping_title="Sex",
    )

    annotation_text = {
        annotation.text.replace("<b>", "").replace("</b>", "")
        for annotation in fig.layout.annotations
    }
    assert {"Female", "Male", MISSING_LABEL}.issubset(annotation_text)
    assert fig.layout.yaxis.title.text == "Patient"
    assert list(fig.layout.yaxis.ticktext) == [
        "Patient_01",
        "Patient_02",
        "Patient_03",
        "Patient_04",
    ]
    assert all(shape.type == "line" for shape in fig.layout.shapes)
