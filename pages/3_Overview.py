import pandas as pd
import streamlit as st
from src.components.cards import metric_row
from src.components.filters import filtered_metadata, global_filters
from src.components.placeholders import future_modules
from src.data.loaders import load_table

st.set_page_config(page_title="Overview", layout="wide")
st.title("Overview")
meta = filtered_metadata(global_filters())
taxonomy = load_table("taxonomy")
metabolites = load_table("metabolites")
metric_row(
    [
        ("Samples", len(meta)),
        ("Donors", meta.donor_id.nunique()),
        ("Treatments", meta.loc[meta.treatment_id != "DMSO", "treatment_id"].nunique()),
        ("Microbiome features", len(taxonomy)),
        ("Metabolite features", len(metabolites)),
        ("Omics layers", 2),
    ]
)
st.subheader("Dataset availability")
st.dataframe(
    pd.DataFrame(
        [
            ["16S microbiome", len(meta), str(len(taxonomy)), "Analysis available"],
            [
                "Untargeted metabolomics",
                len(meta),
                str(len(metabolites)),
                "Analysis available",
            ],
            ["WGS", 0, "—", "Upload / preview"],
            ["Transcriptomics", 0, "—", "Future"],
            ["Proteomics", 0, "—", "Upload / preview"],
        ],
        columns=["Dataset", "Samples", "Features", "Status"],
    ),
    use_container_width=True,
    hide_index=True,
)
future_modules(
    [
        "Transcriptomics",
        "Proteomics",
        "Host-response data",
        "Organoid phenotypes",
        "Longitudinal analysis",
        "Machine learning",
        "Advanced multi-omics integration",
    ]
)
