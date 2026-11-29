from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "smart_retail_dw"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        use_pure=True,
    )


def date_key(value: date) -> int:
    return value.year * 10000 + value.month * 100 + value.day


def main() -> None:
    conn = connect()
    cursor = conn.cursor()

    suppliers = pd.read_csv(PROCESSED / "synthetic_suppliers.csv")
    cursor.execute("DELETE FROM fact_inventory_movement")
    cursor.execute("DELETE FROM fact_inventory_snapshot")
    cursor.execute("DELETE FROM dim_supplier")

    supplier_rows = []
    for r in suppliers.itertuples(index=False):
        supplier_rows.append((str(r.supplier_id), str(r.supplier_name), str(r.data_origin), int(r.lead_time_days), date(2018, 4, 30), None, True))
    cursor.executemany("""
        INSERT INTO dim_supplier
        (supplier_id, supplier_name, data_origin, lead_time_days, effective_from, effective_to, is_current)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, supplier_rows)
    conn.commit()

    cursor.execute("SELECT supplier_key, supplier_id FROM dim_supplier")
    supplier_map = {supplier_id: int(key) for key, supplier_id in cursor}

    cursor.execute("SELECT product_key, source_product_id FROM dim_product WHERE source_system='OLIST' AND is_current=TRUE")
    product_map = {source_id: int(key) for key, source_id in cursor}

    inventory = pd.read_csv(PROCESSED / "synthetic_inventory_snapshots.csv")
    inventory_rows = []
    for r in inventory.itertuples(index=False):
        product_key = product_map.get(str(r.source_product_id))
        if product_key is None:
            continue
        inventory_rows.append((
            str(r.inventory_snapshot_id), date_key(pd.Timestamp(r.snapshot_date).date()), product_key,
            int(r.opening_stock), int(r.receipts), int(r.sales), int(r.adjustments), int(r.closing_stock),
            str(r.source_system), str(r.source_product_id), str(r.data_origin),
        ))

    insert_snapshot = """
        INSERT INTO fact_inventory_snapshot
        (snapshot_natural_key, snapshot_date_key, product_key, opening_stock, receipts, sales,
         adjustments, closing_stock, source_system, source_record_id, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(inventory_rows), 1000):
        cursor.executemany(insert_snapshot, inventory_rows[start:start + 1000])
        conn.commit()

    movements = pd.read_csv(PROCESSED / "synthetic_stock_movements.csv")
    movement_rows = []
    for r in movements.itertuples(index=False):
        product_key = product_map.get(str(r.source_product_id))
        if product_key is None:
            continue
        movement_rows.append((
            str(r.movement_id), date_key(pd.Timestamp(r.movement_date).date()), product_key,
            None, str(r.movement_type), int(r.quantity), "OLIST",
            str(r.source_product_id), str(r.data_origin),
        ))

    insert_movement = """
        INSERT INTO fact_inventory_movement
        (movement_natural_key, movement_date_key, product_key, supplier_key, movement_type,
         quantity, source_system, source_record_id, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(movement_rows), 1000):
        cursor.executemany(insert_movement, movement_rows[start:start + 1000])
        conn.commit()

    cursor.close()
    conn.close()
    print({"suppliers": len(supplier_rows), "inventory_snapshots": len(inventory_rows), "stock_movements": len(movement_rows)})


if __name__ == "__main__":
    main()
