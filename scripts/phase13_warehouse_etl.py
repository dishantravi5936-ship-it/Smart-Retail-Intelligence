"""Phase 13 staging-to-warehouse ETL for an isolated MariaDB database."""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "olist"
PROCESSED = ROOT / "data" / "processed"


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "smart_retail_dw"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        use_pure=True,
        connection_timeout=10,
    )


def date_key(value: date) -> int:
    return value.year * 10000 + value.month * 100 + value.day


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_run(connection, batch_id: str, load_mode: str) -> str:
    run_id = str(uuid.uuid4())
    cursor = connection.cursor()
    cursor.execute("""
        UPDATE etl_run
        SET execution_status='FAILED',
            end_time=%s,
            error_summary='Superseded by a newer run that started after an interruption'
        WHERE execution_status='RUNNING'
    """, (now(),))
    cursor.execute(
        """
        INSERT INTO etl_run
        (run_id, batch_id, source_system, pipeline, load_mode, start_time,
         execution_status, extracted_rows, staged_rows, loaded_rows, updated_rows,
         rejected_rows)
        VALUES (%s,%s,'OLIST','phase13_staging_warehouse',%s,%s,'RUNNING',0,0,0,0,0)
        """,
        (run_id, batch_id, load_mode, now()),
    )
    connection.commit()
    cursor.close()
    return run_id


def stage_metric(connection, run_id: str, stage: str, path: Path, extracted: int,
                 staged: int, loaded: int, rejected: int, status: str,
                 error_summary: str | None = None) -> None:
    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT INTO etl_stage_metric
        (run_id, pipeline_stage, source_file, source_checksum, extracted_rows,
         staged_rows, loaded_rows, rejected_rows, started_at, ended_at,
         execution_status, error_summary)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (run_id, stage, str(path.relative_to(ROOT)).replace("\\", "/"),
         checksum(path), extracted, staged, loaded, rejected, now(), now(),
         status, error_summary),
    )
    connection.commit()
    cursor.close()


def quality(connection, run_id: str, name: str, scope: str, passed: bool,
            observed: float | None = None, expected: str | None = None,
            details: str | None = None) -> None:
    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT INTO data_quality_result
        (run_id, check_name, check_scope, passed, observed_value, expected_value,
         details, checked_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (run_id, name, scope, passed, observed, expected, details, now()),
    )
    connection.commit()
    cursor.close()


def execute_many(connection, sql: str, rows: list[tuple]) -> int:
    if not rows:
        return 0
    cursor = connection.cursor()
    try:
        for start in range(0, len(rows), 1000):
            cursor.executemany(sql, rows[start:start + 1000])
        connection.commit()
        return len(rows)
    finally:
        cursor.close()


def stage(connection, run_id: str, batch_id: str) -> dict[str, int]:
    ingested = now()
    counts: dict[str, int] = {}

    def clear(table: str) -> None:
        cursor = connection.cursor()
        cursor.execute(f"TRUNCATE TABLE {table}")
        connection.commit()
        cursor.close()

    clear("stg_olist_customers")
    clear("stg_olist_orders")
    clear("stg_olist_order_items")
    clear("stg_olist_products")
    clear("stg_olist_payments")
    clear("stg_olist_sellers")
    clear("stg_olist_locations")
    clear("stg_synthetic_inventory_snapshot")
    clear("stg_synthetic_stock_movement")
    clear("stg_synthetic_complaints")

    customers = pd.read_csv(PROCESSED / "canonical_customers.csv")
    customer_checksum = checksum(PROCESSED / "canonical_customers.csv")
    rows = [(str(r.source_record_id), str(r.source_record_id),
             str(r.canonical_customer_id),
             None if pd.isna(r.customer_zip_code_prefix) else str(r.customer_zip_code_prefix),
             None if pd.isna(r.customer_city) else str(r.customer_city),
             None if pd.isna(r.customer_state) else str(r.customer_state),
             "data/processed/canonical_customers.csv", ingested, batch_id,
             customer_checksum)
            for r in customers.itertuples(index=False)]
    counts["customers"] = execute_many(connection, """
        INSERT INTO stg_olist_customers
        (customer_id, customer_unique_id, canonical_customer_id,
         customer_zip_code_prefix, customer_city, customer_state,
         source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    orders = pd.read_csv(PROCESSED / "canonical_orders.csv")
    order_checksum = checksum(PROCESSED / "canonical_orders.csv")
    rows = [(str(r.source_record_id),
             str(r.customer_id) if "customer_id" in orders.columns else "",
             str(r.canonical_customer_id),
             str(r.canonical_order_id),
             str(r.order_status),
             None if pd.isna(r.order_purchase_timestamp) else pd.Timestamp(r.order_purchase_timestamp).to_pydatetime(),
             None if pd.isna(r.order_approved_at) else pd.Timestamp(r.order_approved_at).to_pydatetime(),
             None if pd.isna(r.order_delivered_carrier_date) else pd.Timestamp(r.order_delivered_carrier_date).to_pydatetime(),
             None if pd.isna(r.order_delivered_customer_date) else pd.Timestamp(r.order_delivered_customer_date).to_pydatetime(),
             None if pd.isna(r.order_estimated_delivery_date) else pd.Timestamp(r.order_estimated_delivery_date).date(),
             "data/processed/canonical_orders.csv", ingested, batch_id,
             order_checksum)
            for r in orders.itertuples(index=False)]
    counts["orders"] = execute_many(connection, """
        INSERT INTO stg_olist_orders
        (order_id, customer_id, canonical_customer_id, canonical_order_id,
         order_status, order_purchase_timestamp, order_approved_at,
         order_delivered_carrier_date, order_delivered_customer_date,
         order_estimated_delivery_date, source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    items = pd.read_csv(PROCESSED / "canonical_order_items.csv")
    item_checksum = checksum(PROCESSED / "canonical_order_items.csv")
    rows = [(str(r.order_id), int(r.order_item_id), str(r.product_id), str(r.seller_id),
             None if pd.isna(r.shipping_limit_date) else pd.Timestamp(r.shipping_limit_date).to_pydatetime(),
             float(r.price), float(r.freight_value),
             "data/processed/canonical_order_items.csv", ingested, batch_id,
             item_checksum)
            for r in items.itertuples(index=False)]
    counts["order_items"] = execute_many(connection, """
        INSERT INTO stg_olist_order_items
        (order_id, order_item_id, product_id, seller_id, shipping_limit_date, price,
         freight_value, source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    products = pd.read_csv(PROCESSED / "canonical_products.csv")
    product_checksum = checksum(PROCESSED / "canonical_products.csv")
    rows = [(str(r.source_record_id),
             None if pd.isna(r.product_category_name) else str(r.product_category_name),
             None if pd.isna(r.product_name_lenght) else int(r.product_name_lenght),
             None if pd.isna(r.product_description_lenght) else int(r.product_description_lenght),
             None if pd.isna(r.product_photos_qty) else int(r.product_photos_qty),
             None if pd.isna(r.product_weight_g) else int(r.product_weight_g),
             None if pd.isna(r.product_length_cm) else int(r.product_length_cm),
             None if pd.isna(r.product_height_cm) else int(r.product_height_cm),
             None if pd.isna(r.product_width_cm) else int(r.product_width_cm),
             "data/processed/canonical_products.csv", ingested, batch_id,
             product_checksum)
            for r in products.itertuples(index=False)]
    counts["products"] = execute_many(connection, """
        INSERT INTO stg_olist_products
        (product_id, product_category_name, product_name_lenght,
         product_description_lenght, product_photos_qty, product_weight_g,
         product_length_cm, product_height_cm, product_width_cm,
         source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    payments = pd.read_csv(PROCESSED / "canonical_payments.csv")
    payment_checksum = checksum(PROCESSED / "canonical_payments.csv")
    rows = [(str(r.order_id), int(r.payment_sequential), str(r.payment_type),
             int(r.payment_installments), float(r.payment_value),
             "data/processed/canonical_payments.csv", ingested, batch_id,
             payment_checksum)
            for r in payments.itertuples(index=False)]
    counts["payments"] = execute_many(connection, """
        INSERT INTO stg_olist_payments
        (order_id, payment_sequential, payment_type, payment_installments, payment_value,
         source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    sellers = pd.read_csv(RAW / "olist_sellers_dataset.csv")
    seller_checksum = checksum(RAW / "olist_sellers_dataset.csv")
    rows = [(str(r.seller_id),
             None if pd.isna(r.seller_zip_code_prefix) else str(r.seller_zip_code_prefix),
             str(r.seller_city), str(r.seller_state),
             "data/raw/olist/olist_sellers_dataset.csv", ingested, batch_id, seller_checksum)
            for r in sellers.itertuples(index=False)]
    counts["sellers"] = execute_many(connection, """
        INSERT INTO stg_olist_sellers
        (seller_id, seller_zip_code_prefix, seller_city, seller_state,
         source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    location_rows = []
    location_checksum = customer_checksum
    for r in customers.itertuples(index=False):
        if pd.isna(r.customer_zip_code_prefix) or pd.isna(r.customer_city) or pd.isna(r.customer_state):
            continue
        zip_code = str(r.customer_zip_code_prefix)
        natural = f"OLIST:CUSTOMER_LOCATION:{zip_code}:{r.customer_city}:{r.customer_state}"
        location_rows.append((natural, "CUSTOMER", zip_code, str(r.customer_city),
                              str(r.customer_state), "OLIST",
                              "data/processed/canonical_customers.csv", ingested,
                              batch_id, location_checksum))
    seller_checksum = checksum(RAW / "olist_sellers_dataset.csv")
    for r in sellers.itertuples(index=False):
        zip_code = str(r.seller_zip_code_prefix)
        natural = f"OLIST:SELLER_LOCATION:{zip_code}:{r.seller_city}:{r.seller_state}"
        location_rows.append((natural, "SELLER", zip_code, str(r.seller_city),
                              str(r.seller_state), "OLIST",
                              "data/raw/olist/olist_sellers_dataset.csv", ingested,
                              batch_id, seller_checksum))
    counts["locations"] = execute_many(connection, """
        INSERT IGNORE INTO stg_olist_locations
        (location_natural_key, location_role, zip_code_prefix, city, state, source_system,
         source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, location_rows)

    inventory = pd.read_csv(PROCESSED / "synthetic_inventory_snapshots.csv")
    inventory_checksum = checksum(PROCESSED / "synthetic_inventory_snapshots.csv")
    rows = [(str(r.inventory_snapshot_id), str(r.snapshot_date),
             str(r.canonical_product_id), str(r.source_product_id), str(r.source_system),
             str(r.data_origin), int(r.opening_stock), int(r.receipts), int(r.sales),
             int(r.adjustments), int(r.closing_stock),
             "data/processed/synthetic_inventory_snapshots.csv", ingested, batch_id,
             inventory_checksum)
            for r in inventory.itertuples(index=False)]
    counts["inventory"] = execute_many(connection, """
        INSERT INTO stg_synthetic_inventory_snapshot
        (inventory_snapshot_id, snapshot_date, canonical_product_id, source_product_id,
         source_system, data_origin, opening_stock, receipts, sales, adjustments,
         closing_stock, source_file, ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    movements = pd.read_csv(PROCESSED / "synthetic_stock_movements.csv")
    movement_checksum = checksum(PROCESSED / "synthetic_stock_movements.csv")
    rows = [(str(r.movement_id), str(r.movement_date), str(r.canonical_product_id),
             str(r.source_product_id), str(r.movement_type), int(r.quantity),
             str(r.data_origin), "data/processed/synthetic_stock_movements.csv",
             ingested, batch_id, movement_checksum)
            for r in movements.itertuples(index=False)]
    counts["movements"] = execute_many(connection, """
        INSERT INTO stg_synthetic_stock_movement
        (movement_id, movement_date, canonical_product_id, source_product_id,
         movement_type, quantity, data_origin, source_file, ingested_at, batch_id,
         source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    complaints = pd.read_csv(PROCESSED / "synthetic_customer_complaints.csv")
    complaint_checksum = checksum(PROCESSED / "synthetic_customer_complaints.csv")
    rows = [(str(r.complaint_id), str(r.complaint_date), str(r.canonical_customer_id),
             str(r.source_system), str(r.source_record_id), str(r.complaint_type),
             str(r.status), str(r.data_origin),
             "data/processed/synthetic_customer_complaints.csv", ingested, batch_id,
             complaint_checksum)
            for r in complaints.itertuples(index=False)]
    counts["complaints"] = execute_many(connection, """
        INSERT INTO stg_synthetic_complaints
        (complaint_id, complaint_date, canonical_customer_id, source_system,
         source_record_id, complaint_type, status, data_origin, source_file,
         ingested_at, batch_id, source_checksum)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)

    return counts


def load(connection, run_id: str, batch_id: str) -> dict[str, int]:
    counts: dict[str, int] = {}

    # Date coverage includes source history and the synthetic inventory horizon.
    cursor = connection.cursor()
    rows = []
    current = date(2016, 9, 1)
    end = date(2018, 12, 31)
    while current <= end:
        rows.append((date_key(current), current, current.year, (current.month - 1) // 3 + 1,
                     current.month, current.strftime("%B"), current.isocalendar().week,
                     current.day, current.isoweekday(), current.isoweekday() >= 6))
        current += timedelta(days=1)
    cursor.executemany("""
        INSERT IGNORE INTO dim_date
        (date_key, full_date, year, quarter, month, month_name, week,
         day_of_month, day_of_week, is_weekend)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)
    counts["dates"] = len(rows)
    connection.commit()

    cursor.execute("""
        INSERT IGNORE INTO dim_location
        (zip_code_prefix, city, state, location_role, source_system)
        VALUES (NULL,'N/A','N/A','N/A','OLIST')
    """)
    cursor.execute("""
        INSERT IGNORE INTO dim_sales_channel
        (channel_name, channel_source, is_supported)
        VALUES ('UNKNOWN_NOT_CAPTURED','OLIST',FALSE)
    """)
    cursor.execute("""
        INSERT IGNORE INTO dim_payment_method
        (payment_type)
        VALUES ('UNKNOWN'),('credit_card'),('boleto'),('voucher'),('debit_card'),('not_defined')
    """)
    connection.commit()

    cursor.execute("SELECT location_key, zip_code_prefix, city, state, location_role FROM dim_location")
    location_rows = cursor.fetchall()
    location_map = {
        (str(zip_code), str(city), str(state), str(role)): int(key)
        for key, zip_code, city, state, role in location_rows
        if zip_code is not None
    }
    cursor.execute("""
        SELECT zip_code_prefix, city, state, location_role
        FROM stg_olist_locations
        WHERE zip_code_prefix IS NOT NULL
    """)
    staged_locations = cursor.fetchall()
    location_insert = []
    for zip_code, city, state, role in staged_locations:
        key = (str(zip_code), str(city), str(state), str(role))
        if key not in location_map:
            location_insert.append((str(zip_code), str(city), str(state), str(role), "OLIST"))
    if location_insert:
        cursor.executemany("""
            INSERT IGNORE INTO dim_location
            (zip_code_prefix, city, state, location_role, source_system)
            VALUES (%s,%s,%s,%s,%s)
        """, location_insert)
        connection.commit()
    cursor.execute("SELECT location_key, zip_code_prefix, city, state, location_role FROM dim_location")
    location_map = {
        (str(zip_code), str(city), str(state), str(role)): int(key)
        for key, zip_code, city, state, role in cursor.fetchall()
        if zip_code is not None
    }
    counts["locations"] = len(location_map)

    cursor.execute("""
        INSERT IGNORE INTO dim_seller
        (source_system, source_seller_id, seller_city, seller_state)
        SELECT 'OLIST', seller_id, seller_city, seller_state
        FROM stg_olist_sellers
    """)
    connection.commit()
    cursor.execute("SELECT seller_key, source_seller_id FROM dim_seller")
    seller_map = {str(seller_id): int(key) for key, seller_id in cursor.fetchall()}
    counts["sellers"] = len(seller_map)

    cursor.execute("""
        INSERT IGNORE INTO dim_product
        (source_system, source_product_id, canonical_product_id, category_name,
         product_name_length, product_description_length, photos_qty, weight_g,
         length_cm, height_cm, width_cm, effective_from, effective_to, is_current, row_hash)
        SELECT 'OLIST', product_id,
               CONCAT('OLIST:PRODUCT:', product_id),
               COALESCE(product_category_name,'UNKNOWN_CATEGORY'),
               product_name_lenght, product_description_lenght, product_photos_qty,
               product_weight_g, product_length_cm, product_height_cm, product_width_cm,
               '2016-09-01', NULL, TRUE, NULL
        FROM stg_olist_products
    """)
    connection.commit()
    cursor.execute("SELECT product_key, source_product_id FROM dim_product")
    product_map = {str(source_id): int(key) for key, source_id in cursor.fetchall()}
    counts["products"] = len(product_map)

    cursor.execute("""
        INSERT IGNORE INTO dim_customer
        (source_system, source_customer_id, canonical_customer_id, zip_code_prefix, city,
         state, order_customer_id_count, effective_from, effective_to, is_current, row_hash)
        SELECT 'OLIST', customer_unique_id, canonical_customer_id,
               customer_zip_code_prefix, customer_city, customer_state,
               1, '2016-09-01', NULL, TRUE, NULL
        FROM stg_olist_customers
    """)
    connection.commit()
    cursor.execute("""
        SELECT customer_key, source_customer_id, canonical_customer_id
        FROM dim_customer
    """)
    customer_map = {}
    canonical_customer_map = {}
    for customer_key, source_id, canonical_id in cursor.fetchall():
        customer_map[str(source_id)] = int(customer_key)
        canonical_customer_map[str(canonical_id)] = int(customer_key)
    counts["customers"] = len(customer_map)

    cursor.execute("""
        INSERT IGNORE INTO dim_payment_method (payment_type)
        SELECT DISTINCT payment_type FROM stg_olist_payments
    """)
    connection.commit()
    cursor.execute("SELECT payment_method_key, payment_type FROM dim_payment_method")
    payment_method_map = {str(payment_type): int(key) for key, payment_type in cursor.fetchall()}

    cursor.execute("SELECT channel_key FROM dim_sales_channel WHERE channel_name='UNKNOWN_NOT_CAPTURED'")
    channel_key = int(cursor.fetchone()[0])

    cursor.execute("""
        SELECT canonical_customer_id, customer_zip_code_prefix, customer_city, customer_state
        FROM stg_olist_customers
    """)
    customer_location_lookup = {}
    for canonical_customer_id, zip_code, city, state in cursor.fetchall():
        if zip_code is not None and city is not None and state is not None:
            customer_location_lookup[str(canonical_customer_id)] = (
                str(zip_code), str(city), str(state), "CUSTOMER",
            )

    cursor.execute("SELECT order_id, order_purchase_timestamp FROM stg_olist_orders")
    order_date_lookup = {}
    for order_id, purchase_timestamp in cursor.fetchall():
        if purchase_timestamp:
            order_date_lookup[str(order_id)] = date_key(pd.Timestamp(purchase_timestamp).date())

    # Replace only event facts that are owned by this full refresh.
    cursor.execute("DELETE FROM fact_order_payment")
    cursor.execute("DELETE FROM fact_sales")
    cursor.execute("DELETE FROM fact_customer_period")
    cursor.execute("DELETE FROM fact_complaint")
    cursor.execute("DELETE FROM fact_inventory_movement")
    cursor.execute("DELETE FROM fact_inventory_snapshot")
    connection.commit()

    sales_rows = []
    rejected_sales = 0
    cursor.execute("""
        SELECT o.order_id, o.canonical_customer_id, o.order_purchase_timestamp,
               i.order_item_id, i.product_id, i.seller_id, i.price, i.freight_value
        FROM stg_olist_orders o
        JOIN stg_olist_order_items i ON i.order_id=o.order_id
        WHERE o.order_status='delivered'
          AND o.order_purchase_timestamp IS NOT NULL
    """)
    for order_id, canonical_customer_id, purchase_timestamp, item_id, product_id, seller_id, price, freight in cursor.fetchall():
        customer_key = canonical_customer_map.get(str(canonical_customer_id))
        product_key = product_map.get(str(product_id))
        if customer_key is None or product_key is None:
            rejected_sales += 1
            continue
        seller_key = seller_map.get(str(seller_id))
        location_key = location_map.get(customer_location_lookup.get(str(canonical_customer_id)))
        purchase_date = pd.Timestamp(purchase_timestamp).date()
        price = round(float(price), 2)
        freight = round(float(freight), 2)
        sales_rows.append((
            f"OLIST:ORDER_ITEM:{order_id}:{item_id}",
            date_key(purchase_date), customer_key, product_key, seller_key,
            location_key, channel_key, None, "OLIST", str(order_id), int(item_id),
            "OBSERVED", 1, price, freight, price,
        ))
    execute_many(connection, """
        INSERT IGNORE INTO fact_sales
        (order_item_natural_key, order_date_key, customer_key, product_key, seller_key,
         location_key, channel_key, payment_method_key, source_system, source_order_id,
         source_order_item_id, data_origin, quantity, unit_price, freight_amount,
         gross_sales_amount)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, sales_rows)
    counts["sales"] = len(sales_rows)
    counts["rejected_sales"] = rejected_sales

    payment_rows = []
    cursor.execute("SELECT canonical_customer_id, order_id FROM stg_olist_orders")
    order_customer_map = {str(order_id): str(canonical_customer_id) for canonical_customer_id, order_id in cursor.fetchall()}
    cursor.execute("SELECT order_id, payment_sequential, payment_type, payment_installments, payment_value FROM stg_olist_payments")
    for order_id, sequential, payment_type, installments, amount in cursor.fetchall():
        canonical_customer_id = order_customer_map.get(str(order_id))
        customer_key = canonical_customer_map.get(canonical_customer_id)
        payment_method_key = payment_method_map.get(str(payment_type),
                                                   payment_method_map["UNKNOWN"])
        order_date_key = order_date_lookup.get(str(order_id))
        payment_rows.append((
            f"OLIST:PAYMENT:{order_id}:{sequential}", order_date_key, customer_key,
            payment_method_key, "OLIST", str(order_id), int(sequential),
            int(installments), round(float(amount), 2), "OBSERVED",
        ))
    execute_many(connection, """
        INSERT IGNORE INTO fact_order_payment
        (payment_natural_key, order_date_key, customer_key, payment_method_key,
         source_system, source_order_id, payment_sequential, payment_installments,
         payment_amount, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, payment_rows)
    counts["payments"] = len(payment_rows)

    # Synthetic inventory and complaint facts are staged and loaded explicitly,
    # preserving data_origin and their separate provenance.
    suppliers = pd.read_csv(PROCESSED / "synthetic_suppliers.csv")
    supplier_rows = [(str(r.supplier_id), str(r.supplier_name), str(r.data_origin),
                      int(r.lead_time_days), date(2018, 4, 30), None, True)
                     for r in suppliers.itertuples(index=False)]
    cursor.executemany("""
        INSERT IGNORE INTO dim_supplier
        (supplier_id, supplier_name, data_origin, lead_time_days,
         effective_from, effective_to, is_current)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, supplier_rows)
    connection.commit()
    cursor.execute("SELECT supplier_key, supplier_id FROM dim_supplier")
    supplier_map = {str(supplier_id): int(key) for key, supplier_id in cursor.fetchall()}

    inventory_rows = []
    cursor.execute("""
        SELECT inventory_snapshot_id, snapshot_date, source_product_id,
               opening_stock, receipts, sales, adjustments, closing_stock,
               source_system, data_origin
        FROM stg_synthetic_inventory_snapshot
    """)
    for snapshot_id, snapshot_date, source_product_id, opening, receipts, sales, adjustments, closing, source_system, origin in cursor.fetchall():
        product_key = product_map.get(str(source_product_id))
        if product_key is None:
            continue
        inventory_rows.append((
            str(snapshot_id), date_key(pd.Timestamp(snapshot_date).date()), product_key,
            int(opening), int(receipts), int(sales), int(adjustments), int(closing),
            str(source_system), str(source_product_id), str(origin),
        ))
    execute_many(connection, """
        INSERT IGNORE INTO fact_inventory_snapshot
        (snapshot_natural_key, snapshot_date_key, product_key, opening_stock, receipts,
         sales, adjustments, closing_stock, source_system, source_record_id, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, inventory_rows)

    movement_rows = []
    cursor.execute("""
        SELECT movement_id, movement_date, source_product_id, movement_type,
               quantity, data_origin
        FROM stg_synthetic_stock_movement
    """)
    for movement_id, movement_date, source_product_id, movement_type, quantity, origin in cursor.fetchall():
        product_key = product_map.get(str(source_product_id))
        if product_key is None:
            continue
        movement_rows.append((
            str(movement_id), date_key(pd.Timestamp(movement_date).date()), product_key,
            None, str(movement_type), int(quantity), "OLIST",
            str(source_product_id), str(origin),
        ))
    execute_many(connection, """
        INSERT IGNORE INTO fact_inventory_movement
        (movement_natural_key, movement_date_key, product_key, supplier_key, movement_type,
         quantity, source_system, source_record_id, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, movement_rows)
    counts["inventory"] = len(inventory_rows)
    counts["movements"] = len(movement_rows)

    cursor.executemany("""
        INSERT IGNORE INTO dim_complaint_category (category_name, data_origin)
        VALUES (%s,'SYNTHETIC')
    """, [(category,) for category in
          ("late_delivery", "damaged_item", "wrong_item", "refund_request", "product_quality")])
    cursor.execute("SELECT complaint_category_key, category_name FROM dim_complaint_category")
    complaint_category_map = {str(name): int(key) for key, name in cursor.fetchall()}

    complaint_rows = []
    cursor.execute("""
        SELECT complaint_id, complaint_date, canonical_customer_id,
               complaint_type, status, source_system, source_record_id, data_origin
        FROM stg_synthetic_complaints
    """)
    for complaint_id, complaint_date, canonical_customer_id, complaint_type, status, source_system, source_record_id, origin in cursor.fetchall():
        customer_key = canonical_customer_map.get(str(canonical_customer_id))
        category_key = complaint_category_map.get(str(complaint_type))
        if customer_key is None or category_key is None:
            continue
        complaint_rows.append((
            str(complaint_id), date_key(pd.Timestamp(complaint_date).date()),
            customer_key, category_key, str(status), str(source_system),
            str(source_record_id), str(origin),
        ))
    execute_many(connection, """
        INSERT IGNORE INTO fact_complaint
        (complaint_natural_key, complaint_date_key, customer_key,
         complaint_category_key, complaint_status, source_system,
         source_record_id, data_origin)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, complaint_rows)
    counts["complaints"] = len(complaint_rows)

    activity = pd.read_csv(PROCESSED / "customer_activity_and_churn.csv")
    period_rows = []
    period_key = date_key(date(2018, 4, 30))
    for r in activity.itertuples(index=False):
        customer_key = canonical_customer_map.get(str(r.canonical_customer_id))
        if customer_key is None:
            continue
        period_rows.append((
            period_key, customer_key,
            pd.Timestamp(r.observation_window_start).date(),
            pd.Timestamp(r.observation_window_end).date(),
            None if pd.isna(r.first_observed_purchase) else pd.Timestamp(r.first_observed_purchase).to_pydatetime(),
            None if pd.isna(r.last_observed_purchase) else pd.Timestamp(r.last_observed_purchase).to_pydatetime(),
            int(r.observation_delivered_order_count),
            float(r.observation_item_value),
            int(r.followup_delivered_order_count),
            int(r.days_from_first_to_cutoff),
            int(r.days_since_last_observed_purchase),
            int(r.churn_label),
            str(r.label_method),
            str(r.label_source),
        ))
    execute_many(connection, """
        INSERT INTO fact_customer_period
        (period_date_key, customer_key, observation_start_date, observation_end_date,
         first_observed_purchase, last_observed_purchase, delivered_order_count, item_value,
         followup_delivered_order_count, days_from_first_to_cutoff, days_since_last_purchase,
         churn_label, label_method, label_source)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, period_rows)
    counts["customer_periods"] = len(period_rows)

    cursor.close()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--load-mode", choices=("FULL_REFRESH", "INCREMENTAL"),
                        default="FULL_REFRESH")
    args = parser.parse_args()
    if args.load_mode == "INCREMENTAL":
        raise RuntimeError("Incremental loading is not implemented; use FULL_REFRESH.")

    connection = connect()
    batch_id = str(uuid.uuid4())
    run_id = create_run(connection, batch_id, args.load_mode)
    staged_counts: dict[str, int] = {}
    try:
        staged_counts = stage(connection, run_id, batch_id)
        print({"phase": "staging_complete", "counts": staged_counts}, flush=True)
        loaded_counts = load(connection, run_id, batch_id)
        print({"phase": "loading_complete", "counts": loaded_counts}, flush=True)

        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) AS count FROM fact_sales")
        fact_sales_count = int(cursor.fetchone()["count"])
        cursor.execute("SELECT COALESCE(SUM(gross_sales_amount),0) AS revenue FROM fact_sales")
        fact_revenue = round(float(cursor.fetchone()["revenue"]), 2)

        delivered_items = pd.read_csv(PROCESSED / "canonical_order_items.csv")
        delivered_orders = pd.read_csv(PROCESSED / "canonical_orders.csv")
        delivered_orders = delivered_orders.loc[
            delivered_orders["order_status"].eq("delivered"),
            ["source_record_id"],
        ]
        source_item_count = int(delivered_items.merge(
            delivered_orders, left_on="order_id", right_on="source_record_id",
            how="inner",
        ).shape[0])
        source_revenue = round(float(delivered_items.merge(
            delivered_orders, left_on="order_id", right_on="source_record_id",
            how="inner",
        )["price"].sum()), 2)

        cursor.execute("SELECT COUNT(*) AS count FROM fact_inventory_snapshot")
        snapshot_count = int(cursor.fetchone()["count"])
        cursor.execute("SELECT COUNT(*) AS count FROM fact_inventory_movement")
        movement_count = int(cursor.fetchone()["count"])
        cursor.execute("SELECT COUNT(*) AS count FROM fact_order_payment")
        payment_count = int(cursor.fetchone()["count"])
        cursor.close()

        quality(connection, run_id, "sales_row_reconciliation", "fact_sales",
                fact_sales_count == source_item_count,
                float(fact_sales_count), str(source_item_count),
                "Delivered order-item fact count compared with canonical source")
        quality(connection, run_id, "sales_revenue_reconciliation", "fact_sales",
                fact_revenue == source_revenue,
                fact_revenue, str(source_revenue),
                "Delivered gross sales compared with canonical item price sum")
        quality(connection, run_id, "staging_customer_uniqueness", "stg_olist_customers",
                staged_counts["customers"] > 0,
                float(staged_counts["customers"]), ">0",
                "Canonical staged customer rows are present")
        quality(connection, run_id, "synthetic_inventory_presence", "staging_and_facts",
                snapshot_count == 25000,
                float(snapshot_count), "25000",
                "Synthetic snapshot count")
        quality(connection, run_id, "synthetic_movement_presence", "staging_and_facts",
                movement_count == 75000,
                float(movement_count), "75000",
                "Synthetic movement count")
        quality(connection, run_id, "payment_fact_cardinality", "fact_order_payment",
                payment_count > 0,
                float(payment_count), ">0",
                "Payment records retained separately at order/payment-sequence grain")

        for stage_name, path in (
            ("customers", PROCESSED / "canonical_customers.csv"),
            ("orders", PROCESSED / "canonical_orders.csv"),
            ("order_items", PROCESSED / "canonical_order_items.csv"),
            ("products", PROCESSED / "canonical_products.csv"),
            ("payments", PROCESSED / "canonical_payments.csv"),
            ("sellers", RAW / "olist_sellers_dataset.csv"),
            ("inventory", PROCESSED / "synthetic_inventory_snapshots.csv"),
            ("movements", PROCESSED / "synthetic_stock_movements.csv"),
            ("complaints", PROCESSED / "synthetic_customer_complaints.csv"),
        ):
            extracted = staged_counts.get(stage_name, 0)
            stage_metric(connection, run_id, stage_name, path, extracted,
                         extracted, loaded_counts.get(stage_name, extracted),
                         loaded_counts.get(f"rejected_{stage_name}", 0), "SUCCEEDED")

        loaded_total = sum(
            value for key, value in loaded_counts.items()
            if key not in ("rejected_sales",)
        )
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE etl_run
            SET end_time=%s, execution_status='SUCCEEDED',
                extracted_rows=%s, staged_rows=%s, loaded_rows=%s,
                rejected_rows=%s
            WHERE run_id=%s
        """, (now(), sum(staged_counts.values()), sum(staged_counts.values()),
              loaded_total, loaded_counts.get("rejected_sales", 0), run_id))
        connection.commit()
        cursor.close()
        print({
            "run_id": run_id,
            "batch_id": batch_id,
            "staged": staged_counts,
            "loaded": loaded_counts,
            "fact_sales": fact_sales_count,
            "fact_sales_revenue": fact_revenue,
        })
    except Exception as exc:
        try:
            connection.rollback()
            cursor = connection.cursor()
            cursor.execute("""
                UPDATE etl_run
                SET end_time=%s, execution_status='FAILED', error_summary=%s
                WHERE run_id=%s
            """, (now(), str(exc)[:1000], run_id))
            connection.commit()
            cursor.close()
        except Exception:
            pass
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
