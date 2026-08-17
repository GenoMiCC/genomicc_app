import pandas as pd

VALID_STATUSES = {"Not tested", "Candidate", "Supported", "Validated", "Contradicted"}


def validate_evidence_status(evidence: pd.DataFrame) -> None:
    cols = [c for c in evidence if c.endswith("_status")]
    invalid = {
        str(v) for c in cols for v in evidence[c].dropna() if v not in VALID_STATUSES
    }
    if invalid:
        raise ValueError(f"Invalid evidence statuses: {sorted(invalid)}")


def time_course_summary(data: pd.DataFrame, value_columns: list[str]) -> pd.DataFrame:
    if data.empty:
        return pd.DataFrame(
            columns=[
                "time",
                "control_type",
                *sum(([f"{c}_mean", f"{c}_sd", f"{c}_n"] for c in value_columns), []),
            ]
        )
    return data.groupby(["time", "control_type"], as_index=False).agg(
        **{f"{c}_mean": (c, "mean") for c in value_columns},
        **{f"{c}_sd": (c, "std") for c in value_columns},
        **{f"{c}_n": (c, "count") for c in value_columns},
    )
