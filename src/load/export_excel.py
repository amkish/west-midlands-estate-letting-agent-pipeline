from __future__ import annotations

import pandas as pd
from pathlib import Path


def export_to_excel(df: pd.DataFrame, output_path: str) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_path, index=False)