"""Build one city's daily series from data/raw/city_day.csv.

Every calendar day between the city's first and last record gets a row. Days the
source does not cover stay empty (NaN): the model handles missing inputs, and a day
with no AQI is never used as a target.

Usage: python python/preprocessing/prepare_time_series.py [--city Delhi]
"""

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "city_day.csv"
PROCESSED = ROOT / "data" / "processed"

# Source column -> name used in this project
COLUMNS = {
    "AQI": "aqi",
    "PM2.5": "pm25",
    "PM10": "pm10",
    "NO2": "no2",
    "CO": "co",
    "SO2": "so2",
    "O3": "o3",
}


def load_city(city: str, raw: Path = RAW) -> pd.DataFrame:
    df = pd.read_csv(raw, parse_dates=["Date"])
    df = df[df["City"] == city]
    if df.empty:
        raise SystemExit(f"No rows for city {city!r} in {raw}")
    df = df.set_index("Date").sort_index()[list(COLUMNS)].rename(columns=COLUMNS)
    days = pd.date_range(df.index.min(), df.index.max(), freq="D")
    df = df.reindex(days)
    df.index.name = "date"
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="Delhi")
    args = parser.parse_args()

    df = load_city(args.city)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out = PROCESSED / f"{args.city.lower()}_daily.csv"
    df.to_csv(out)

    print(f"{args.city}: {len(df)} days, {df.index.min().date()} to {df.index.max().date()}")
    print(f"Days without an AQI value: {df['aqi'].isna().sum()}")
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
