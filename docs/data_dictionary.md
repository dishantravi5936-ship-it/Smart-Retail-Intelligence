# Data Dictionary and Source-to-Target Mapping

## UCI Online Retail II

| Source field | Observed type | Meaning | Proposed target field | Proposed target type | Notes |
|---|---|---|---|---|---|
| Invoice | string | Invoice identifier; begins with `C` for cancellations | `source_transaction_id` | VARCHAR | Preserve exact source value |
| StockCode | string | Product/item code | `source_product_id` | VARCHAR | Not interchangeable with Olist product IDs |
| Description | string | Product description | `product_description` | VARCHAR/TEXT | 4,382 missing lines |
| Quantity | integer | Units per invoice line | `quantity` | INTEGER | 22,950 negative and no zero observed; negative values indicate returns/cancellations |
| InvoiceDate | datetime | Transaction timestamp | `transaction_timestamp` | DATETIME | Parse as source timezone-less timestamp |
| Price | float | Unit price in GBP | `unit_price_gbp` | DECIMAL | 5 negative and 6,202 zero-price lines; investigate before sales measures |
| Customer ID | float/identifier | Anonymized source customer | `source_customer_id` | VARCHAR | 243,007 lines missing; not an Olist customer |
| Country | string | Customer country | `country_name` | VARCHAR | 43 countries observed |

## Olist relational source

### customers

| Field | Meaning | Proposed target field | Notes |
|---|---|---|---|
| `customer_id` | Order-specific customer identifier | `source_order_customer_id` | 99,441 unique values |
| `customer_unique_id` | Repeat-customer identifier | `source_customer_id` | 96,096 unique values |
| `customer_zip_code_prefix` | Location prefix | `zip_code_prefix` | Joinable to geolocation with care |
| `customer_city` | Customer city | `customer_city` | Source text |
| `customer_state` | Customer state code | `customer_state` | Source text |

### orders

| Field | Meaning | Proposed target field | Notes |
|---|---|---|---|
| `order_id` | Order identifier | `source_order_id` | Primary key |
| `customer_id` | Order customer foreign key | `source_order_customer_id` | Relates to customers |
| `order_status` | Current/terminal status | `order_status` | Do not infer product demand from canceled/unavailable statuses without rules |
| `order_purchase_timestamp` | Purchase timestamp | `purchase_timestamp` | Earliest: 2016-09-04; latest: 2018-10-17 |
| `order_approved_at` | Payment approval timestamp | `approved_timestamp` | Nullable |
| `order_delivered_carrier_date` | Handoff timestamp | `carrier_delivery_timestamp` | Nullable |
| `order_delivered_customer_date` | Customer receipt timestamp | `customer_delivery_timestamp` | Nullable |
| `order_estimated_delivery_date` | Estimated delivery date | `estimated_delivery_date` | Separate from actual delivery |

### order_items

| Field | Meaning | Proposed target field | Notes |
|---|---|---|---|
| `order_id` | Order foreign key | `source_order_id` | |
| `order_item_id` | Line number | `order_item_number` | One-based sequential item number |
| `product_id` | Sold product | `source_product_id` | Relatable to products; not UCI StockCode |
| `seller_id` | Fulfillment seller | `source_seller_id` | Relatable to sellers |
| `shipping_limit_date` | Seller shipping deadline | `shipping_limit_timestamp` | Do not treat as observed dispatch |
| `price` | Item product price | `item_price` | DECIMAL; no negative/zero observed |
| `freight_value` | Item freight charge | `freight_value` | 383 freight values are zero or negative; retain and classify, do not silently remove |

### payments, reviews, products, sellers, translation

| Table | Source fields | Proposed target concepts |
|---|---|---|
| `olist_order_payments_dataset.csv` | `order_id`, `payment_sequential`, `payment_type`, `payment_installments`, `payment_value` | Order payment fact rows: order key, sequence, method, installments, amount |
| `olist_order_reviews_dataset.csv` | `review_id`, `order_id`, `review_score`, `review_comment_title`, `review_comment_message`, `review_creation_date`, `review_answer_timestamp` | Review fact rows; 58,247 missing comment messages |
| `olist_products_dataset.csv` | `product_id`, category and 8 product attributes | Product dimension; 610 missing categories |
| `olist_sellers_dataset.csv` | `seller_id`, zip prefix, city, state | Seller dimension |
| `product_category_name_translation.csv` | Portuguese category, English category | Category translation lookup |

## Relationships proposed for an analytical source

```text
orders.customer_id -> customers.customer_id
order_items.order_id -> orders.order_id
order_items.product_id -> products.product_id
order_items.seller_id -> sellers.seller_id
payments.order_id -> orders.order_id
reviews.order_id -> orders.order_id
products.product_category_name -> translation.product_category_name
customers.customer_zip_code_prefix -> geolocation.geolocation_zip_code_prefix
```

Geolocation is an attribute lookup for repeated zip prefixes, not a one-to-one customer fact table. Customer behavior should use `customer_unique_id`, but only after a documented repeat-customer label definition is approved.

## Source provenance

Every staged/target source row should retain at least:

- `source_system`
- `source_file`
- `source_row_id` or source natural key
- ingestion timestamp
- original source identifier

UCI and Olist identifiers must remain namespaced and must never be treated as cross-source keys.
