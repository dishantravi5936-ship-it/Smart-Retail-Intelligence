# Data Quality Report

## UCI Online Retail II

### Verified facts

- 1,067,371 combined rows: 525,461 in the 2009–2010 sheet and 541,910 in 2010–2011.
- Date range: 2009-12-01 07:45:00 to 2011-12-09 12:50:00.
- 53,628 unique invoices; 5,942 unique customer IDs; 5,305 stock codes; 43 countries.
- 19,494 invoice lines start with a cancellation indicator.
- 22,950 negative-quantity lines and no zero quantity lines.
- 5 negative-price lines and 6,202 zero-price lines.
- 243,007 lines have no customer ID.
- 4,382 lines have no description.
- 34,335 exact duplicate rows exist across the combined two-sheet dataset.
- Sum of quantity × price for positive quantity and positive price lines: £20,972,968.14. This is a source-line calculation, not a confirmed reconciled invoice revenue total.

### Quality decisions

- Negative quantities can represent cancellations or returns, not customer purchases.
- Cancellation invoices and negative quantities should be separated from demand observations using an explicit rule.
- Zero or negative prices are invalid for normal sales and should be excluded or investigated, not silently cleaned.
- Missing Customer ID prevents customer-level analysis for many rows.
- Exact duplicates require validation against source semantics before removal.

## Olist

### Verified facts

- 99,441 orders, 99,441 unique order IDs, 99,441 order-customer IDs and 96,096 repeat-customer IDs.
- 112,650 order items and 32,951 sold products; 32,951 catalog products; 3,095 sellers.
- Purchase date range: 2016-09-04 21:15:19 to 2018-10-17 17:30:18.
- Order statuses: 96,478 delivered, 1,107 shipped, 625 canceled, 609 unavailable, 314 invoiced, 301 processing, 5 created and 2 approved.
- 775 orders have no order-item row.
- 610 products have missing category names.
- 58,247 review comment messages are missing.
- 261,831 exact duplicate geolocation rows exist; geolocation therefore needs aggregation before customer location joins.
- 383 item freight values are zero or less.
- 6 product weight values are missing or non-positive.
- No missing references were found from items to orders, products or sellers; no payments or reviews were found with unknown order IDs.

### Quality decisions

- `customer_id` identifies an order-specific customer relationship; `customer_unique_id` is required for repeat-customer behavior.
- 775 orders without items indicate status/cancellation/unavailable cases or source limitations; demand labels need a documented inclusion rule.
- Missing review text is not proof of negative or positive sentiment.
- Duplicate geolocation rows must be reduced to a zip-prefix-level rule before use.
- Canceled, unavailable and incomplete orders must not be treated as delivered demand without an explicit business rule.

## Missing fields for churn and inventory

Neither dataset provides all fields needed for direct churn or inventory decisions.

- No verified stock-on-hand, safety stock, supplier lead time or reorder policy appears in UCI or Olist.
- No verified complaint table appears in either public source.
- UCI has no stock movement or replenishment observation.
- Olist has no supplier lead-time or inventory balance facts.
- Churn labels are not explicit. Any future label will need a defensible observation window and time cutoff derived from purchase history.
- No stock, complaint or churn observations should be inferred or fabricated.

## Suitable analyses

- **Primary warehouse source:** Olist is more suitable because it provides relational order, customer, item, product, payment, review, seller and delivery facts.
- **Separate analytical source:** UCI is suitable for a second transaction analysis stream with cancellation behavior and historical UK-oriented retail demand, but its customer coverage is less complete.
- **Customer behavior:** Olist is stronger because `customer_unique_id` distinguishes repeat customers.
- **Demand forecasting:** Olist is suitable for order/item time series after status inclusion rules; UCI is suitable for a separate invoice-based time series. Neither has observed inventory data.

## Source separation rule

UCI customer, invoice and stock identifiers must remain in a separate namespace. Olist customer, order and product identifiers must remain in a separate namespace. Do not join or merge entities across datasets without a real integration key.
