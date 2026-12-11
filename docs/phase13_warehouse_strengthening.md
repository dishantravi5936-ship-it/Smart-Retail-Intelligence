# Phase 13 — Warehouse and ETL Architecture Strengthening

## Scope

Phase 13 strengthens the existing Olist dimensional warehouse. It does not retrain models or
modify prediction artifacts. Implementation is tested against an isolated MariaDB copy on port
33317; the primary warehouse on port 33316 was not migrated.

## Implemented architecture

The executable flow is:

```text
Olist and synthetic canonical CSVs
  -> extraction and checksum calculation
  -> staging tables
  -> staging validation
  -> dimensions
  -> facts
  -> reconciliation
  -> ETL and data-quality metadata
```

The command is `python -m scripts.phase13_warehouse_etl --load-mode FULL_REFRESH`.

## Source-to-target mapping

| Source | Staging | Warehouse target | Grain and origin |
|---|---|---|---|
| canonical_customers.csv | stg_olist_customers | dim_customer | One repeat-customer record; OBSERVED source-derived |
| canonical_orders.csv | stg_olist_orders | dim_customer and fact_customer_period | One order; OBSERVED |
| canonical_order_items.csv | stg_olist_order_items | fact_sales | One delivered order item; OBSERVED |
| canonical_products.csv | stg_olist_products | dim_product | One Olist product; OBSERVED |
| canonical_payments.csv | stg_olist_payments | fact_order_payment | One order/payment-sequence row; OBSERVED |
| olist_sellers_dataset.csv | stg_olist_sellers | dim_seller | One seller; OBSERVED |
| customer and seller geography | stg_olist_locations | dim_location | Separate CUSTOMER and SELLER roles; OBSERVED |
| synthetic_suppliers.csv | existing synthetic CSV ingestion | dim_supplier | One synthetic supplier; SYNTHETIC |
| synthetic_inventory_snapshots.csv | stg_synthetic_inventory_snapshot | fact_inventory_snapshot | Product/snapshot date; SYNTHETIC |
| synthetic_stock_movements.csv | stg_synthetic_stock_movement | fact_inventory_movement | Movement line; SYNTHETIC |
| synthetic_customer_complaints.csv | stg_synthetic_complaints | fact_complaint | One synthetic complaint; SYNTHETIC |

UCI is not joined or namespaced with Olist entities.

## Relationship decisions

`fact_sales` retains its existing grain of one delivered Olist order item.

- `seller_key` now maps the item seller to `dim_seller`.
- `location_key` maps the customer geography to `dim_location` with role `CUSTOMER`.
- Seller geography is preserved in `dim_seller` and is also representable in `dim_location` with role `SELLER`.
- Customer geography and seller geography are not merged.
- An explicit `N/A` location is available for missing information.
- `fact_order_payment` preserves payment sequence cardinality independently of `fact_sales`.
- Payment rows never join directly to order items, preventing revenue duplication.

## Metadata

`etl_run` records pipeline runs and aggregate counts.

`etl_stage_metric` records source file, checksum, stage, counts and status.

`etl_rejected_record` is available for invalid natural-key or relationship rejects.

`data_quality_result` records reconciliation and presence checks.

`model_run_metadata` provides a future model lineage link; this phase does not create model runs.

## Loading behavior

Only `FULL_REFRESH` is implemented and tested.

Incremental loading is not implemented. The command rejects `--load-mode INCREMENTAL`.

The fact refresh deletes only event facts owned by the pipeline, inserts by natural keys and uses
`INSERT IGNORE` where the schema provides duplicate protection. Dimension loading uses `INSERT IGNORE`
for idempotent members. This is safe only against a correctly isolated target.

## Staging retention

Staging is transient and rebuilt by each full refresh. It has batch ID, source file identity,
ingestion timestamp and SHA-256 source checksum fields. Staging rows may be retained for forensics
until the next approved full refresh.

## Verification

The isolated copy passed two unchanged full-refresh executions.

Observed reconciliation:

- 96,096 staged customers.
- 99,441 staged orders.
- 112,650 staged order items.
- 32,951 staged products.
- 103,886 staged payments and separate payment facts.
- 3,095 staged sellers.
- 17,318 distinct staged/customer/seller locations.
- 110,197 sales facts.
- BRL 13,221,498.11 sales revenue.
- 25,000 synthetic inventory snapshots.
- 75,000 synthetic stock movements.
- 1,500 synthetic complaints.
- 61,543 customer-period rows.

Both full-refresh reruns preserved the same fact counts and revenue.
