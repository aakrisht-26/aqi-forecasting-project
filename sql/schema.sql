-- Tables for python/database/load_to_mysql.py (MySQL 8).
CREATE DATABASE IF NOT EXISTS urban_aqi;
USE urban_aqi;

CREATE TABLE IF NOT EXISTS city_daily_aqi (
    city VARCHAR(40) NOT NULL,
    date DATE NOT NULL,
    aqi FLOAT NULL,
    pm25 FLOAT NULL,
    pm10 FLOAT NULL,
    no2 FLOAT NULL,
    co FLOAT NULL,
    so2 FLOAT NULL,
    o3 FLOAT NULL,
    PRIMARY KEY (city, date)
);

CREATE TABLE IF NOT EXISTS aqi_predictions (
    city VARCHAR(40) NOT NULL,
    date DATE NOT NULL,
    period VARCHAR(20) NOT NULL,      -- test_2019 or covid_2020_h1
    actual_aqi FLOAT NOT NULL,
    predicted_aqi FLOAT NOT NULL,     -- XGBoost
    persistence_aqi FLOAT NOT NULL,   -- yesterday's AQI, the baseline
    PRIMARY KEY (city, date)
);

-- Example: error by month for a report
-- SELECT DATE_FORMAT(date, '%Y-%m') AS month,
--        AVG(ABS(actual_aqi - predicted_aqi)) AS xgboost_mae,
--        AVG(ABS(actual_aqi - persistence_aqi)) AS persistence_mae
-- FROM aqi_predictions GROUP BY month ORDER BY month;
