from __future__ import annotations

import os
from pathlib import Path

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts" / "inventory"


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "smart_retail_dw"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        use_pure=True,
    )


def main() -> None:
    recommendations = pd.read_csv(ARTIFACTS / "inventory_recommendations.csv")
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM prediction_inventory_recommendation WHERE model_name=%s AND model_version=%s", ("rule_based_inventory_v1", "inventory-v1"))

    rows = []
    for r in recommendations.itertuples(index=False):
        rows.append((
            20181015,
            int(r.product_key),
            None if pd.isna(r.supplier_key) else int(r.supplier_key),
            None,
            "rule_based_inventory_v1",
            "inventory-v1",
            float(r.four_week_demand_proxy),
            int(r.on_hand),
            int(r.safety_stock),
            int(r.reorder_point),
            int(r.recommended_order_quantity),
            int(r.lead_time_days),
            float(r.service_level),
            str(r.reason_codes)[:255],
            "DERIVED_SYNTHETIC",
        ))

    insert_sql = """
        INSERT INTO prediction_inventory_recommendation
        (prediction_date_key, product_key, supplier_key, location_key, model_name, model_version,
         forecast_quantity, opening_stock, safety_stock, reorder_point, recommended_order_quantity,
         lead_time_days, service_level, recommendation_reason, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(rows), 1000):
        cursor.executemany(insert_sql, rows[start:start + 1000])
        conn.commit()
    cursor.close()
    conn.close()
    print({"inventory_recommendations_persisted": len(rows)})


if __name__ == "__main__":
    main()
