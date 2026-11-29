from __future__ import annotations

import os
from datetime import date, datetime, timedelta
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
    end = date(2018, 10, 31)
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
        (date_key, full_date, year, quarter, month, month_name, week, day_of_month,
         day_of_week, is_weekend)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)
    connection.commit()
    cursor.close()


def load_customers(connection) -> None:
    df = pd.read_csv(PROCESSED / "canonical_customers.csv")
    cursor = connection.cursor()
    cursor.execute("DELETE FROM fact_customer_period")
    cursor.execute("DELETE FROM fact_complaint")
    cursor.execute("DELETE FROM dim_customer")
    rows = [
        ("OLIST", str(r.source_record_id), str(r.canonical_customer_id),
         None if pd.isna(r.customer_zip_code_prefix) else str(int(r.customer_zip_code_prefix)),
         None if pd.isna(r.customer_city) else str(r.customer_city),
         None if pd.isna(r.customer_state) else str(r.customer_state),
         int(r.order_customer_id_count), date(2016, 9, 1), None, True, None)
        for r in df.itertuples(index=False)
    ]
    insert_sql = """
        INSERT INTO dim_customer
        (source_system, source_customer_id, canonical_customer_id, zip_code_prefix, city, state,
         order_customer_id_count, effective_from, effective_to, is_current, row_hash)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(rows), 1000):
        cursor.executemany(insert_sql, rows[start:start + 1000])
        connection.commit()
    cursor.close()


def load_customer_period(connection) -> None:
    activity = pd.read_csv(PROCESSED / "customer_activity_and_churn.csv")
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT customer_key, canonical_customer_id FROM dim_customer WHERE source_system='OLIST'")
    mapping = {row["canonical_customer_id"]: int(row["customer_key"]) for row in cursor}
    cursor.close()

    period_key = date_key(date(2018, 4, 30))
    rows = []
    for r in activity.itertuples(index=False):
        customer_key = mapping.get(str(r.canonical_customer_id))
        if customer_key is None:
            continue
        rows.append((
            period_key, customer_key,
            pd.Timestamp(r.observation_window_start).date(), pd.Timestamp(r.observation_window_end).date(),
            None if pd.isna(r.first_observed_purchase) else pd.Timestamp(r.first_observed_purchase).to_pydatetime(),
            None if pd.isna(r.last_observed_purchase) else pd.Timestamp(r.last_observed_purchase).to_pydatetime(),
            int(r.observation_delivered_order_count), float(r.observation_item_value),
            int(r.followup_delivered_order_count), int(r.days_from_first_to_cutoff),
            int(r.days_since_last_observed_purchase), int(r.churn_label),
            str(r.label_method), str(r.label_source),
        ))

    cursor = connection.cursor()
    insert_sql = """
        INSERT INTO fact_customer_period
        (period_date_key, customer_key, observation_start_date, observation_end_date,
         first_observed_purchase, last_observed_purchase, delivered_order_count, item_value,
         followup_delivered_order_count, days_from_first_to_cutoff, days_since_last_purchase,
         churn_label, label_method, label_source)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(rows), 1000):
        cursor.executemany(insert_sql, rows[start:start + 1000])
        connection.commit()
    cursor.close()


def load_complaints(connection) -> None:
    complaints = pd.read_csv(PROCESSED / "synthetic_customer_complaints.csv")
    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT customer_key, canonical_customer_id FROM dim_customer WHERE source_system='OLIST'")
    customer_map = {row["canonical_customer_id"]: int(row["customer_key"]) for row in cursor}
    cursor.close()

    cursor = connection.cursor()
    cursor.execute("INSERT IGNORE INTO dim_complaint_category (category_name, data_origin) VALUES ('late_delivery','SYNTHETIC'),('damaged_item','SYNTHETIC'),('wrong_item','SYNTHETIC'),('refund_request','SYNTHETIC'),('product_quality','SYNTHETIC')")
    connection.commit()
    cursor.close()

    cursor = connection.cursor(dictionary=True)
    cursor.execute("SELECT complaint_category_key, category_name FROM dim_complaint_category")
    category_map = {row["category_name"]: int(row["complaint_category_key"]) for row in cursor}
    cursor.close()

    cursor = connection.cursor()
    rows = []
    for r in complaints.itertuples(index=False):
        customer_key = customer_map.get(str(r.canonical_customer_id))
        category_key = category_map.get(str(r.complaint_type))
        if customer_key is None or category_key is None:
            continue
        rows.append((str(r.complaint_id), date_key(pd.Timestamp(r.complaint_date).date()),
                     customer_key, category_key, str(r.status), str(r.source_system),
                     str(r.source_record_id), str(r.data_origin)))
    insert_sql = """
        INSERT IGNORE INTO fact_complaint
        (complaint_natural_key, complaint_date_key, customer_key, complaint_category_key,
         complaint_status, source_system, source_record_id, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for start in range(0, len(rows), 1000):
        cursor.executemany(insert_sql, rows[start:start + 1000])
        connection.commit()
    cursor.close()


def main() -> None:
    conn = connect()
    load_dates(conn)
    load_customers(conn)
    load_customer_period(conn)
    load_complaints(conn)
    conn.close()
    print("Phase 5 source loading complete")


if __name__ == "__main__":
    main()
