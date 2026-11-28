# Phase 3 Table Relationships and Data Dictionary

## Relationships

- `fact_sales.order_date_key` → `dim_date.date_key`
- `fact_sales.customer_key` → `dim_customer.customer_key`
- `fact_sales.product_key` → `dim_product.product_key`
- `fact_sales.seller_key` → `dim_seller.seller_key`
- `fact_sales.location_key` → `dim_location.location_key`
- `fact_sales.channel_key` → `dim_sales_channel.channel_key`
- `fact_sales.payment_method_key` → `dim_payment_method.payment_method_key`
- `fact_inventory_movement.product_key` → `dim_product.product_key`
- `fact_inventory_snapshot.product_key` → `dim_product.product_key`
- `fact_complaint.customer_key` → `dim_customer.customer_key`
- `fact_complaint.complaint_category_key` → `dim_complaint_category.complaint_category_key`
- `fact_customer_period.customer_key` → `dim_customer.customer_key`
- Prediction facts reference prediction date, customer/product/supplier/location dimensions as applicable.

## Column validation summary

| Proposed warehouse concept | Actual source or Phase 2 field | Status |
|---|---|---|
| Customer natural key | Olist `customer_unique_id` | Verified; order-specific `customer_id` also retained |
| Order natural key | Olist `order_id` | Verified |
| Order item natural key | Olist `order_id`, `order_item_id` | Verified |
| Product natural key | Olist `product_id` | Verified |
| Seller natural key | Olist `seller_id` | Verified |
| Payment method | Olist `payment_type` | Verified |
| Sales line amount | Olist `price` | Verified; quantity line is derived as 1 |
| Freight amount | Olist `freight_value` | Verified; excluded from gross sales |
| Delivered status | Olist `order_status` | Verified |
| Purchase date | Olist `order_purchase_timestamp` | Verified |
| Inventory snapshot fields | Phase 2 `opening_stock`, `receipts`, `sales`, `adjustments`, `closing_stock` | Verified and synthetic |
| Inventory movement fields | Phase 2 `movement_type`, `quantity`, `movement_date` | Verified and synthetic |
| Supplier/lead time | Phase 2 supplier and lead-time files | Verified and synthetic |
| Complaint fields | Phase 2 complaint ID, date, customer, category and status | Verified and synthetic |
| Churn label fields | Phase 2 customer activity/churn file | Verified and derived |
| Sales channel | No Olist source field | Unsupported; UNKNOWN_NOT_CAPTURED only |
| Returns | No Olist source or Phase 2 return observations | Empty fact-ready table |
| Store | Olist `seller_id` is modeled as dim_seller; no retail store dimension exists | Verified as marketplace seller, not invented as store |

## Key warehouse data types

- Surrogate keys: `BIGINT UNSIGNED AUTO_INCREMENT`
- Date key: `INTEGER UNSIGNED` using `YYYYMMDD`
- Monetary values: `DECIMAL(12,2)` or `DECIMAL(14,2)`
- Probabilities: `DECIMAL(7,6)` constrained to 0–1
- Service level: `DECIMAL(5,4)` constrained to 0–1
- Forecast quantities: `DECIMAL(14,4)`
- Timestamps: `DATETIME(3)`
- Calendar dates: `DATE`
- Natural source identifiers: `VARCHAR(32–96)`

## Data provenance rules

- `OBSERVED`: Olist public facts loaded without synthetic alteration.
- `DERIVED`: non-persisted or repeat-customer aggregates may be marked in period tables as derived at load time.
- `DERIVED_SYNTHETIC`: recommendations combining forecasts and synthetic inventory data.
- `SYNTHETIC`: synthetic inventory, suppliers, movements or complaints.

No Olist and UCI identifiers are used together. The Phase 3 DDL contains no UCI field or join.
