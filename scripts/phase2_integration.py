from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "olist"
OUT = ROOT / "data" / "processed"
ARTIFACTS = ROOT / "artifacts"
SEED = 20260228
rng = np.random.default_rng(SEED)


def write_csv(df, name: str) -> None:
    df.to_csv(OUT / name, index=False)


def canonical_customer_id(source_customer_unique_id: str) -> str:
    return f"OLIST:CUSTOMER:{source_customer_unique_id}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)

    customers = pd.read_csv(RAW / "olist_customers_dataset.csv")
    orders = pd.read_csv(RAW / "olist_orders_dataset.csv")
    items = pd.read_csv(RAW / "olist_order_items_dataset.csv")
    payments = pd.read_csv(RAW / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(RAW / "olist_order_reviews_dataset.csv")
    products = pd.read_csv(RAW / "olist_products_dataset.csv")

    customer_map = customers[["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"]].drop_duplicates()

    canonical_customers = customer_map.groupby("customer_unique_id", as_index=False).agg(
        customer_zip_code_prefix=("customer_zip_code_prefix", "first"),
        customer_city=("customer_city", "first"),
        customer_state=("customer_state", "first"),
        order_customer_id_count=("customer_id", "nunique"),
    )
    canonical_customers.insert(0, "canonical_customer_id", canonical_customers["customer_unique_id"].map(canonical_customer_id))
    canonical_customers.insert(1, "source_system", "OLIST")
    canonical_customers.insert(2, "source_record_id", canonical_customers["customer_unique_id"])
    canonical_customers.insert(3, "source_customer_id_type", "customer_unique_id")
    canonical_customers = canonical_customers[[
        "canonical_customer_id", "source_system", "source_record_id", "source_customer_id_type",
        "customer_zip_code_prefix", "customer_city", "customer_state", "order_customer_id_count"
    ]]

    canonical_orders = orders.merge(customer_map[["customer_id", "customer_unique_id"]], on="customer_id", how="left", validate="many_to_one")
    canonical_orders["canonical_customer_id"] = canonical_orders["customer_unique_id"].map(canonical_customer_id)
    canonical_orders.insert(0, "canonical_order_id", "OLIST:ORDER:" + canonical_orders["order_id"].astype(str))
    canonical_orders.insert(1, "source_system", "OLIST")
    canonical_orders.insert(2, "source_record_id", canonical_orders["order_id"])
    canonical_orders = canonical_orders[[
        "canonical_order_id", "source_system", "source_record_id", "canonical_customer_id",
        "customer_id", "order_status", "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date", "order_estimated_delivery_date"
    ]]

    canonical_items = items.copy()
    canonical_items.insert(0, "canonical_order_item_id", "OLIST:ORDER_ITEM:" + canonical_items["order_id"].astype(str) + ":" + canonical_items["order_item_id"].astype(str))
    canonical_items.insert(1, "source_system", "OLIST")
    canonical_items.insert(2, "source_record_id", canonical_items["order_id"].astype(str) + ":" + canonical_items["order_item_id"].astype(str))
    canonical_items = canonical_items[[
        "canonical_order_item_id", "source_system", "source_record_id", "order_id", "order_item_id",
        "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"
    ]]

    canonical_products = products.copy()
    canonical_products.insert(0, "canonical_product_id", "OLIST:PRODUCT:" + canonical_products["product_id"].astype(str))
    canonical_products.insert(1, "source_system", "OLIST")
    canonical_products.insert(2, "source_record_id", canonical_products["product_id"])
    canonical_products = canonical_products[[
        "canonical_product_id", "source_system", "source_record_id", "product_id",
        "product_category_name", "product_name_lenght", "product_description_lenght",
        "product_photos_qty", "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"
    ]]

    canonical_payments = payments.copy()
    canonical_payments.insert(0, "canonical_payment_id", "OLIST:PAYMENT:" + canonical_payments["order_id"].astype(str) + ":" + canonical_payments["payment_sequential"].astype(str))
    canonical_payments.insert(1, "source_system", "OLIST")
    canonical_payments.insert(2, "source_record_id", canonical_payments["order_id"].astype(str) + ":" + canonical_payments["payment_sequential"].astype(str))
    canonical_payments = canonical_payments[[
        "canonical_payment_id", "source_system", "source_record_id", "order_id", "payment_sequential",
        "payment_type", "payment_installments", "payment_value"
    ]]

    canonical_returns = pd.DataFrame(columns=[
        "canonical_return_id", "source_system", "source_record_id", "canonical_order_id",
        "canonical_order_item_id", "return_date", "returned_quantity", "return_reason", "source_status"
    ])

    write_csv(canonical_customers, "canonical_customers.csv")
    write_csv(canonical_orders, "canonical_orders.csv")
    write_csv(canonical_items, "canonical_order_items.csv")
    write_csv(canonical_products, "canonical_products.csv")
    write_csv(canonical_payments, "canonical_payments.csv")
    write_csv(canonical_returns, "canonical_returns.csv")

    delivered = canonical_orders[canonical_orders["order_status"] == "delivered"].copy()
    delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"], errors="coerce")

    cutoff = pd.Timestamp("2018-04-30")
    observation_start = cutoff - pd.Timedelta(days=365)
    followup_end = cutoff + pd.Timedelta(days=90)

    observation = delivered[(delivered["order_purchase_timestamp"] >= observation_start) & (delivered["order_purchase_timestamp"] < cutoff)]
    followup = delivered[(delivered["order_purchase_timestamp"] >= cutoff) & (delivered["order_purchase_timestamp"] <= followup_end)]

    eligible_customers = pd.DataFrame({"canonical_customer_id": sorted(observation["canonical_customer_id"].dropna().unique())})

    customer_first_observed = observation.groupby("canonical_customer_id", as_index=False)["order_purchase_timestamp"].min().rename(columns={"order_purchase_timestamp": "first_observed_purchase"})
    customer_last_observed = observation.groupby("canonical_customer_id", as_index=False)["order_purchase_timestamp"].max().rename(columns={"order_purchase_timestamp": "last_observed_purchase"})
    customer_observed_count = observation.groupby("canonical_customer_id", as_index=False)["canonical_order_id"].nunique().rename(columns={"canonical_order_id": "observation_delivered_order_count"})
    customer_observed_spend = observation.merge(canonical_items, left_on="source_record_id", right_on="order_id", how="left", validate="one_to_many")
    customer_observed_spend = customer_observed_spend.groupby("canonical_customer_id", as_index=False)["price"].sum().rename(columns={"price": "observation_item_value"})

    future_counts = followup.groupby("canonical_customer_id", as_index=False)["canonical_order_id"].nunique().rename(columns={"canonical_order_id": "followup_delivered_order_count"})

    activity = eligible_customers.merge(customer_first_observed, on="canonical_customer_id", how="left")
    activity = activity.merge(customer_last_observed, on="canonical_customer_id", how="left")
    activity = activity.merge(customer_observed_count, on="canonical_customer_id", how="left")
    activity = activity.merge(customer_observed_spend, on="canonical_customer_id", how="left")
    activity = activity.merge(future_counts, on="canonical_customer_id", how="left")
    activity["followup_delivered_order_count"] = activity["followup_delivered_order_count"].fillna(0).astype(int)
    activity["observation_item_value"] = activity["observation_item_value"].fillna(0).round(2)
    activity["days_from_first_to_cutoff"] = (cutoff - activity["first_observed_purchase"]).dt.days
    activity["days_since_last_observed_purchase"] = (cutoff - activity["last_observed_purchase"]).dt.days
    activity["churn_label"] = (activity["followup_delivered_order_count"] == 0).astype(int)
    activity["label_method"] = "no_delivered_purchase_in_90_day_future_window"
    activity["observation_window_start"] = observation_start.strftime("%Y-%m-%d")
    activity["observation_window_end"] = (cutoff - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    activity["followup_window_start"] = cutoff.strftime("%Y-%m-%d")
    activity["followup_window_end"] = followup_end.strftime("%Y-%m-%d")
    activity["label_source"] = "derived_observed_order_history"

    write_csv(activity, "customer_activity_and_churn.csv")

    top_products = canonical_items.groupby("product_id", as_index=False).size().sort_values(["size", "product_id"], ascending=[False, True]).head(1000)
    valid_products = canonical_products[canonical_products["product_id"].isin(top_products["product_id"])].copy()

    suppliers = pd.DataFrame({
        "supplier_id": [f"SYNTH-SUP-{i:04d}" for i in range(1, 101)],
        "supplier_name": [f"Synthetic Supplier {i:04d}" for i in range(1, 101)],
        "data_origin": ["SYNTHETIC"] * 100,
    })
    suppliers["lead_time_days"] = rng.integers(3, 31, size=len(suppliers))
    supplier_map = valid_products.assign(_supplier_index=rng.integers(0, len(suppliers), size=len(valid_products)))
    supplier_map = supplier_map.merge(suppliers, left_on="_supplier_index", right_index=True, how="left", validate="many_to_one")

    supplier_link = supplier_map[["canonical_product_id", "source_system", "source_record_id", "supplier_id", "lead_time_days"]].copy()
    supplier_link.insert(2, "data_origin", "SYNTHETIC")
    write_csv(suppliers, "synthetic_suppliers.csv")
    write_csv(supplier_link, "synthetic_product_supplier_lead_times.csv")

    snapshot_dates = pd.date_range("2018-04-30", "2018-10-15", freq="7D")
    inventory_rows = []
    movements = []

    opening_by_product = rng.integers(80, 201, size=len(valid_products))

    for product_index, row in enumerate(valid_products.itertuples(index=False)):
        opening = int(opening_by_product[product_index])
        canonical_product_id = row.canonical_product_id
        source_product_id = row.source_record_id

        for snapshot_number, snapshot_date in enumerate(snapshot_dates, start=1):
            receipts = int(rng.integers(8, 31))
            sales = int(rng.integers(5, 18))
            adjustments = int(rng.integers(0, 6))
            closing = opening + receipts - sales - adjustments

            inventory_rows.append({
                "inventory_snapshot_id": f"SYNTH-INV-{snapshot_number:03d}-{product_index:04d}",
                "snapshot_date": snapshot_date.strftime("%Y-%m-%d"),
                "canonical_product_id": canonical_product_id,
                "source_product_id": source_product_id,
                "source_system": "OLIST",
                "data_origin": "SYNTHETIC",
                "opening_stock": opening,
                "receipts": receipts,
                "sales": sales,
                "adjustments": adjustments,
                "closing_stock": closing,
            })

            movements.append({
                "movement_id": f"SYNTH-MOV-{snapshot_number:03d}-{product_index:04d}-R",
                "movement_date": snapshot_date.strftime("%Y-%m-%d"),
                "canonical_product_id": canonical_product_id,
                "source_product_id": source_product_id,
                "movement_type": "RECEIPT",
                "quantity": receipts,
                "data_origin": "SYNTHETIC",
            })
            movements.append({
                "movement_id": f"SYNTH-MOV-{snapshot_number:03d}-{product_index:04d}-S",
                "movement_date": snapshot_date.strftime("%Y-%m-%d"),
                "canonical_product_id": canonical_product_id,
                "source_product_id": source_product_id,
                "movement_type": "SALE",
                "quantity": sales,
                "data_origin": "SYNTHETIC",
            })
            movements.append({
                "movement_id": f"SYNTH-MOV-{snapshot_number:03d}-{product_index:04d}-A",
                "movement_date": snapshot_date.strftime("%Y-%m-%d"),
                "canonical_product_id": canonical_product_id,
                "source_product_id": source_product_id,
                "movement_type": "ADJUSTMENT_OUT",
                "quantity": adjustments,
                "data_origin": "SYNTHETIC",
            })

            opening = closing

    inventory_snapshots = pd.DataFrame(inventory_rows)
    stock_movements = pd.DataFrame(movements)
    write_csv(inventory_snapshots, "synthetic_inventory_snapshots.csv")
    write_csv(stock_movements, "synthetic_stock_movements.csv")

    valid_unique_customers = canonical_customers["canonical_customer_id"].tolist()
    complaint_customers = rng.choice(valid_unique_customers, size=1500, replace=True)
    complaint_types = np.array(["late_delivery", "damaged_item", "wrong_item", "refund_request", "product_quality"])
    complaint_statuses = np.array(["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"])

    complaint_dates = pd.to_datetime("2018-05-01") + pd.to_timedelta(rng.integers(0, 170, size=1500), unit="D")
    complaints = pd.DataFrame({
        "complaint_id": [f"SYNTH-COMP-{i:05d}" for i in range(1, 1501)],
        "complaint_date": complaint_dates.strftime("%Y-%m-%d"),
        "canonical_customer_id": complaint_customers,
        "source_system": "OLIST",
        "source_record_id": [value.rsplit(":", 1)[-1] for value in complaint_customers],
        "complaint_type": rng.choice(complaint_types, size=1500),
        "status": rng.choice(complaint_statuses, size=1500),
        "data_origin": "SYNTHETIC",
    })
    write_csv(complaints, "synthetic_customer_complaints.csv")

    report = {
        "seed": SEED,
        "primary_source_system": "OLIST",
        "excluded_source": "UCI identifiers were not mapped or joined",
        "synthetic_scopes": {
            "inventory_products": int(len(valid_products)),
            "inventory_snapshots": int(len(inventory_snapshots)),
            "stock_movements": int(len(stock_movements)),
            "suppliers": 100,
            "complaints": 1500,
        },
        "churn_methodology": {
            "cutoff_date": "2018-04-30",
            "observation_window": "2017-04-30 through 2018-04-29",
            "followup_window": "2018-04-30 through 2018-07-29",
            "label_rule": "1 when no delivered purchase occurs in follow-up; 0 otherwise",
            "eligible_customer_count": int(len(activity)),
            "label_counts": activity["churn_label"].value_counts().sort_index().to_dict(),
            "latest_source_purchase": delivered["order_purchase_timestamp"].max().strftime("%Y-%m-%d %H:%M:%S") if len(delivered) else None,
            "sufficient_followup_history": bool((delivered["order_purchase_timestamp"].max() >= followup_end) if len(delivered) else False),
        },
        "return_status": "No observed Olist return table or return field was found; canonical returns table is intentionally empty",
    }
    (ARTIFACTS / "phase2_generation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
