import pandas as pd
import streamlit as st

from src.data.ingestion import (
    TEMPLATES,
    load_example_upload_bundle,
    persist_temporary_dataset,
    read_processed_file,
    validate_upload_bundle,
)

st.set_page_config(page_title="Upload & Explore", layout="wide")
st.title("Upload & Explore")
st.info(
    "The GenoMiCC portal accepts **processed data only**. Process raw sequencing, "
    "mass-spectrometry, or other instrument data with the appropriate upstream "
    "workflow before upload."
)

EXAMPLE_NAME = "Example linked multi-omics dataset"
EXAMPLE_GROUP = "GenoMiCC example"
EXAMPLE_DESCRIPTION = "Synthetic example with matched control and treatment samples."


def data_source_changed():
    if st.session_state.get("use_example_upload"):
        st.session_state["upload_dataset_name"] = EXAMPLE_NAME
        st.session_state["upload_producing_group"] = EXAMPLE_GROUP
        st.session_state["upload_description"] = EXAMPLE_DESCRIPTION
    else:
        st.session_state["upload_dataset_name"] = ""
        st.session_state["upload_producing_group"] = ""
        st.session_state["upload_description"] = ""


use_example = st.toggle(
    "Use preloaded example data",
    value=True,
    key="use_example_upload",
    on_change=data_source_changed,
)


def parse(file):
    return read_processed_file(file.name, file.getvalue()) if file is not None else None


def invalid_report(message):
    return {
        "valid": False,
        "errors": [message],
        "warnings": [],
        "information": [],
        "overlap": {},
        "capabilities": {},
        "tables": {},
    }


if use_example:
    st.success(
        "**Example data preloaded** — six synthetic samples (three control and "
        "three treatment) are connected by `sample_id` across metadata, amplicon, "
        "WGS, metabolomics, and proteomics tables."
    )
    inputs = load_example_upload_bundle()
    report = validate_upload_bundle(
        inputs["sample_metadata"],
        amplicon=inputs["amplicon"],
        wgs=inputs["wgs"],
        metabolomics=inputs["metabolomics"],
        proteomics=inputs["proteomics"],
    )
    with st.expander("Preview preloaded example tables"):
        for role, table in inputs.items():
            st.markdown(f"**{role.replace('_',' ').title()}**")
            st.dataframe(table, width="stretch", hide_index=True)
else:
    st.caption(
        "Upload one shared metadata table and at least one processed omics table. "
        "CSV, TSV, and Parquet are accepted in wide `sample_id + features` or tidy "
        "`sample_id/feature_id/value` format."
    )
    with st.expander("Upload processed files", expanded=True):
        sample_file = st.file_uploader("Sample metadata *", key="upload_metadata")
        amplicon_file = st.file_uploader(
            "Processed amplicon abundance (optional)", key="upload_amplicon"
        )
        wgs_file = st.file_uploader(
            "Processed WGS abundance (optional)", key="upload_wgs"
        )
        metabolomics_file = st.file_uploader(
            "Processed metabolomics table (optional)", key="upload_metabolomics"
        )
        proteomics_file = st.file_uploader(
            "Processed proteomics table (optional)", key="upload_proteomics"
        )
    if st.button("Validate uploaded files", type="primary"):
        omics_files = [amplicon_file, wgs_file, metabolomics_file, proteomics_file]
        if sample_file is None:
            st.session_state["custom_upload_validation"] = invalid_report(
                "Sample metadata is required"
            )
        elif not any(omics_files):
            st.session_state["custom_upload_validation"] = invalid_report(
                "Upload at least one processed omics table"
            )
        else:
            try:
                st.session_state["custom_upload_validation"] = validate_upload_bundle(
                    parse(sample_file),
                    amplicon=parse(amplicon_file),
                    wgs=parse(wgs_file),
                    metabolomics=parse(metabolomics_file),
                    proteomics=parse(proteomics_file),
                )
            except Exception as exc:
                st.session_state["custom_upload_validation"] = invalid_report(str(exc))
    report = st.session_state.get("custom_upload_validation")

st.subheader("Dataset information")
dataset_name = st.text_input(
    "Dataset name",
    value=EXAMPLE_NAME if use_example else "",
    placeholder="My processed multi-omics dataset",
    key="upload_dataset_name",
)
project = st.selectbox(
    "Project", [f"P{i}" for i in range(1, 9)] + ["Other / temporary"]
)
producing_group = st.text_input(
    "Producing group",
    value=EXAMPLE_GROUP if use_example else "",
    key="upload_producing_group",
)
description = st.text_area(
    "Description (optional)",
    value=EXAMPLE_DESCRIPTION if use_example else "",
    key="upload_description",
)

if report:
    st.subheader("Validation report")
    for message in report["errors"]:
        st.error(f"✗ {message}")
    for message in report["warnings"]:
        st.warning(f"⚠ {message}")
    for message in report["information"]:
        st.success(f"✓ {message}")
    if report.get("overlap"):
        overlap = report["overlap"]
        rows = [
            {
                "File": "Metadata",
                "Input samples": overlap["metadata_samples"],
                "Connected samples": overlap["connected_samples"],
                "Excluded": overlap["dropped_samples"].get("metadata", 0),
            }
        ]
        rows.extend(
            {
                "File": role.replace("_", " ").title(),
                "Input samples": count,
                "Connected samples": overlap["connected_samples"],
                "Excluded": overlap["dropped_samples"].get(role, 0),
            }
            for role, count in overlap["input_samples"].items()
        )
        st.markdown("**Sample connectivity**")
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    capability_rows = [
        {
            "Analysis": name.replace("_", " ").title(),
            "Status": "✓ Available" if available else "○ Unavailable",
        }
        for name, available in report.get("capabilities", {}).items()
    ]
    st.markdown("**Available analyses**")
    st.dataframe(pd.DataFrame(capability_rows), width="stretch", hide_index=True)
    if report["valid"]:
        st.subheader("Explore")
        if not dataset_name or not producing_group:
            st.warning("Enter a dataset name and producing group before exploration.")
        elif st.button("Explore this dataset", type="primary"):
            record = persist_temporary_dataset(
                dataset_name=dataset_name,
                project_id=project,
                producing_group=producing_group,
                description=description,
                dataset_type="Linked processed omics",
                validated=report,
                is_example=use_example,
            )
            datasets = [
                d
                for d in st.session_state.setdefault("temporary_datasets", [])
                if d["dataset_id"] != record["dataset_id"]
            ]
            datasets.append(record)
            st.session_state["temporary_datasets"] = datasets
            st.session_state["active_temporary_dataset_id"] = record["dataset_id"]
            st.success(f"Temporary dataset ready: {record['dataset_id']}")
            sequencing = {"microbiome", "amplicon", "wgs"} & set(record["omics"])
            if sequencing:
                st.page_link("pages/2_Microbiome.py", label="Open Microbiome")
            if "metabolomics" in record["omics"]:
                st.page_link("pages/3_Metabolomics.py", label="Open Metabolomics")
            if sequencing and "metabolomics" in record["omics"]:
                st.page_link(
                    "pages/6_Multi_Omics_Integration.py",
                    label="Open Multi-Omics Integration",
                )
            st.page_link("pages/7_Data_Explorer.py", label="Open Data Explorer")

with st.expander("Download example processed tables"):
    st.write(
        "Each omics table contains eight features for the same six example samples."
    )
    for filename, content in TEMPLATES.items():
        st.download_button(
            filename, content, filename, "text/csv", key=f"upload_template_{filename}"
        )
