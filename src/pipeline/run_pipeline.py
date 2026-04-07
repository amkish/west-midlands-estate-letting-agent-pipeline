from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

from src.transform.clean_data import clean_dataframe
from src.transform.deduplicate import flag_duplicates
from src.validate.validate_data import validate_dataframe
from src.validate.quality_report import save_quality_report
from src.load.export_excel import export_to_excel
from src.load.load_sqlite import load_to_sqlite


def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def build_quality_report_path(clean_csv_path: str) -> str:
    clean_path = Path(clean_csv_path)
    stem = clean_path.stem.replace("clean_", "")
    return str(clean_path.parent / f"data_quality_report_{stem}.csv")


def run_pipeline(config_path: str = "config/estate_agents.yaml") -> None:
    config = load_config(config_path)

    raw_csv_path = config["output_raw_csv"]
    clean_csv_path = config["output_clean_csv"]
    excel_path = config["output_excel"]
    quality_report_path = build_quality_report_path(clean_csv_path)

    if not Path(raw_csv_path).exists():
        raise FileNotFoundError(
            f"Raw file not found: {raw_csv_path}. Run the scraper first."
        )

    raw_df = pd.read_csv(raw_csv_path, keep_default_na=False)

    clean_df = clean_dataframe(
        raw_df,
        target_sector=config["target_sector"],
        target_region=config["target_region"],
    )

    clean_df = flag_duplicates(clean_df)
    clean_df = validate_dataframe(clean_df)

    Path(clean_csv_path).parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(clean_csv_path, index=False)

    export_to_excel(clean_df, excel_path)

    load_to_sqlite(
        clean_df,
        db_path="data/database/property_prospect_pipeline.db",
        table_name=config["output_table_name"],
    )

    save_quality_report(clean_df, quality_report_path)

    print("Pipeline finished.")
    print(f"Config: {config_path}")
    print(f"Clean CSV: {clean_csv_path}")
    print(f"Excel: {excel_path}")
    print("SQLite: data/database/property_prospect_pipeline.db")
    print(f"Quality report: {quality_report_path}")


if __name__ == "__main__":
    config_arg = sys.argv[1] if len(sys.argv) > 1 else "config/estate_agents.yaml"
    run_pipeline(config_arg)