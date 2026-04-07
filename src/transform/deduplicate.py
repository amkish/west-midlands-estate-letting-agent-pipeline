from __future__ import annotations

import hashlib
import pandas as pd


def make_record_hash(name: str, website: str, postcode: str) -> str:
    raw = f"{name}|{website}|{postcode}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def flag_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["record_hash"] = df.apply(
        lambda row: make_record_hash(
            row.get("business_name_clean", ""),
            row.get("website_clean", ""),
            row.get("postcode", ""),
        ),
        axis=1,
    )

    df["duplicate_flag"] = df.duplicated(subset=["record_hash"], keep="first")
    return df