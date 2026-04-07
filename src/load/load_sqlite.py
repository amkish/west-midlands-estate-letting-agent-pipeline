from __future__ import annotations

import sqlite3
import pandas as pd
from pathlib import Path


def load_to_sqlite(df: pd.DataFrame, db_path: str, table_name: str) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists="replace", index=False)
    finally:
        conn.close()