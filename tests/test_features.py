"""The features of a day use nothing measured on that day or later."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python" / "modeling"))

from features import POLLUTANTS, aqi_category, build_features  # noqa: E402


def synthetic_daily(days: int = 120, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    index = pd.date_range("2018-01-01", periods=days, freq="D", name="date")
    data = {"aqi": rng.uniform(20, 500, days)}
    data.update({p: rng.uniform(1, 300, days) for p in POLLUTANTS})
    return pd.DataFrame(data, index=index)


@pytest.mark.parametrize("cut", [40, 75, 119])
def test_changing_today_and_later_leaves_todays_features_unchanged(cut):
    daily = synthetic_daily()
    changed = daily.copy()
    changed.iloc[cut:] = changed.iloc[cut:] * 7 + 3  # every value from day `cut` on

    before = build_features(daily).iloc[: cut + 1]
    after = build_features(changed).iloc[: cut + 1]
    pd.testing.assert_frame_equal(before, after)


def test_lag_1_is_yesterdays_aqi():
    daily = synthetic_daily()
    features = build_features(daily)
    assert features["aqi_lag_1"].iloc[10] == daily["aqi"].iloc[9]
    assert features["aqi_mean_3"].iloc[10] == pytest.approx(daily["aqi"].iloc[7:10].mean())


def test_aqi_categories_follow_the_cpcb_bands():
    values = [0, 50, 51, 100, 101, 200, 201, 300, 301, 400, 401, 650]
    expected = ["Good", "Good", "Satisfactory", "Satisfactory", "Moderate", "Moderate",
                "Poor", "Poor", "Very Poor", "Very Poor", "Severe", "Severe"]
    assert list(aqi_category(values)) == expected
