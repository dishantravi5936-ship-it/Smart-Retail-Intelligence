from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "artifacts" / "dataset_metrics.json"


def uci_analysis() -> dict:
    path = RAW / "uci" / "online_retail_II.xlsx"
    frames = []
    sheets = pd.read_excel(path, sheet_name=None)
    for name, df in sheets.items():
        df["Invoice"] = df["Invoice"].astype("string")
        df["StockCode"] = df["StockCode"].astype("string")
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
        frames.append(df)

    df = pd.concat(frames, ignore_index=True)
    valid = df[(df["Quantity"] > 0) & (df["Price"] > 0)].copy()
    valid["line_sales_gbp"] = valid["Quantity"] * valid["Price"]
    cancellation = df["Invoice"].str.startswith("C", na=False)

    return {
        "rows_by_sheet": {name: int(len(frame)) for name, frame in sheets.items()},
        "combined_rows": int(len(df)),
        "date_min": str(df["InvoiceDate"].min()),
        "date_max": str(df["InvoiceDate"].max()),
        "invalid_or_missing_dates": int(df["InvoiceDate"].isna().sum()),
        "unique_invoices": int(df["Invoice"].nunique()),
        "unique_customer_ids": int(df["Customer ID"].nunique()),
        "unique_stock_codes": int(df["StockCode"].nunique()),
        "countries": int(df["Country"].nunique()),
        "cancellation_lines": int(cancellation.sum()),
        "negative_quantity_lines": int((df["Quantity"] < 0).sum()),
        "zero_quantity_lines": int((df["Quantity"] == 0).sum()),
        "negative_price_lines": int((df["Price"] < 0).sum()),
        "zero_price_lines": int((df["Price"] == 0).sum()),
        "missing_customer_id_lines": int(df["Customer ID"].isna().sum()),
        "missing_description_lines": int(df["Description"].isna().sum()),
        "cross_sheet_exact_duplicate_rows": int(df.duplicated().sum()),
        "valid_line_sales_gbp_sum": round(float(valid["line_sales_gbp"].sum()), 2),
    }


def olist_analysis() -> dict:
    olist = RAW / "olist"
    customers = pd.read_csv(olist / "olist_customers_dataset.csv")
    geolocation = pd.read_csv(olist / "olist_geolocation_dataset.csv")
    items = pd.read_csv(olist / "olist_order_items_dataset.csv")
    payments = pd.read_csv(olist / "olist_order_payments_dataset.csv")
    reviews = pd.read_csv(olist / "olist_order_reviews_dataset.csv")
    orders = pd.read_csv(olist / "olist_orders_dataset.csv")
    products = pd.read_csv(olist / "olist_products_dataset.csv")
    sellers = pd.read_csv(olist / "olist_sellers_dataset.csv")

    date_columns = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    parsed = orders[date_columns].apply(pd.to_datetime, errors="coerce")

    item_join = items.merge(orders[["order_id", "customer_id", "order_status", "order_purchase_timestamp"]], on="order_id", how="left", validate="many_to_one")
    item_join = item_join.merge(customers[["customer_id", "customer_unique_id"]], on="customer_id", how="left", validate="many_to_one")

    return {
        "customer_rows": int(len(customers)),
        "unique_customer_ids": int(customers["customer_id"].nunique()),
        "unique_customer_unique_ids": int(customers["customer_unique_id"].nunique()),
        "order_rows": int(len(orders)),
        "unique_orders": int(orders["order_id"].nunique()),
        "item_rows": int(len(items)),
        "unique_products_sold": int(items["product_id"].nunique()),
        "unique_sellers": int(items["seller_id"].nunique()),
        "product_catalog_rows": int(len(products)),
        "seller_rows": int(len(sellers)),
        "review_rows": int(len(reviews)),
        "payment_rows": int(len(payments)),
        "purchase_date_min": str(parsed["order_purchase_timestamp"].min()),
        "purchase_date_max": str(parsed["order_purchase_timestamp"].max()),
        "invalid_or_missing_purchase_dates": int(parsed["order_purchase_timestamp"].isna().sum()),
        "order_status_counts": orders["order_status"].value_counts(dropna=False).astype(int).to_dict(),
        "missing_customer_reference_rows": int(item_join["customer_unique_id"].isna().sum()),
        "orders_without_items": int(orders.loc[~orders["order_id"].isin(items["order_id"]), "order_id"].nunique()),
        "items_without_orders": int(items.loc[~items["order_id"].isin(orders["order_id"]), "order_id"].nunique()),
        "items_without_products": int(items.loc[~items["product_id"].isin(products["product_id"]), "product_id"].nunique()),
        "items_without_sellers": int(items.loc[~items["seller_id"].isin(sellers["seller_id"]), "seller_id"].nunique()),
        "payments_without_orders": int(payments.loc[~payments["order_id"].isin(orders["order_id"]), "order_id"].nunique()),
        "reviews_without_orders": int(reviews.loc[~reviews["order_id"].isin(orders["order_id"]), "order_id"].nunique()),
        "missing_product_category_rows": int(products["product_category_name"].isna().sum()),
        "missing_review_comments": int(reviews["review_comment_message"].isna().sum()),
        "geolocation_duplicate_rows": int(geolocation.duplicated().sum()),
        "product_negative_or_zero_weight_rows": int(((products["product_weight_g"] <= 0) | products["product_weight_g"].isna()).sum()),
        "item_negative_or_zero_price_rows": int((items["price"] <= 0).sum()),
        "item_negative_or_zero_freight_rows": int((items["freight_value"] <= 0).sum()),
    }


def main() -> None:
    metrics = {"uci": uci_analysis(), "olist": olist_analysis()}
    OUTPUT.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
