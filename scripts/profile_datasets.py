from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ARTIFACTS = ROOT / "artifacts"


def dataframe_profile(path: Path) -> dict:
    if path.suffix.lower() == ".xlsx":
        xls = pd.ExcelFile(path)
        sheet_profiles = []
        for sheet in xls.sheet_names:
            df = pd.read_excel(path, sheet_name=sheet)
            sheet_profiles.append(table_profile(path.name, sheet, df))
        return {"file": path.name, "format": "xlsx", "sheets": sheet_profiles}

    df = pd.read_csv(path)
    return {"file": path.name, "format": "csv", "tables": [table_profile(path.name, None, df)]}


def table_profile(file_name: str, table_name: str | None, df: pd.DataFrame) -> dict:
    columns = []
    for column in df.columns:
        series = df[column]
        columns.append({
            "name": str(column),
            "pandas_dtype": str(series.dtype),
            "non_null": int(series.notna().sum()),
            "missing": int(series.isna().sum()),
            "missing_pct": round(float(series.isna().mean() * 100), 4),
            "unique": int(series.nunique(dropna=True)),
            "sample": [str(value) for value in series.dropna().head(3).tolist()],
        })

    duplicate_rows = int(df.duplicated().sum())
    return {
        "table": table_name,
        "rows": int(len(df)),
        "columns": columns,
        "duplicate_rows": duplicate_rows,
    }


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    profiles = {
        "uci_online_retail_ii": dataframe_profile(RAW / "uci" / "online_retail_II.xlsx"),
        "olist": {
            "files": [
                dataframe_profile(path)
                for path in sorted((RAW / "olist").glob("*.csv"))
            ]
        },
    }
    output = ARTIFACTS / "dataset_profile.json"
    output.write_text(json.dumps(profiles, indent=2), encoding="utf-8")

    print("Profile written to", output.relative_to(ROOT))
    uci = profiles["uci_online_retail_ii"]
    for sheet in uci["sheets"]:
        print(f"UCI sheet={sheet['table']} rows={sheet['rows']} duplicate_rows={sheet['duplicate_rows']}")
        print("  columns=" + ", ".join(c["name"] + "(" + c["pandas_dtype"] + ")" for c in sheet["columns"]))

    for file_profile in profiles["olist"]["files"]:
        table = file_profile["tables"][0]
        print(f"Olist file={file_profile['file']} rows={table['rows']} duplicate_rows={table['duplicate_rows']}")
        print("  columns=" + ", ".join(c["name"] + "(" + c["pandas_dtype"] + ")" for c in table["columns"]))


if __name__ == "__main__":
    main()
