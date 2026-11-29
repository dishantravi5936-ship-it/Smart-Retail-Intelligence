"""Train and publish a four-week observed-sales forecast for active products."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

from app.api.repository import WarehouseRepository

ROOT = Path(__file__).resolve().parents[2]
VERSION = "demand-v1"
HORIZON = 4
SEED = 20260228


def read_history(repository):
    rows = repository.fetch_all("""
        SELECT s.product_key, ADDDATE(d.full_date, 6 - WEEKDAY(d.full_date)) AS week_end,
               SUM(s.quantity) AS units
        FROM fact_sales s JOIN dim_date d ON d.date_key=s.order_date_key
        WHERE s.data_origin='OBSERVED'
        GROUP BY s.product_key, week_end ORDER BY week_end, s.product_key
    """)
    coverage = repository.fetch_one("""
        SELECT MIN(d.full_date) AS first_day, MAX(d.full_date) AS last_day
        FROM fact_sales s JOIN dim_date d ON d.date_key=s.order_date_key
        WHERE s.data_origin='OBSERVED'
    """)
    first = pd.Timestamp(coverage["first_day"])
    last = pd.Timestamp(coverage["last_day"])
    first_sunday = first + pd.Timedelta(days=(6 - first.weekday()) % 7)
    if first.weekday() != 0:
        first_sunday += pd.Timedelta(weeks=1)
    weeks = pd.date_range(first_sunday, last, freq="W-SUN")
    if len(weeks) < 65:
        raise ValueError("At least 65 complete weeks of observed sales are required.")
    data = pd.DataFrame(rows)
    data["week_end"] = pd.to_datetime(data["week_end"])
    data["units"] = data["units"].astype(float)
    return data.pivot(index="week_end", columns="product_key", values="units").reindex(weeks).fillna(0)


def features(history):
    return np.column_stack([
        history[-1], history[-2], history[-4],
        history[-4:].mean(axis=0), history[-8:].mean(axis=0),
        history[-13:].mean(axis=0), history[-13:].std(axis=0),
    ])


def examples(values, start, stop):
    inputs, targets = [], []
    for origin in range(max(start, 13), stop - HORIZON + 1):
        inputs.append(features(values[:origin]))
        targets.append(values[origin:origin + HORIZON].T)
    return np.concatenate(inputs), np.concatenate(targets)


def predict(bundle, values):
    inputs = features(values)
    if not bundle["models"]:
        return np.repeat(inputs[:, 3:4], HORIZON, axis=1)
    return np.maximum(0, np.column_stack([model.predict(inputs) for model in bundle["models"]]))


def metrics(actual, estimated):
    error = estimated - actual
    total = actual.sum()
    return {
        "mae": float(np.abs(error).mean()),
        "rmse": float(np.sqrt(np.square(error).mean())),
        "wape": float(np.abs(error).sum() / total) if total else None,
        "mean_bias": float(error.mean()),
    }


def evaluate(bundle, values, start, stop):
    actual, estimated = [], []
    for origin in range(start, stop - HORIZON + 1, HORIZON):
        actual.append(values[origin:origin + HORIZON].T)
        estimated.append(predict(bundle, values[:origin]))
    return metrics(np.concatenate(actual), np.concatenate(estimated))


def train(history):
    train_end = len(history) - 24
    validation_end = len(history) - 12
    eligible = history.columns[(history.iloc[:train_end] > 0).sum() >= 12]
    if eligible.empty:
        raise ValueError("No product has sales in at least 12 training weeks.")
    values = history[eligible].to_numpy()
    x, y = examples(values, 0, train_end)
    candidates = {"four_week_mean": {"models": []}}
    for name, factory in {
        "ridge": lambda: Ridge(alpha=10),
        "hist_gradient_boosting": lambda: HistGradientBoostingRegressor(max_iter=75, random_state=SEED),
    }.items():
        candidates[name] = {"models": [factory().fit(x, y[:, step]) for step in range(HORIZON)]}
    validation = {name: evaluate(bundle, values, train_end, validation_end) for name, bundle in candidates.items()}
    winner = min(validation, key=lambda name: validation[name]["mae"])
    bundle = {**candidates[winner], "name": winner, "version": VERSION, "products": eligible.tolist()}
    report = {
        "model": winner, "version": VERSION, "products": len(eligible),
        "train_end": str(history.index[train_end - 1].date()),
        "validation_end": str(history.index[validation_end - 1].date()),
        "test_end": str(history.index[-1].date()),
        "validation": validation,
        "test": evaluate(bundle, values, validation_end, len(history)),
        "test_baseline": evaluate(candidates["four_week_mean"], values, validation_end, len(history)),
    }
    return bundle, report


def publish(repository, dates, bundle, forecast):
    date_keys = [int(day.strftime("%Y%m%d")) for day in dates]
    rows = [
        (date_keys[0], date_keys[step + 1], int(product), bundle["name"], VERSION,
         round(float(forecast[index, step]), 4), 7 * (step + 1), "OLIST")
        for index, product in enumerate(bundle["products"]) for step in range(HORIZON)
    ]
    connection = repository.connect()
    try:
        cursor = connection.cursor()
        # Serialize replacement because the legacy unique key permits NULL locations.
        cursor.execute("SELECT GET_LOCK('smart_retail_demand_v1_publish', 10)")
        if cursor.fetchone()[0] != 1:
            raise RuntimeError("Another demand forecast publication is running.")
        cursor.execute("DELETE FROM prediction_demand_forecast WHERE model_version=%s AND source_system='OLIST'", (VERSION,))
        cursor.executemany("""
            INSERT INTO prediction_demand_forecast
                (prediction_date_key, forecast_date_key, product_key, model_name, model_version,
                 forecast_quantity, horizon_days, source_system)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, rows)
        connection.commit()
    finally:
        connection.close()
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-db", action="store_true")
    args = parser.parse_args()
    repository = WarehouseRepository()
    history = read_history(repository)
    bundle, report = train(history)
    path = ROOT / "artifacts" / "demand"
    path.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path / "demand_model.joblib")
    bundle = joblib.load(path / "demand_model.joblib")
    values = history[bundle["products"]].to_numpy()
    forecast = predict(bundle, values)
    dates = pd.date_range(history.index[-1], periods=HORIZON + 1, freq="W-SUN")
    report["forecast_start"] = str((dates[0] + pd.Timedelta(days=1)).date())
    report["forecast_end"] = str(dates[-1].date())
    pd.DataFrame(forecast, index=bundle["products"], columns=[str(d.date()) for d in dates[1:]]) \
        .rename_axis("product_key").to_csv(path / "forecast.csv")
    if args.save_db:
        report["stored_rows"] = publish(repository, dates, bundle, forecast)
    (path / "evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
