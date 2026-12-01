import time
from pathlib import Path

import pandas as pd
import requests

URL = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
       "Daily_Chokepoints_Data/FeatureServer/0/query")
OUT = Path("data/raw/chokepoints_daily.csv")
N_CHOKEPOINTS = 28


def get_json(params: dict, retries: int = 3) -> dict:
    """Call the API; on failure wait 2s, 4s, ... and try again."""
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(URL, params=params, timeout=60)
            r.raise_for_status()
            data = r.json()
            if "error" in data:
                raise RuntimeError(data["error"])
            return data
        except (requests.RequestException, RuntimeError) as e:
            if attempt == retries:
                raise                      # give up after the last attempt
            wait = 2 ** attempt
            print(f"  attempt {attempt} failed ({e}); retrying in {wait}s")
            time.sleep(wait)


def fetch_chokepoint(cp_id: str) -> list[dict]:
    """Fetch every daily row for ONE chokepoint."""
    rows, offset = [], 0
    while True:
        data = get_json({
            "where": f"portid = '{cp_id}'",   # filter to this chokepoint only
            "outFields": "*",
            "f": "json",
            "resultOffset": offset,
            "maxRecordCountFactor": 5,         # ask for bigger pages (up to 5x default)
        })
        features = data.get("features", [])
        rows.extend(f["attributes"] for f in features)
        if not features or not data.get("exceededTransferLimit"):
            return rows
        offset += len(features)


def fetch_all() -> pd.DataFrame:
    all_rows = []
    for i in range(1, N_CHOKEPOINTS + 1):
        cp_id = f"chokepoint{i}"
        rows = fetch_chokepoint(cp_id)
        name = rows[0].get("portname", "?") if rows else "NO DATA"
        print(f"{cp_id:<14} {name:<30} {len(rows):>6,} rows")
        all_rows.extend(rows)
        time.sleep(0.5)
    return pd.DataFrame(all_rows)


if __name__ == "__main__":
    df = fetch_all()

    if "date" in df.columns and pd.api.types.is_numeric_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], unit="ms")

    before = len(df)
    df = df.drop_duplicates(subset=["portid", "date"])
    print(f"\nRemoved {before - len(df)} duplicate rows")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)

    print("Shape:", df.shape)
    print("Columns:", list(df.columns))
    print(df.head())