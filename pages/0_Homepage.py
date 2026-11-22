import logging

import streamlit as st

from src.config import PROJECT_NAME

logging.basicConfig(level=logging.INFO)
st.title(PROJECT_NAME)
st.markdown(
    "A modular prototype for integrating processed sequencing, metabolomics, proteomics, and drug-response datasets."
)

st.subheader("Scientific scope")
st.markdown("""
- Connects processed microbial-community profiles and metabolomics for analysis.
- Supports processed amplicon, WGS, metabolomics, and proteomics data through the linked upload workflow.
""")

st.warning(
    "Raw sequencing and instrument-data processing are not performed in the portal and remain upstream responsibilities."
)
