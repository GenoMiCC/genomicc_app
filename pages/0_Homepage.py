import logging
import streamlit as st
from src.config import PROJECT_NAME
from src.data.demo_data import generate_demo_data

st.set_page_config(page_title=PROJECT_NAME, page_icon="🧬", layout="wide")
logging.basicConfig(level=logging.INFO)
generate_demo_data()
st.title(PROJECT_NAME)
st.markdown(
    "A modular prototype for integrating processed sequencing, metabolomics, proteomics, and drug-response datasets."
)

st.info("""
**To do:** Expand the portal documentation to include:
- A brief overview of the portal and its purpose.
- An explanation of each page, sidebar options, and available analysis.
- The statistical tests and visualizations available on each page.
- The required input data and expected file formats.
- Guidance on when each analysis should be used.
- Example workflows for consortium datasets.
""")

st.subheader("Scientific scope")
st.markdown("""
- Connects processed microbial-community profiles and metabolomics for analysis.
- Supports processed amplicon, WGS, metabolomics, and proteomics data through the linked upload workflow.
""")

st.warning(
    "Raw sequencing and instrument-data processing are not performed in the portal and remain upstream responsibilities."
)
