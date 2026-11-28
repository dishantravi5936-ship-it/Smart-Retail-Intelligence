# MySQL Dimensional Warehouse Schema Design

## Scope and grain decisions

The warehouse is divided into:

1. **Staging**: source-shaped tables for Olist, canonical Phase 2 records and synthetic supplemental records.
2. **Dimensional warehouse**: conformed dimensions and source/prediction facts.
3. **Analytics/prediction**: customer-period analysis and model prediction tables.

No ETL or warehouse load has been implemented or executed.

## Fact grains

| Fact | Grain | Source | Double-count prevention |
|---|---|---|---|
| `fact_sales` | One delivered Olist order item line | `canonical_order_items` plus delivered `canonical_orders` | Unique on source system, source order ID and source order-item ID |
| `fact_inventory_movement` | One synthetic stock movement | `synthetic_stock_movements.csv` | Unique movement natural key |
| `fact_inventory_snapshot` | One product on one snapshot date | `synthetic_inventory_snapshots.csv` | Unique product and snapshot date |
| `fact_return` | One return line | Canonical return table | Public Olist return facts do not exist, so table is empty-ready; no canceled orders are mapped to returns |
| `fact_complaint` | One synthetic complaint | `synthetic_customer_complaints.csv` | Unique complaint natural key |
| `fact_customer_period` | One customer and one observation-period cutoff | Derived customer activity | Unique customer and period date |

## Dimension decisions

- `dim_customer`: repeat-customer identity from `customer_unique_id`; Type 2 is defined because location or repeat-customer attributes may change, while source customer identity remains stable.
- `dim_product`: category and physical attributes may change; Type 2 is appropriate and more accurate than overwriting history.
- `dim_location`: customer/seller zip, city and state groups; source values are limited, so no latitude/longitude is inferred.
- `dim_seller`: actual Olist seller identities and locations.
- `dim_supplier`: synthetic supplier and lead time. Type 2 is reasonable only if synthetic supplier records change; otherwise current suppliers can use Type 1.
- `dim_sales_channel`: Olist does not contain a sales channel field. The only row is `UNKNOWN_NOT_CAPTURED`; no marketplace or store channel is invented.
- `dim_payment_method`: actual Olist payment type; separate from sales channel.
- `dim_complaint_category`: only synthetic complaint categories.
- `dim_date`: all date-based joins.

## Date handling

Olist purchase and delivery timestamps remain source facts. Dimensions use calendar date keys. Prediction tables retain separate prediction-date and forecast-date keys.

## Slowly Changing Dimensions

- Customer: SCD Type 2.
- Product: SCD Type 2.
- Location: Type 1 by conformed location key, with role and source keys.
- Seller: Type 1 initially; no approved historical seller attribute requirements exist.
- Supplier: Type 2 due to synthetic lead-time and supplier changes.
- Complaint category: Type 1; categories are controlled values.

## Provenance

Every fact and many dimensions retain:

- `source_system`
- `source_record_id` or source natural key
- `data_origin`
- source-specific natural-key uniqueness

Synthetic records use `SYNTHETIC` or `DERIVED_SYNTHETIC` and must never be presented as observed public data.

## Sales quantity rule

Olist canonical order items do not contain an explicit quantity column. Olist `order_item_id` distinguishes separate item lines, not units. To prevent double counting, `fact_sales.quantity` is set to `1` per delivered order-item line and `gross_sales_amount` is `1 × price`, not freight. Freight is retained separately.

## Sales inclusion rule

Only orders with `order_status = delivered` enter `fact_sales`. Canceled, unavailable, shipped and other statuses are excluded from confirmed sales. An invoice or order status rule must be reviewed before future ETL changes.
