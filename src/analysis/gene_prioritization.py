import pandas as pd

REQUIRED_GENE_COLUMNS = {
    "gene_id",
    "species_id",
    "sequence_identity",
    "query_coverage",
    "e_value",
    "functional_annotation",
}


def validate_gene_input(genes: pd.DataFrame) -> None:
    missing = REQUIRED_GENE_COLUMNS - set(genes.columns)
    if missing:
        raise ValueError(f"Candidate-gene input missing: {sorted(missing)}")


def candidate_gene_table(
    genes: pd.DataFrame, associations: pd.DataFrame
) -> pd.DataFrame:
    validate_gene_input(genes)
    return genes.merge(
        associations[["species_id", "rho", "fdr"]], on="species_id", how="inner"
    ).sort_values(
        ["fdr", "sequence_identity", "query_coverage"], ascending=[True, False, False]
    )
