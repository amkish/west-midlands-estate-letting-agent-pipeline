from __future__ import annotations

import pandas as pd


def validate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    def get_status(row: pd.Series) -> str:
        if not row.get("business_name_clean"):
            return "Rejected"
        if row.get("missing_contact_flag") and row.get("lead_quality_score", 0) < 4:
            return "Weak"
        if row.get("duplicate_flag"):
            return "Review"
        return "Valid"

    df["validation_status"] = df.apply(get_status, axis=1)
    return df