# Phase 7 Validation Report

## Scope

Phase 7 produced 1,000 rule-based synthetic inventory recommendations for the 1,000 products used in the Phase 2 inventory scenario. It also produced one customer-retention recommendation summary.

## Data origin

- Actual sales: Olist delivered order-item facts, one unit per order-item line.
- Synthetic inventory: 25,000 snapshots and 75,000 movements.
- Synthetic suppliers: 100 supplier records and 1,000 product-supplier mappings.
- Churn: 61,543 stored model predictions.
- Demand forecasts: no approved `prediction_demand_forecast` rows exist. The engine explicitly used an 8-week historical-sales proxy for 4-week planning demand.

## Calculation decisions

- On-order quantity: zero because no purchase-order table exists.
- Reserved quantity: zero because no source field exists.
- Inventory position: on-hand + on-order - reserved.
- Safety stock: 95% normal approximation using lead-time variability.
- Reorder point: lead-time demand plus safety stock.
- Order quantity: never negative; minimum and pack size assumed to be 1 until supplier constraints are supplied.
- No purchase orders are created automatically.

## Validation results

- Unit tests: 10 passed.
- Inventory recommendations stored: 1,000.
- Negative recommended quantities: 0.
- Negative inventory positions: 0.
- Synthetic recommendation rows: 1,000.
- Snapshot reconciliation was previously validated at 0 errors.

## Classification summary

- Slow moving: 840
- Overstock: 159
- Healthy: 1
- Low stock: 0
- Stockout risk: 0

These classifications reflect sparse synthetic demand and synthetic stock levels. They are not verified real-world replenishment advice.

## Customer-retention recommendation

- High-risk customers: 12,505
- Medium-risk customers: 47,450
- Low-risk customers: 1,588

The recommended action is to prioritize high-risk outreach and use lower-cost reactivation for medium-risk customers. It does not infer a causal reason for churn.

## Limitations

- No real stockout, actual inventory, outstanding purchase orders or reservations are present.
- No approved demand forecast exists in MySQL.
- The historical-sales proxy can understate true demand after an unobserved stockout.
- No observed stockout events are claimed.
- No observed return facts exist.
- Complaint facts are synthetic and are not product-linked.
- Supplier constraints beyond lead time are unknown.
