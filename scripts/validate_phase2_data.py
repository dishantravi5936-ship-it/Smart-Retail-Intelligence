from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
ARTIFACTS = ROOT / "artifacts"


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def main() -> None:
    customers = load("canonical_customers.csv")
    orders = load("canonical_orders.csv")
    items = load("canonical_order_items.csv")
    products = load("canonical_products.csv")
    payments = load("canonical_payments.csv")
    returns = load("canonical_returns.csv")
    activity = load("customer_activity_and_churn.csv")
    suppliers = load("synthetic_suppliers.csv")
    lead_times = load("synthetic_product_supplier_lead_times.csv")
    inventory = load("synthetic_inventory_snapshots.csv")
    movements = load("synthetic_stock_movements.csv")
    complaints = load("synthetic_customer_complaints.csv")

    inventory["expected_closing"] = (
        inventory["opening_stock"] + inventory["receipts"]
        - inventory["sales"] - inventory["adjustments"]
    )
    inventory_reconciliation_errors = int((inventory["closing_stock"] != inventory["expected_closing"]).sum())

    inventory_sorted = inventory.sort_values(["canonical_product_id", "snapshot_date"])
    continuity_errors = 0
    for _, group in inventory_sorted.groupby("canonical_product_id", sort=False):
        continuity_errors += int((group["opening_stock"].iloc[1:].to_numpy() != group["closing_stock"].iloc[:-1].to_numpy()).sum())

    source_order_ids = set(orders["source_record_id"])
    source_product_ids = set(products["source_record_id"])
    source_customer_ids = set(customers["source_record_id"])

    invalid_order_items = int(items.loc[~items["order_id"].isin(source_order_ids), "canonical_order_item_id"].nunique())
    invalid_inventory_product_ids = int(inventory.loc[~inventory["source_product_id"].isin(source_product_ids), "canonical_product_id"].nunique())
    invalid_lead_product_ids = int(lead_times.loc[~lead_times["source_record_id"].isin(source_product_ids), "canonical_product_id"].nunique())
    invalid_complaints = int(complaints.loc[~complaints["source_record_id"].isin(source_customer_ids), "complaint_id"].nunique())

    invalid_supplier_links = int(lead_times.loc[~lead_times["supplier_id"].isin(set(suppliers["supplier_id"])), "canonical_product_id"].nunique())
    invalid_lead_times = int(((lead_times["lead_time_days"] < 1) | (lead_times["lead_time_days"] > 30)).sum())

    activity_followup = pd.to_datetime(activity["followup_window_end"])
    activity_cutoff = pd.to_datetime(activity["observation_window_end"])
    invalid_activity_dates = int(((activity_followup <= activity_cutoff) | (activity["churn_label"].isin([0, 1]) == False)).sum())

    negative_inventory = int((inventory[["opening_stock", "receipts", "sales", "adjustments", "closing_stock"]] < 0).sum().sum())
    negative_movements = int((movements["quantity"] < 0).sum())
    invalid_movement_types = int((~movements["movement_type"].isin(["RECEIPT", "SALE", "ADJUSTMENT_OUT"])).sum())

    canonical_customer_unique_ids = set(customers["canonical_customer_id"])
    invalid_activity_customer_ids = int((~activity["canonical_customer_id"].isin(canonical_customer_unique_ids)).sum())

    validation = {
        "rows": {
            "canonical_customers": int(len(customers)),
            "canonical_orders": int(len(orders)),
            "canonical_order_items": int(len(items)),
            "canonical_products": int(len(products)),
            "canonical_payments": int(len(payments)),
            "canonical_returns": int(len(returns)),
            "customer_activity_and_churn": int(len(activity)),
            "synthetic_suppliers": int(len(suppliers)),
            "synthetic_product_supplier_links": int(len(lead_times)),
            "synthetic_inventory_snapshots": int(len(inventory)),
            "synthetic_stock_movements": int(len(movements)),
            "synthetic_customer_complaints": int(len(complaints)),
        },
        "identifier_checks": {
            "invalid_order_item_source_order_ids": invalid_order_items,
            "invalid_inventory_source_product_ids": invalid_inventory_product_ids,
            "invalid_lead_time_source_product_ids": invalid_lead_product_ids,
            "invalid_complaint_source_customer_ids": invalid_complaints,
            "invalid_supplier_links": invalid_supplier_links,
            "invalid_activity_customer_ids": invalid_activity_customer_ids,
        },
        "inventory_checks": {
            "snapshot_reconciliation_errors": inventory_reconciliation_errors,
            "snapshot_continuity_errors": continuity_errors,
            "negative_inventory_or_quantity_cells": negative_inventory,
            "negative_stock_movements": negative_movements,
            "invalid_movement_types": invalid_movement_types,
        },
        "supplier_checks": {
            "invalid_lead_time_rows": invalid_lead_times,
        },
        "churn_checks": {
            "eligible_customers": int(len(activity)),
            "label_counts": activity["churn_label"].value_counts().sort_index().to_dict(),
            "invalid_activity_date_or_label_rows": invalid_activity_dates,
        },
        "synthetic_origin_check": {
            "inventory_non_synthetic_rows": int((inventory["data_origin"] != "SYNTHETIC").sum()),
            "movement_non_synthetic_rows": int((movements["data_origin"] != "SYNTHETIC").sum()),
            "supplier_non_synthetic_rows": int((suppliers["data_origin"] != "SYNTHETIC").sum()),
            "lead_time_non_synthetic_rows": int((lead_times["data_origin"] != "SYNTHETIC").sum()),
            "complaint_non_synthetic_rows": int((complaints["data_origin"] != "SYNTHETIC").sum()),
        },
        "cross_source_join_check": {
            "uci_identifier_columns_present_in_outputs": sum(
                1 for frame in [customers, orders, items, products, payments, activity, inventory, complaints]
                if any("uci" in column.lower() for column in frame.columns)
            ),
        },
        "overall_pass": False,
    }

    failures = (
        sum(validation["identifier_checks"].values())
        + sum(validation["inventory_checks"].values())
        + sum(validation["supplier_checks"].values())
        + sum(validation["synthetic_origin_check"].values())
        + validation["cross_source_join_check"]["uci_identifier_columns_present_in_outputs"]
        + validation["churn_checks"]["invalid_activity_date_or_label_rows"]
    )
    validation["overall_pass"] = failures == 0

    output = ARTIFACTS / "phase2_validation.json"
    output.write_text(json.dumps(validation, indent=2), encoding="utf-8")
    print(json.dumps(validation, indent=2))


if __name__ == "__main__":
    main()
