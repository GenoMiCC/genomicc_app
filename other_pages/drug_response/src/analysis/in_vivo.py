import pandas as pd


def in_vivo_availability(
    animals: pd.DataFrame, measurements: pd.DataFrame
) -> tuple[bool, str]:
    if animals.empty or measurements.empty:
        return (
            False,
            "In vivo analysis unavailable. This requires animal metadata, experimental groups, time points, and phenotype or drug/metabolite measurements.",
        )
    return True, "Available"
