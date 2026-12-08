"""Optional: load the daily series and the predictions into MySQL for a Power BI report.

The connection comes from environment variables, never from the code:
MYSQL_HOST (default localhost), MYSQL_USER (default root), MYSQL_PASSWORD (required)
and MYSQL_DATABASE (default urban_aqi). Run sql/schema.sql once first.

Usage: python python/database/load_to_mysql.py [--city Delhi]
"""

import argparse
import os
from pathlib import Path

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def connect():
    password = os.environ.get("MYSQL_PASSWORD")
    if not password:
        raise SystemExit("Set MYSQL_PASSWORD (and MYSQL_HOST, MYSQL_USER, MYSQL_DATABASE if not the defaults).")
    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        user=os.environ.get("MYSQL_USER", "root"),
        password=password,
        database=os.environ.get("MYSQL_DATABASE", "urban_aqi"),
    )


def none_if_nan(value):
    return None if pd.isna(value) else float(value)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="Delhi")
    args = parser.parse_args()
    city = args.city.lower()

    daily = pd.read_csv(ROOT / "data" / "processed" / f"{city}_daily.csv", parse_dates=["date"])
    preds = pd.read_csv(ROOT / "data" / "processed" / f"{city}_predictions.csv", parse_dates=["date"])

    conn = connect()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM city_daily_aqi WHERE city = %s", (args.city,))
    cursor.executemany(
        "INSERT INTO city_daily_aqi (city, date, aqi, pm25, pm10, no2, co, so2, o3) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        [(args.city, r.date.date(), none_if_nan(r.aqi), none_if_nan(r.pm25), none_if_nan(r.pm10),
          none_if_nan(r.no2), none_if_nan(r.co), none_if_nan(r.so2), none_if_nan(r.o3))
         for r in daily.itertuples()],
    )
    cursor.execute("DELETE FROM aqi_predictions WHERE city = %s", (args.city,))
    cursor.executemany(
        "INSERT INTO aqi_predictions (city, date, period, actual_aqi, predicted_aqi, persistence_aqi) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        [(args.city, r.date.date(), r.period, float(r.actual_aqi), float(r.xgboost), float(r.persistence))
         for r in preds.itertuples()],
    )
    conn.commit()
    cursor.close()
    conn.close()
    print(f"Loaded {len(daily)} daily rows and {len(preds)} predictions for {args.city}.")


if __name__ == "__main__":
    main()
