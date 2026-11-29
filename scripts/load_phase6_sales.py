from __future__ import annotations

import os
from datetime import date, timedelta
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


def load_dates(connection) -> None:
    start = date(2016, 9, 1)
    end = date(2018, 12, 31)
    rows = []
    current = start
    while current <= end:
        rows.append((date_key(current), current, current.year, (current.month - 1) // 3 + 1,
                     current.month, current.strftime("%B"), current.isocalendar().week,
                     current.day, current.isoweekday(), current.isoweekday() >= 6))
        current += timedelta(days=1)
    cursor = connection.cursor()
    cursor.executemany("""
        INSERT IGNORE INTO dim_date
        (date_key, full_date, year, quarter, month, month_name, week, day_of_month, day_of_week, is_weekend)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)
    connection.commit()
    cursor.close()


def load_dimensions(connection) -> None:
    products = pd.read_csv(PROCESSED / "canonical_products.csv")
    cursor = connection.cursor()
    cursor.execute("DELETE FROM fact_sales")
    cursor.execute("DELETE FROM dim_product")
    rows = [(
        "OLIST", str(r.source_record_id), str(r.canonical_product_id),
        "UNKNOWN_CATEGORY" if pd.isna(r.product_category_name) else str(r.product_category_name),
        None if pd.isna(r.product_name_lenght) else int(r.product_name_lenght),
        None if pd.isna(r.product_description_lenght) else int(r.product_description_lenght),
        None if pd.isna(r.product_photos_qty) else int(r.product_photos_qty),
        None if pd.isna(r.product_weight_g) else int(r.product_weight_g),
        None if pd.isna(r.product_length_cm) else int(r.product_length_cm),
        None if pd.isna(r.product_height_cm) else int(r.product_height_cm),
        None if pd.isna(r.product_width_cm) else int(r.product_width_cm),
        date(2016, 9, 1), None, True, None,
    ) for r in products.itertuples(index=False)]
    insert_sql = """
        INSERT INTO dim_product
        (source_system, source_product_id, canonical_product_id, category_name,
         product_name_length, product_description_length, photos_qty, weight_g,
         length_cm, height_cm, width_cm, effective_from, effective_to, is_current, row_hash)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(rows), 1000):
        cursor.executemany(insert_sql, rows[start:start + 1000])
        connection.commit()
    cursor.close()


def load_channel(connection) -> None:
    cursor = connection.cursor()
    cursor.execute("DELETE FROM fact_sales")
    cursor.close()


def load_sales(connection) -> None:
    orders = pd.read_csv(PROCESSED / "canonical_orders.csv")
    items = pd.read_csv(PROCESSED / "canonical_order_items.csv")
    orders["order_purchase_timestamp"] = pd.to_datetime(orders["order_purchase_timestamp"], errors="coerce")

    delivered = orders.loc[orders["order_status"].eq("delivered")].copy()
    sales = delivered.merge(items, left_on="source_record_id", right_on="order_id", how="inner", validate="one_to_many")

    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT product_key, source_product_id FROM dim_product")
    product_map = {row["source_product_id"]: int(row["product_key"]) for row in cursor}
    cursor.close()

    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT channel_key FROM dim_sales_channel WHERE channel_name='UNKNOWN_NOT_CAPTURED' AND channel_source='OLIST'")
    channel_row = cursor.fetchone()
    channel_key = int(channel_row["channel_key"])
    cursor.close()

    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT customer_key, canonical_customer_id FROM dim_customer")
    customer_map = {row["canonical_customer_id"]: int(row["customer_key"]) for row in cursor}
    cursor.close()

    cursor = connection.cursor()
    rows = []
    for r in sales.itertuples(index=False):
        if pd.isna(r.order_purchase_timestamp):
            continue
        product_key = product_map.get(str(r.product_id))
        if product_key is None:
            continue
        customer_key = customer_map.get(str(r.canonical_customer_id))
        if customer_key is None:
            continue
        purchase_date = r.order_purchase_timestamp.date()
        price = round(float(r.price), 2)
        freight = round(float(r.freight_value), 2)
        rows.append((
            str(r.canonical_order_item_id), date_key(purchase_date), customer_key, product_key,
            None, None, channel_key, None, "OLIST", str(r.source_record_id_x), int(r.order_item_id),
            "OBSERVED", 1, price, freight, price,
        ))

    insert_sql = """
        INSERT INTO fact_sales
        (order_item_natural_key, order_date_key, customer_key, product_key, seller_key,
         location_key, channel_key, payment_method_key, source_system, source_order_id,
         source_order_item_id, data_origin, quantity, unit_price, freight_amount,
         gross_sales_amount)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(rows), 1000):
        cursor.executemany(insert_sql, rows[start:start + 1000])
        connection.commit()
    cursor.close()


def main() -> None:
    conn = connect()
    load_dates(conn)
    load_dimensions(conn)
    load_channel(conn)
    load_sales(conn)
    conn.close()
    print("Phase 6 sales facts loaded")


if __name__ == "__main__":
    main()
