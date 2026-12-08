# Delhi AQI Forecasting

[![CI](https://github.com/aakrisht-26/aqi-forecasting-project/actions/workflows/ci.yml/badge.svg)](https://github.com/aakrisht-26/aqi-forecasting-project/actions/workflows/ci.yml)

Forecasts tomorrow's Air Quality Index (AQI) for Delhi from official daily monitoring data, with XGBoost, and measures the forecast against simple baselines on a year the model never saw. The predictions can be loaded into MySQL for a Power BI report.

## Results

Test year 2019 (365 days), next-day forecasts, model trained only on 2015 to 2018:

| Model | MAE | RMSE | Skill vs yesterday's AQI | AQI category correct |
| --- | --- | --- | --- | --- |
| **XGBoost** | **31.3** | **43.1** | **19% lower MAE** | **71.8%** |
| Yesterday's AQI (persistence) | 38.5 | 54.0 | baseline | 64.7% |
| Mean of the last 7 days | 56.1 | 75.8 | 46% higher MAE | 49.3% |

The first half of 2020 is reported apart, because the COVID-19 lockdown from late March changed pollution in a way no training year shows. There XGBoost's MAE is 28.6 against 29.6 for persistence (3% lower), and it gets the category right on 69.9% of days against 71.0% for persistence: when the pattern shifts, the model's edge over yesterday's value nearly disappears.

![Actual and forecast AQI for Delhi through 2019](docs/figures/forecast_2019.png)

"AQI category correct" means the forecast falls in the same CPCB band as the actual value (Good, Satisfactory, Moderate, Poor, Very Poor, Severe), which is what a reader of an air-quality warning acts on.

## How it works

1. **Data** (`python/preprocessing/prepare_time_series.py`): Delhi's rows of `data/raw/city_day.csv`, one row per calendar day from 2015-01-01 to 2020-07-01 (2,009 days, 10 without an AQI value). Missing days stay empty instead of being filled in.
2. **Features** (`python/modeling/features.py`): for day *t*, only what was known by the end of day *t-1*: AQI 1, 2, 3, 7, 14 and 30 days back, 3, 7 and 14-day averages, the 7-day spread, yesterday's change, yesterday's PM2.5, PM10, NO2, CO, SO2 and O3, and the season (a sine and cosine of the day of the year) and day of the week.
3. **Model** (`python/modeling/aqi_forecast.py`): XGBoost regression. The number of trees (187) is chosen by early stopping on 2018, then the model is refit on every day before 2019. The split is by time, never random, so the test year is truly unseen.
4. **Storage** (optional, `python/database/load_to_mysql.py` and `sql/schema.sql`): the daily series and the predictions go into MySQL, ready for a Power BI report.

`tests/test_features.py` changes every value from day *t* onward and checks that the features of day *t* do not move, so the model cannot see the answer it is predicting.

![The 12 most important features](docs/figures/feature_importance.png)

Yesterday's AQI and yesterday's PM2.5 carry most of the signal, as expected: PM2.5 usually sets Delhi's AQI.

## Run it

Python 3.10 or newer:

```
git clone https://github.com/aakrisht-26/aqi-forecasting-project.git
cd aqi-forecasting-project
python -m venv venv
venv\Scripts\activate            # macOS or Linux: source venv/bin/activate
pip install -r requirements.txt
python python/preprocessing/prepare_time_series.py
python python/modeling/aqi_forecast.py
pytest -q
```

The forecast script prints the table above and writes `results/metrics.json`, `data/processed/delhi_predictions.csv` and the two figures in `docs/figures/`. Both scripts take `--city` for any of the 26 cities in the data.

To load MySQL (optional): run `sql/schema.sql` once, set `MYSQL_PASSWORD` (and `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_DATABASE` if they differ from localhost, root and urban_aqi), then `python python/database/load_to_mysql.py`.

## Reproducibility

The versions in `requirements.txt` are exact, the seed is fixed and the model trains on one thread, so a run on one machine repeats exactly. XGBoost still builds slightly different trees on different operating systems: on Windows the same code chooses 195 trees and reaches an MAE of 31.1 on 2019. The committed results, figures and predictions are the outputs of the CI job (Ubuntu, Python 3.12), which uploads them on every run.

## Project structure

```
data/raw/city_day.csv                 daily air quality for 26 Indian cities (source below)
data/processed/                       Delhi's daily series and the 2019 and 2020 predictions
python/preprocessing/                 builds the daily series of one city
python/modeling/                      features, model, evaluation and figures
python/database/                      optional MySQL loader
sql/schema.sql                        MySQL tables
results/metrics.json                  every number in the Results table
tests/                                the no-look-ahead test of the features
```

## Limitations

- One city and one step ahead: the model forecasts tomorrow only, and weather (wind, temperature, rain), the main driver of day-to-day changes, is not in the data.
- The data ends in July 2020, so the model has never seen the post-lockdown years.
- A 19% gain over persistence is modest: next-day AQI is mostly yesterday's AQI, and the hard days are sudden jumps such as Diwali and crop-burning spikes in November.

## Data

[Air Quality Data in India (2015 - 2020)](https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india) by Vopani on Kaggle (CC0: Public Domain), compiled from the Central Pollution Control Board's public data (https://cpcb.nic.in). Only `city_day.csv` is included.

## Author

Aakrisht Yadav, B.Tech CSE (Data Science)
