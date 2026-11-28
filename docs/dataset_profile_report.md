# Dataset Profile Report

## Recommended source usage

- Use **Olist** as the primary integrated warehouse source.
- Keep **UCI Online Retail II** as a separate analytical source with source provenance.
- Do not merge customer or product entities across sources.

## UCI Online Retail II

- 1,067,371 transaction rows across two Excel sheets.
- 53,628 unique invoices, 5,942 customer IDs and 5,305 stock codes.
- Coverage: 2009-12-01 to 2011-12-09.
- 43 countries.
- 243,007 lines have no customer ID.
- 19,494 cancellation lines and 22,950 negative quantities identified.
- 34,335 exact duplicate rows across the combined sheets.
- Suitable for UK retail demand and cancellation analysis, but weak for repeat-customer behavior and inventory observations.

## Olist Brazilian E-Commerce

- 99,441 orders and 112,650 order-item rows.
- 96,096 repeat-customer IDs versus 99,441 order-specific customer IDs.
- 32,951 products and 3,095 sellers.
- Purchase coverage: 2016-09-04 to 2018-10-17.
- 96,478 delivered orders, but 625 canceled and 609 unavailable orders.
- 775 orders have no item row.
- 610 products have missing category names.
- 58,247 reviews have no comment message.
- Suitable for customer behavior, order demand, delivery and review analysis.

## Inventory and churn limitations

- No source stock balance, stock movement, supplier lead-time or reorder-point fields were found.
- No verified complaint table was found.
- Churn is not labeled; a future label must be derived with a documented observation window and test cutoff.
- Synthetic inventory, complaints or churn observations can be added later only if clearly labeled and never represented as sourced public observations.

## Licensing

- UCI: CC BY 4.0 with DOI attribution.
- Olist Kaggle dataset: CC BY-NC-SA 4.0 with Olist attribution.
