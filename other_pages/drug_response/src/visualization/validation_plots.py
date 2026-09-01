import plotly.express as px

STATUS_COLORS = {
    "Not tested": "#c9ced1",
    "Candidate": "#f0c36b",
    "Supported": "#72a5c7",
    "Validated": "#3a8d5d",
    "Contradicted": "#b34b4b",
}


def evidence_matrix(evidence):
    long = evidence.melt(
        id_vars=["drug_id", "metabolite_id", "species_id", "gene_id"],
        value_vars=[
            "association_status",
            "genome_status",
            "species_assay_status",
            "enzyme_assay_status",
            "in_vivo_status",
        ],
        var_name="evidence_stage",
        value_name="status",
    )
    return px.scatter(
        long,
        x="evidence_stage",
        y="gene_id",
        color="status",
        hover_data=["drug_id", "metabolite_id", "species_id"],
        color_discrete_map=STATUS_COLORS,
    )


def time_course(data, value: str):
    return px.line(
        data,
        x="time",
        y=value,
        color="control_type",
        markers=True,
        line_group="replicate",
        hover_data=["replicate"],
    )
