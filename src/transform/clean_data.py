from __future__ import annotations

import pandas as pd

from src.scrape.helpers import clean_text, normalise_phone, normalise_website


def score_lead(row: pd.Series) -> int:
    score = 0

    if row.get("business_name_clean"):
        score += 2
    if row.get("phone_clean"):
        score += 2
    if row.get("website_clean"):
        score += 2
    if row.get("email_clean"):
        score += 2
    if row.get("postcode"):
        score += 1
    if row.get("description"):
        score += 1

    return score


def classify_lead_quality(score: int) -> str:
    if score >= 8:
        return "High"
    if score >= 5:
        return "Medium"
    return "Low"


def clean_dataframe(df: pd.DataFrame, target_sector: str, target_region: str) -> pd.DataFrame:
    df = df.copy()

    for column in df.columns:
        df[column] = df[column].fillna("").astype(str).apply(clean_text)

    df["business_name_clean"] = df["business_name"].apply(clean_text)
    df["phone_clean"] = df["phone"].apply(normalise_phone)
    df["website_clean"] = df["website"].apply(normalise_website)
    df["email_clean"] = df["email"].apply(clean_text).str.lower()
    df["city_clean"] = df["city"].apply(clean_text)
    df["region_clean"] = df["region"].apply(clean_text)

    df["missing_contact_flag"] = (
        (df["phone_clean"] == "") &
        (df["email_clean"] == "") &
        (df["website_clean"] == "")
    )

    df["lead_quality_score"] = df.apply(score_lead, axis=1)
    df["lead_quality_band"] = df["lead_quality_score"].apply(classify_lead_quality)

    df["target_sector"] = target_sector
    df["target_region"] = target_region

    return df