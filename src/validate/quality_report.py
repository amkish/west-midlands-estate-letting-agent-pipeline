from __future__ import annotations

from pathlib import Path
import pandas as pd


def build_quality_report(df: pd.DataFrame) -> pd.DataFrame:
    total_rows = len(df)

    report_rows = [
        {"metric": "total_rows", "value": total_rows},
        {"metric": "valid_rows", "value": int((df["validation_status"] == "Valid").sum())},
        {"metric": "weak_rows", "value": int((df["validation_status"] == "Weak").sum())},
        {"metric": "review_rows", "value": int((df["validation_status"] == "Review").sum())},
        {"metric": "rejected_rows", "value": int((df["validation_status"] == "Rejected").sum())},
        {"metric": "duplicate_rows", "value": int(df["duplicate_flag"].sum())},
        {"metric": "missing_phone_rows", "value": int((df["phone_clean"] == "").sum())},
        {"metric": "missing_email_rows", "value": int((df["email_clean"] == "").sum())},
        {"metric": "missing_website_rows", "value": int((df["website_clean"] == "").sum())},
        {"metric": "missing_contact_rows", "value": int(df["missing_contact_flag"].sum())},
        {"metric": "average_lead_quality_score", "value": round(df["lead_quality_score"].mean(), 2)},
        {"metric": "high_quality_rows", "value": int((df["lead_quality_band"] == "High").sum())},
        {"metric": "medium_quality_rows", "value": int((df["lead_quality_band"] == "Medium").sum())},
        {"metric": "low_quality_rows", "value": int((df["lead_quality_band"] == "Low").sum())},
    ]

    return pd.DataFrame(report_rows)


def save_quality_report(df: pd.DataFrame, output_path: str) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    report_df = build_quality_report(df)
    report_df.to_csv(output_path, index=False)
