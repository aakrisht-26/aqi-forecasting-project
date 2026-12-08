"""Forecast tomorrow's AQI with XGBoost and compare it with two simple baselines.

Data split by time, never at random:
- training: every day before 2019 (2018 is held out first, to choose the number of trees)
- test: all of 2019
- 2020 (January to June) is reported apart: the COVID-19 lockdown from late March
  changed pollution in a way no earlier year shows.

Writes data/processed/<city>_predictions.csv, results/metrics.json and two figures in
docs/figures/.

Usage: python python/modeling/aqi_forecast.py [--city Delhi]
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from features import aqi_category, build_features  # noqa: E402
from xgboost import XGBRegressor  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
PARAMS = dict(n_estimators=2000, learning_rate=0.03, max_depth=4, subsample=0.8,
              colsample_bytree=0.8, min_child_weight=5, random_state=SEED, n_jobs=-1)


def metrics(actual: pd.Series, predicted: np.ndarray, persistence: pd.Series) -> dict:
    err = actual.to_numpy() - predicted
    mae = float(np.mean(np.abs(err)))
    persistence_mae = float(np.mean(np.abs(actual - persistence)))
    return {
        "days": int(len(actual)),
        "mae": round(mae, 2),
        "rmse": round(float(np.sqrt(np.mean(err ** 2))), 2),
        "skill_vs_persistence": round(1 - mae / persistence_mae, 3),
        "category_accuracy": round(float(np.mean(aqi_category(predicted) == aqi_category(actual))), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", default="Delhi")
    args = parser.parse_args()
    city = args.city.lower()

    daily = pd.read_csv(ROOT / "data" / "processed" / f"{city}_daily.csv",
                        parse_dates=["date"], index_col="date")
    X = build_features(daily)
    y = daily["aqi"]
    usable = y.notna() & X["aqi_lag_1"].notna()  # a target, and a known value the day before
    X, y = X[usable], y[usable]

    train = X.index < "2019-01-01"
    test = (X.index >= "2019-01-01") & (X.index < "2020-01-01")
    covid = X.index >= "2020-01-01"

    # Number of trees by early stopping on 2018, then a refit on every day before 2019.
    fit, val = X.index < "2018-01-01", (X.index >= "2018-01-01") & train
    probe = XGBRegressor(**PARAMS, early_stopping_rounds=100)
    probe.fit(X[fit], y[fit], eval_set=[(X[val], y[val])], verbose=False)
    n_trees = probe.best_iteration + 1
    model = XGBRegressor(**{**PARAMS, "n_estimators": n_trees})
    model.fit(X[train], y[train])

    results = {"city": args.city, "trees": n_trees, "train_days": int(train.sum()), "periods": {}}
    frames = []
    for name, mask in (("test_2019", test), ("covid_2020_h1", covid)):
        actual, persistence = y[mask], X.loc[mask, "aqi_lag_1"]
        predicted = model.predict(X[mask])
        results["periods"][name] = {
            "xgboost": metrics(actual, predicted, persistence),
            "persistence (yesterday's AQI)": metrics(actual, persistence.to_numpy(), persistence),
            "7-day mean": metrics(actual, X.loc[mask, "aqi_mean_7"].to_numpy(), persistence),
        }
        frames.append(pd.DataFrame({"date": actual.index, "period": name, "actual_aqi": actual.to_numpy(),
                                    "xgboost": predicted.round(1), "persistence": persistence.to_numpy()}))

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    preds = pd.concat(frames)
    preds.to_csv(ROOT / "data" / "processed" / f"{city}_predictions.csv", index=False)

    figures = ROOT / "docs" / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    year = preds[preds["period"] == "test_2019"]
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(year["date"], year["actual_aqi"], label="Actual", color="#444444", linewidth=1.2)
    ax.plot(year["date"], year["xgboost"], label="XGBoost forecast", color="#d1495b", linewidth=1.2)
    ax.set(title=f"{args.city}: next-day AQI forecast, 2019 (test year)", xlabel="Date", ylabel="AQI")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(figures / "forecast_2019.png", dpi=120)
    plt.close(fig)

    importance = pd.Series(model.feature_importances_, index=X.columns).sort_values().tail(12)
    fig, ax = plt.subplots(figsize=(8, 5))
    importance.plot.barh(ax=ax, color="#2e86ab")
    ax.set(title="XGBoost feature importance (gain share)", xlabel="Importance")
    fig.tight_layout()
    fig.savefig(figures / "feature_importance.png", dpi=120)
    plt.close(fig)

    for name, table in results["periods"].items():
        print(f"\n{name}")
        for model_name, m in table.items():
            print(f"  {model_name:<32} MAE {m['mae']:>6}  RMSE {m['rmse']:>6}  "
                  f"skill {m['skill_vs_persistence']:>6}  category accuracy {m['category_accuracy']:.1%}")
    print(f"\nTrees: {n_trees}. Saved results/metrics.json, the predictions and two figures.")


if __name__ == "__main__":
    main()
