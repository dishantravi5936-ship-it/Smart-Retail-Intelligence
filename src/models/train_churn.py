from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import joblib
import mysql.connector
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (balanced_accuracy_score, classification_report,
                             confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts" / "churn"
SEED = 20260228


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "smart_retail_dw"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        use_pure=True,
    )


def extract_training_data() -> pd.DataFrame:
    conn = connect()
    query = """
        SELECT dc.canonical_customer_id,
               dc.state,
               fcp.first_observed_purchase,
               fcp.last_observed_purchase,
               fcp.delivered_order_count,
               fcp.item_value,
               fcp.days_from_first_to_cutoff,
               fcp.days_since_last_purchase,
               fcp.churn_label,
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
    df["observation_end_date"] = pd.to_datetime(df["observation_end_date"])
    df["first_observed_purchase"] = pd.to_datetime(df["first_observed_purchase"])
    df["last_observed_purchase"] = pd.to_datetime(df["last_observed_purchase"])

    df["purchase_frequency"] = df["delivered_order_count"].astype(float)
    df["recency_days"] = df["days_since_last_purchase"].astype(float)
    df["monetary_value"] = df["item_value"].astype(float)
    df["average_order_value"] = df["monetary_value"] / df["purchase_frequency"].clip(lower=1)
    df["purchase_span_days"] = df["days_from_first_to_cutoff"].astype(float)
    df["return_count"] = 0.0
    df["complaint_count"] = df["complaint_count"].fillna(0).astype(float)
    df["state"] = df["state"].fillna("UNKNOWN")
    return df


def chronological_splits(df: pd.DataFrame):
    ordered = df.sort_values(["last_observed_purchase", "canonical_customer_id"], kind="stable").reset_index(drop=True)
    n = len(ordered)
    train_end = int(n * 0.70)
    validation_end = int(n * 0.85)
    train = ordered.iloc[:train_end].copy()
    validation = ordered.iloc[train_end:validation_end].copy()
    test = ordered.iloc[validation_end:].copy()

    ids = set(train["canonical_customer_id"]) & set(validation["canonical_customer_id"])
    ids |= set(train["canonical_customer_id"]) & set(test["canonical_customer_id"])
    ids |= set(validation["canonical_customer_id"]) & set(test["canonical_customer_id"])
    if ids:
        raise RuntimeError("Customer overlap detected between chronological splits")

    return train, validation, test


def make_preprocessor(numeric_features: list[str], categorical_features: list[str], scale: bool) -> ColumnTransformer:
    numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        numeric_steps.append(("scaler", StandardScaler()))
    numeric = Pipeline(numeric_steps)
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("numeric", numeric, numeric_features),
        ("categorical", categorical, categorical_features),
    ])


def metrics(y_true, probabilities, threshold: float) -> dict:
    predictions = (probabilities >= threshold).astype(int)
    report = classification_report(y_true, predictions, output_dict=True, zero_division=0)
    return {
        "threshold": float(threshold),
        "precision_churn_1": float(report["1"]["precision"]),
        "recall_churn_1": float(report["1"]["recall"]),
        "f1_churn_1": float(report["1"]["f1-score"]),
        "precision_active_0": float(report["0"]["precision"]),
        "recall_active_0": float(report["0"]["recall"]),
        "f1_active_0": float(report["0"]["f1-score"]),
        "macro_f1": float(f1_score(y_true, predictions, average="macro")),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, predictions)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)) if len(np.unique(y_true)) > 1 else None,
        "confusion_matrix": confusion_matrix(y_true, predictions).tolist(),
    }


def tune_threshold(y_true, probabilities) -> float:
    precision, recall, thresholds = precision_recall_curve(y_true, probabilities)
    candidates = []
    for threshold in thresholds:
        predictions = (probabilities >= threshold).astype(int)
        candidate = f1_score(y_true, predictions, average="macro")
        candidates.append((candidate, float(threshold)))
    return max(candidates, key=lambda item: (item[0], -abs(item[1] - 0.5)))[1]


def main() -> None:
    df = extract_training_data()
    numeric_features = [
        "purchase_frequency", "recency_days", "monetary_value", "average_order_value",
        "purchase_span_days", "complaint_count", "return_count",
    ]
    categorical_features = ["state"]
    feature_columns = numeric_features + categorical_features

    train, validation, test = chronological_splits(df)
    y_train = train["churn_label"].astype(int)
    y_validation = validation["churn_label"].astype(int)
    y_test = test["churn_label"].astype(int)

    candidates = {
        "baseline_most_frequent": Pipeline([
            ("preprocessor", make_preprocessor(numeric_features, categorical_features, scale=False)),
            ("model", DummyClassifier(strategy="most_frequent", random_state=SEED)),
        ]),
        "logistic_regression": Pipeline([
            ("preprocessor", make_preprocessor(numeric_features, categorical_features, scale=True)),
            ("model", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED)),
        ]),
        "random_forest": Pipeline([
            ("preprocessor", make_preprocessor(numeric_features, categorical_features, scale=False)),
            ("model", RandomForestClassifier(n_estimators=80, min_samples_leaf=5,
                                             class_weight="balanced_subsample", n_jobs=-1,
                                             random_state=SEED)),
        ]),
        "hist_gradient_boosting": Pipeline([
            ("preprocessor", make_preprocessor(numeric_features, categorical_features, scale=False)),
            ("model", HistGradientBoostingClassifier(max_iter=150, learning_rate=0.08,
                                                     l2_regularization=1.0,
                                                     class_weight="balanced",
                                                     random_state=SEED)),
        ]),
    }

    evaluation = {}
    for name, pipeline in candidates.items():
        pipeline.fit(train[feature_columns], y_train)
        probabilities = pipeline.predict_proba(validation[feature_columns])[:, 1]
        threshold = 0.5
        if name != "baseline_most_frequent":
            threshold = tune_threshold(y_validation, probabilities)
        evaluation[name] = metrics(y_validation, probabilities, threshold)
        evaluation[name]["validation_threshold"] = threshold

    winner_name = max(
        evaluation,
        key=lambda name: (evaluation[name]["macro_f1"], evaluation[name]["recall_active_0"]),
    )
    winner_threshold = evaluation[winner_name]["validation_threshold"]

    final = candidates[winner_name]
    development = pd.concat([train, validation], ignore_index=True)
    y_development = development["churn_label"].astype(int)
    final.fit(development[feature_columns], y_development)

    test_probabilities = final.predict_proba(test[feature_columns])[:, 1]
    test_metrics = metrics(y_test, test_probabilities, winner_threshold)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "pipeline": final,
        "feature_columns": feature_columns,
        "numeric_features": numeric_features,
        "categorical_features": categorical_features,
        "model_name": winner_name,
        "model_version": "churn-v2",
        "threshold": winner_threshold,
        "observation_end_date": "2018-04-29",
        "observation_window_start": "2017-04-30",
        "followup_window_start": "2018-04-30",
        "followup_window_end": "2018-07-29",
        "random_seed": SEED,
    }, ARTIFACTS / "churn_model.joblib")

    feature_schema = {
        "feature_columns": feature_columns,
        "numeric_features": numeric_features,
        "categorical_features": categorical_features,
        "label_column": "churn_label",
        "label_definition": "1=no delivered purchase in 90-day future window; 0=delivered purchase in future window",
        "excluded_future_features": ["followup_delivered_order_count", "complaints_after_observation_end"],
    }
    (ARTIFACTS / "feature_schema.json").write_text(json.dumps(feature_schema, indent=2), encoding="utf-8")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "random_seed": SEED,
        "source": "MySQL fact_customer_period joined to dim_customer and fact_complaint",
        "total_rows": int(len(df)),
        "train_rows": int(len(train)),
        "validation_rows": int(len(validation)),
        "test_rows": int(len(test)),
        "class_counts": df["churn_label"].value_counts().sort_index().to_dict(),
        "chronological_boundaries": {
            "train_last_observation": train["last_observed_purchase"].max().strftime("%Y-%m-%d %H:%M:%S") if len(train) else None,
            "validation_last_observation": validation["last_observed_purchase"].max().strftime("%Y-%m-%d %H:%M:%S") if len(validation) else None,
            "test_last_observation": test["last_observed_purchase"].max().strftime("%Y-%m-%d %H:%M:%S") if len(test) else None,
        },
        "candidate_validation": evaluation,
        "winner": winner_name,
        "model_version": "churn-v2",
        "test_metrics": test_metrics,
    }
    (ARTIFACTS / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
