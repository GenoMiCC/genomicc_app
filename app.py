"""Top-level sectioned navigation for the GenoMiCC Streamlit portal."""

import streamlit as st
from src.components.dataframe_formatting import apply_global_dataframe_formatting
from src.config import PROJECT_NAME

st.set_page_config(page_title=PROJECT_NAME, page_icon="🧬", layout="wide")
apply_global_dataframe_formatting()

pages = {
    "HOME": [
        st.Page(
            "pages/0_Homepage.py", title="Home", icon=":material/home:", default=True
        ),
    ],
    "DATA": [
        st.Page("pages/1_Data_Explorer.py", title="Data Explorer", icon="🔎"),
        st.Page("pages/2_Upload_And_Explore.py", title="Upload & Explore", icon="⬆️"),
    ],
    "ANALYSIS": [
        st.Page("pages/3_Overview.py", title="Metadata Overview", icon="📋"),
        st.Page("pages/4_Microbiome.py", title="Microbiome", icon="🦠"),
        st.Page("pages/5_Metabolomics.py", title="Metabolomics", icon="🧪"),
        st.Page("pages/6_Treatment_Effects.py", title="Treatment Effects", icon="💊"),
        st.Page(
            "pages/7_Drug_Response_Integration.py",
            title="Drug Response Integration",
            icon="🔗",
        ),
        st.Page(
            "pages/8_Multi_Omics_Integration.py",
            title="Multi-Omics Integration",
            icon="🧬",
        ),
        st.Page(
            "pages/10_Metabolite_Microbe_Explorer.py",
            title="Metabolite-Microbe Explorer",
            icon="🧫",
        ),
        st.Page(
            "pages/9_Help_And_Data_Guide.py",
            title="Help And Data Guide",
            icon="📖",
        ),
    ],
}
page = st.navigation(pages)

st.markdown(
    """
    <style>
    div[data-testid="stDownloadButton"] > button,
    div.stDownloadButton > button {
        background-color: #e0f2fe;
        border-color: #7dd3fc;
        color: #075985;
    }
    div[data-testid="stDownloadButton"] > button:hover,
    div.stDownloadButton > button:hover {
        background-color: #bae6fd;
        border-color: #38bdf8;
        color: #075985;
    }
    div[data-testid="stDownloadButton"] > button:focus,
    div.stDownloadButton > button:focus {
        box-shadow: 0 0 0 0.12rem rgba(56, 189, 248, 0.35);
        border-color: #38bdf8;
        color: #075985;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    with st.expander("Figure export", expanded=False):
        st.selectbox(
            "Figure format",
            ["PNG", "SVG", "PDF", "TIFF"],
            key="figure_export_format",
            help="Preferred format for downloadable static figures.",
        )
        st.selectbox(
            "Resolution",
            [300, 600],
            format_func=lambda dpi: f"{dpi} DPI",
            key="figure_export_dpi",
            help="Raster export resolution. DPI does not affect SVG or PDF.",
        )
    st.divider()
    has_upload_workspace = bool(st.session_state.get("upload_workspace"))
    if st.button(
        "Clear uploaded dataset",
        disabled=not has_upload_workspace,
        help="Clear the current session-scoped uploaded dataset workspace.",
    ):
        active_dataset_id = st.session_state.get("active_temporary_dataset_id")
        if active_dataset_id:
            st.session_state["temporary_datasets"] = [
                dataset
                for dataset in st.session_state.get("temporary_datasets", [])
                if dataset.get("dataset_id") != active_dataset_id
            ]
        for key in [
            "upload_workspace",
            "uploaded_files",
            "file_role_mapping",
            "identifier_mapping",
            "active_sample_filters",
            "selected_sample_ids",
            "active_temporary_dataset_id",
            "registered_temporary_datasets",
            "upload_filter_fields",
        ]:
            st.session_state.pop(key, None)
        st.rerun()

page.run()
