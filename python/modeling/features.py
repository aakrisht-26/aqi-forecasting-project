"""Features for forecasting a day's AQI from what was known by the end of the day before.

The row for day t holds only values from day t-1 and earlier, plus the calendar date
of t itself. tests/test_features.py checks this by changing every value from day t on
and confirming that the features of day t do not move.
"""

import numpy as np
import pandas as pd

AQI_LAGS = [1, 2, 3, 7, 14, 30]
WINDOWS = [3, 7, 14]
POLLUTANTS = ["pm25", "pm10", "no2", "co", "so2", "o3"]


def build_features(daily: pd.DataFrame) -> pd.DataFrame:
    """One row per day of `daily` (a daily-indexed frame with aqi and the pollutants)."""
    past = daily.shift(1)  # each row now holds the previous day's measurements
    X = pd.DataFrame(index=daily.index)

    for lag in AQI_LAGS:
        X[f"aqi_lag_{lag}"] = daily["aqi"].shift(lag)
    for w in WINDOWS:
        X[f"aqi_mean_{w}"] = past["aqi"].rolling(w, min_periods=1).mean()
    X["aqi_std_7"] = past["aqi"].rolling(7, min_periods=2).std()
    X["aqi_change_1"] = past["aqi"] - past["aqi"].shift(1)  # yesterday minus the day before

    for p in POLLUTANTS:
        X[f"{p}_lag_1"] = past[p]

    day_of_year = daily.index.dayofyear
    X["season_sin"] = np.sin(2 * np.pi * day_of_year / 365.25)
    X["season_cos"] = np.cos(2 * np.pi * day_of_year / 365.25)
    X["day_of_week"] = daily.index.dayofweek
    return X


# CPCB AQI categories: upper bound of each band
CATEGORIES = [(50, "Good"), (100, "Satisfactory"), (200, "Moderate"),
              (300, "Poor"), (400, "Very Poor"), (float("inf"), "Severe")]


def aqi_category(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    bounds = [b for b, _ in CATEGORIES]
    names = np.array([n for _, n in CATEGORIES])
    return names[np.searchsorted(bounds, np.round(values), side="left")]
