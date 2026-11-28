# Phase 2 Data Generation Report

## Method

The generation is reproducible with fixed NumPy seed `20260228`. The script reads only the Phase 1 Olist public-source CSV files and writes processed artifacts under `data/processed`.

## Churn methodology

- Eligible customer history: delivered Olist orders
- Cutoff: 2018-04-30
- Observation window: 2017-04-30 through 2018-04-29
- Future inactivity window: 2018-04-30 through 2018-07-29
- Eligibility: at least one delivered order in the observation window
- Label 1: no delivered purchase in the future window
- Label 0: at least one delivered purchase in the future window
- Source purchase history is sufficient because the latest delivered purchase is later than the follow-up end.

Verified result: 61,543 eligible customers; 404 label 0 and 61,139 label 1.

## Inventory methodology

- 1,000 valid products selected from the observed Olist order-item frequency ranking
- 25 weekly snapshots: 2018-04-30 through 2018-10-15
- 100 synthetic suppliers
- Supplier lead times: 3–30 synthetic days
- 75,000 synthetic stock-movement records
- Each snapshot applies:

```text
closing_stock = opening_stock + receipts - sales - adjustments
```

Opening stock and movement quantities are synthetic. They are not claims about actual Olist inventory.

## Complaint methodology

- 1,500 synthetic complaint records
- Customer links use valid Olist `customer_unique_id` values only
- Dates: 2018-05-01 through 2018-10-17
- Complaint types and statuses are synthetic
- Records do not imply that a real Olist customer filed the complaint

## Returns methodology

No Olist return table or source return field was found. The canonical returns table therefore has headers but zero observed or synthetic rows. No canceled orders were falsely converted into returns.

## Observed versus synthetic fields

- `data_origin=OBSERVED`: canonical public-source fields
- `data_origin=DERIVED`: customer activity and churn labels derived from observed order history
- `data_origin=SYNTHETIC`: inventory, movements, suppliers, lead times and complaints

## Assumptions and limitations

- Olist geolocation is not used to create synthetic locations.
- Product demand is not inferred from synthetic inventory sales; inventory movements are independent synthetic scenarios.
- Delivery status is the only source-status rule used for churn.
- Follow-up inactivity is not a verified real-world reason for churn; it is a modeling label definition.
- UCI and Olist source identifiers remain separate namespaces.
- The dataset is for non-commercial educational use under the Olist CC BY-NC-SA 4.0 license.
