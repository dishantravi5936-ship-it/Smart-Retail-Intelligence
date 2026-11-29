from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts" / "churn"


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "smart_retail_dw"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        use_pure=True,
    )


def extract_features() -> pd.DataFrame:
    conn = connect()
    query = """
        SELECT dc.customer_key,
               dc.canonical_customer_id,
               dc.state,
               fcp.first_observed_purchase,
               fcp.last_observed_purchase,
               fcp.delivered_order_count,
               fcp.item_value,
               fcp.days_from_first_to_cutoff,
               fcp.days_since_last_purchase,
               fcp.observation_end_date,
               (SELECT COUNT(*) FROM fact_complaint c
                WHERE c.customer_key=fcp.customer_key
                  AND c.complaint_date_key <= CAST(DATE_FORMAT(fcp.observation_end_date, '%Y%m%d') AS UNSIGNED)
               ) AS complaint_count
        FROM fact_customer_period fcp
        JOIN dim_customer dc ON dc.customer_key = fcp.customer_key
    """
    df = pd.read_sql(query, conn)
    conn.close()

    df["purchase_frequency"] = df["delivered_order_count"].astype(float)
    df["recency_days"] = df["days_since_last_purchase"].astype(float)
    df["monetary_value"] = df["item_value"].astype(float)
    df["average_order_value"] = df["monetary_value"] / df["purchase_frequency"].clip(lower=1)
    df["purchase_span_days"] = df["days_from_first_to_cutoff"].astype(float)
    df["complaint_count"] = df["complaint_count"].fillna(0).astype(float)
    df["return_count"] = 0.0
    df["state"] = df["state"].fillna("UNKNOWN")
    return df


def risk_category(probability: float) -> str:
    if probability >= 0.70:
        return "HIGH"
    if probability >= 0.40:
        return "MEDIUM"
    return "LOW"


def predict(save_db: bool = False) -> pd.DataFrame:
    bundle = joblib.load(ARTIFACTS / "churn_model.joblib")
    df = extract_features()
    probabilities = bundle["pipeline"].predict_proba(df[bundle["feature_columns"]])[:, 1]
    threshold = float(bundle["threshold"])
    timestamp = datetime.now(timezone.utc).replace(tzinfo=None)

    output = pd.DataFrame({
        "canonical_customer_id": df["canonical_customer_id"],
        "customer_key": df["customer_key"].astype(int),
        "churn_probability": probabilities,
        "threshold": threshold,
        "predicted_label": (probabilities >= threshold).astype(int),
        "risk_category": [risk_category(value) for value in probabilities],
        "prediction_timestamp": timestamp,
        "model_name": bundle["model_name"],
        "model_version": bundle["model_version"],
    })

    if save_db:
        conn = connect()
        cursor = conn.cursor()
        cursor.execute("""
            ALTER TABLE prediction_churn_score
              ADD COLUMN IF NOT EXISTS prediction_timestamp DATETIME(3) NOT NULL
              AFTER prediction_date_key
        """)
        cursor.execute("""
            ALTER TABLE prediction_churn_score
              ADD COLUMN IF NOT EXISTS risk_category VARCHAR(20) NOT NULL
              AFTER predicted_label
        """)

        rows = [(
            20181031, timestamp, int(r.customer_key), str(r.model_name), str(r.model_version),
            float(r.churn_probability), float(r.threshold), int(r.predicted_label),
            str(r.risk_category), pd.Timestamp("2018-04-29").date(), "OLIST",
        ) for r in output.itertuples(index=False)]

        version = str(bundle["model_version"])
        superseded = "churn-v1" if version == "churn-v2" else version
        cursor.execute("""
            DELETE FROM prediction_churn_score
            WHERE model_version IN (%s, %s) AND prediction_date_key=%s AND source_system='OLIST'
        """, (version, superseded, 20181031))
        insert_sql = """
            INSERT INTO prediction_churn_score
            (prediction_date_key, prediction_timestamp, customer_key, model_name, model_version,
             churn_probability, threshold, predicted_label, risk_category, observation_end_date, source_system)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """
        for start in range(0, len(rows), 1000):
            cursor.executemany(insert_sql, rows[start:start + 1000])
            conn.commit()
        cursor.close()
        conn.close()

    return output


def main() -> None:
    save_db = "--save-db" in os.sys.argv
    output = predict(save_db=save_db)
    print(output[["canonical_customer_id", "churn_probability", "predicted_label", "risk_category", "prediction_timestamp", "model_name", "model_version"]].head(10).to_string(index=False))
    print(f"Predictions: {len(output)}")


if __name__ == "__main__":
    main()
