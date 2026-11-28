from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql" / "phase3"
ARTIFACTS = ROOT / "artifacts"

EXPECTED_FILES = {
    "canonical_customers.csv": {"canonical_customer_id", "source_system", "source_record_id", "customer_zip_code_prefix", "customer_city", "customer_state", "order_customer_id_count"},
    "canonical_orders.csv": {"canonical_order_id", "source_system", "source_record_id", "canonical_customer_id", "order_status", "order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"},
    "canonical_order_items.csv": {"canonical_order_item_id", "source_system", "source_record_id", "order_id", "order_item_id", "product_id", "seller_id", "price", "freight_value"},
    "canonical_products.csv": {"canonical_product_id", "source_system", "source_record_id", "product_id", "product_category_name", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"},
    "canonical_payments.csv": {"canonical_payment_id", "source_system", "source_record_id", "order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"},
    "customer_activity_and_churn.csv": {"canonical_customer_id", "first_observed_purchase", "last_observed_purchase", "observation_delivered_order_count", "observation_item_value", "followup_delivered_order_count", "churn_label", "label_method", "label_source"},
    "synthetic_inventory_snapshots.csv": {"inventory_snapshot_id", "snapshot_date", "canonical_product_id", "source_product_id", "opening_stock", "receipts", "sales", "adjustments", "closing_stock", "data_origin"},
    "synthetic_stock_movements.csv": {"movement_id", "movement_date", "canonical_product_id", "source_product_id", "movement_type", "quantity", "data_origin"},
    "synthetic_customer_complaints.csv": {"complaint_id", "complaint_date", "canonical_customer_id", "source_record_id", "complaint_type", "status", "data_origin"},
    "synthetic_suppliers.csv": {"supplier_id", "supplier_name", "data_origin", "lead_time_days"},
    "synthetic_product_supplier_lead_times.csv": {"canonical_product_id", "source_record_id", "supplier_id", "lead_time_days", "data_origin"},
}


def main() -> None:
    missing_files = []
    missing_columns = {}

    for filename, expected in EXPECTED_FILES.items():
        path = PROCESSED / filename
        if not path.exists():
            missing_files.append(filename)
            continue
        actual = set(pd.read_csv(path, nrows=0).columns)
        missing = sorted(expected - actual)
        if missing:
            missing_columns[filename] = missing

    ddl_text = "\n".join(path.read_text(encoding="utf-8") for path in SQL_DIR.glob("*.sql"))
    forbidden_tokens = ["NOT NOT", "UCI:CUSTOMER", "UCI:PRODUCT", "TODO"]
    forbidden_matches = {token: ddl_text.count(token) for token in forbidden_tokens}

    table_names = [
        "stg_olist_customers", "stg_olist_orders", "stg_olist_order_items",
        "dim_customer", "dim_product", "dim_date", "dim_location", "dim_seller",
        "dim_supplier", "dim_sales_channel", "dim_payment_method", "dim_complaint_category",
        "fact_sales", "fact_inventory_movement", "fact_inventory_snapshot", "fact_return",
        "fact_complaint", "fact_customer_period", "prediction_churn_score",
        "prediction_demand_forecast", "prediction_inventory_recommendation",
    ]
    missing_tables = [name for name in table_names if name not in ddl_text]

    result = {
        "missing_processed_files": missing_files,
        "missing_expected_columns": missing_columns,
        "missing_ddl_tables": missing_tables,
        "forbidden_ddl_tokens": forbidden_matches,
        "overall_pass": not missing_files and not missing_columns and not missing_tables and not any(forbidden_matches.values()),
    }

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "phase3_schema_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
