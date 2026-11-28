# Phase 7 Inventory Recommendation Logic

## Data origin

- Actual sales: delivered Olist order-item quantities aggregated to one unit per order item, based on the Phase 3 grain rule.
- Synthetic inventory: opening stock, receipts, sales, adjustments and closing stock from Phase 2 snapshots.
- Synthetic suppliers: supplier IDs and lead times from Phase 2.
- Demand forecasts: no approved Phase 6 MySQL forecast exists yet. Phase 7 therefore uses a clearly labeled historical-sales proxy.

## Calculation formulas

```text
inventory_position = max(0, on_hand + on_order - reserved)
lead_time_demand = average_weekly_sales × lead_time_days / 7
safety_stock = ceil(1.645 × weekly_demand_std × sqrt(lead_time_days / 7))
reorder_point = ceil(lead_time_demand + safety_stock)
order_quantity = max(MOQ, target_stock - inventory_position), rounded to pack size
```

The target stock is the reorder point plus four-week historical demand proxy.

## Unsupported assumptions

- Reserved quantity: 0 because no source field is available.
- Outstanding purchase orders: 0 because no source table is available.
- Minimum order quantity: 1 by documented assumption.
- Pack size: 1 by documented assumption.
- Supplier constraint: only synthetic lead time is available.

## Safety-stock limitation

The service-level formula uses 95% and demand variability. It is not a guarantee of service because the Olist sales signal is observed demand, not necessarily unrestricted true demand.

## Stock classifications

- `STOCKOUT_RISK`: on-hand quantity is zero.
- `LOW_STOCK`: inventory position is below reorder point.
- `OVERSTOCK`: position exceeds 26 weeks of average historical demand.
- `SLOW_MOVING`: average weekly demand is below 0.25 units.
- `HEALTHY`: none of the prior classifications apply.

## Recommendation provenance

Every row is marked `DERIVED_SYNTHETIC`, and every reason code includes:

- synthetic inventory origin
- missing approved forecast
- historical-sales proxy
- unsupported reserved/on-order fields

## Customer retention

Retention recommendations use stored churn probabilities and risk categories. The engine does not infer individual causal reasons. High-risk customers receive outreach priority, while medium-risk customers receive lower-cost reactivation.
