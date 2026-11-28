# Canonical Internal Data Design

## Scope

This design integrates only Olist public source files. UCI identifiers are excluded and are never joined or mapped to Olist identifiers.

## Provenance convention

Every canonical entity includes:

- `source_system`: source namespace, currently `OLIST`
- `source_record_id`: original source key or stable source key combination
- `canonical_*_id`: namespaced internal identifier
- `data_origin`: `OBSERVED` or `SYNTHETIC` where appropriate

## Canonical entities

| Canonical entity | Key | Source entities | Notes |
|---|---|---|---|
| `canonical_customers` | `canonical_customer_id` | `customer_unique_id` | Repeat-customer identity; order-specific `customer_id` values are retained on canonical orders |
| `canonical_orders` | `canonical_order_id` | `olist_orders_dataset.csv` | Linked through `canonical_customer_id` |
| `canonical_order_items` | `canonical_order_item_id` | `olist_order_items_dataset.csv` | Item key combines source order and item number |
| `canonical_products` | `canonical_product_id` | `olist_products_dataset.csv` | Product IDs remain Olist-namespaced |
| `canonical_payments` | `canonical_payment_id` | `olist_order_payments_dataset.csv` | Key combines order and payment sequence |
| `canonical_returns` | `canonical_return_id` | No observed source table | Intentionally empty |
| `customer_activity_and_churn` | `canonical_customer_id` | Delivered Olist order history | Derived, not an original public-source fact |
| `synthetic_inventory_snapshots` | `inventory_snapshot_id` | Valid Olist product IDs | Synthetic stock observations |
| `synthetic_stock_movements` | `movement_id` | Synthetic linked to valid Olist products | Synthetic receipts, sales and adjustments |
| `synthetic_suppliers` | `supplier_id` | Synthetic | Marked `SYNTHETIC` |
| `synthetic_customer_complaints` | `complaint_id` | Synthetic linked to valid Olist customers | Marked `SYNTHETIC` |

## Identifier mapping

- Olist customer: `OLIST:CUSTOMER:<customer_unique_id>`
- Olist order: `OLIST:ORDER:<order_id>`
- Olist order item: `OLIST:ORDER_ITEM:<order_id>:<order_item_id>`
- Olist product: `OLIST:PRODUCT:<product_id>`
- Olist payment: `OLIST:PAYMENT:<order_id>:<payment_sequential>`

Source natural IDs are preserved exactly in `source_record_id`. Synthetic IDs are prefixed `SYNTH-` and synthetic entities remain separated from source entities.

## Explicit exclusions

- UCI `Customer ID` and `StockCode` are not included.
- Olist and UCI identifiers are not compared or joined.
- Olist geolocation data is not converted into synthetic customer records in this phase.
- Reviews are not rewritten as complaints.

## Synthetic assumptions

- Inventory opening stock and all movement quantities are generated, not observed.
- Complaint timestamps and categories are generated within 2018-05-01 through 2018-10-17.
- Supplier IDs and lead times are generated.
- Olist `order_item_id` is a line identifier, not an inventory quantity, and is not used as a stock movement quantity.
