import pandas as pd


def donor_variability(responses: pd.DataFrame) -> pd.DataFrame:
    return responses.groupby("drug", as_index=False).agg(
        mean_delta_shannon=("delta_shannon", "mean"),
        sd_delta_shannon=("delta_shannon", "std"),
        mean_bray_curtis=("bray_curtis_to_control", "mean"),
        sd_bray_curtis=("bray_curtis_to_control", "std"),
        n_donors=("donor", "nunique"),
    )
