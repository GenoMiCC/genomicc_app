"""Capitalized, concise top-level navigation for the Streamlit portal."""

import streamlit as st

pages = [
    st.Page("pages/0_Homepage.py", title="Homepage", icon="🧬", default=True),
    st.Page("pages/1_Data_Explorer.py", title="Data Explorer", icon="🔎"),
    st.Page("pages/2_Upload_And_Explore.py", title="Upload & Explore", icon="⬆️"),
    st.Page("pages/3_Overview.py", title="Overview", icon="📊"),
    st.Page("pages/4_Microbiome.py", title="Microbiome", icon="🦠"),
    st.Page("pages/5_Metabolomics.py", title="Metabolomics", icon="🧪"),
    st.Page("pages/6_Treatment_Effects.py", title="Treatment Effects", icon="💊"),
    st.Page(
        "pages/7_Drug_Response_Integration.py",
        title="Drug Response Integration",
        icon="🔗",
    ),
    st.Page(
        "pages/8_Multi_Omics_Integration.py", title="Multi-Omics Integration", icon="🧬"
    ),
]
st.navigation(pages).run()
