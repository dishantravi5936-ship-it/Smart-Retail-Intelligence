# Dataset Inventory

## Scope

This inventory covers only the UCI Online Retail II and Olist Brazilian E-Commerce datasets selected for Phase 1. No data sources were merged.

## UCI Online Retail II

- Official source: https://archive.ics.uci.edu/dataset/502/online+retail+ii
- Official download: https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip
- Local archive: `data/raw/uci_online_retail_ii.zip`
- Local extracted file: `data/raw/uci/online_retail_II.xlsx`
- License: Creative Commons Attribution 4.0 International (CC BY 4.0)
- DOI: https://doi.org/10.24432/C5CG6D
- Attribution: Chen, D. (2012), *Online Retail II*, UCI Machine Learning Repository.

### Source files

| File | Sheet | Rows | Columns |
|---|---|---:|---|
| `online_retail_II.xlsx` | `Year 2009-2010` | 525,461 | Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country |
| `online_retail_II.xlsx` | `Year 2010-2011` | 541,910 | Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country |

The source contains 1,067,371 rows across both sheets.

## Olist Brazilian E-Commerce

- Kaggle source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- Official Olist repository: https://github.com/olist/work-at-olist-data/tree/master/datasets
- Kaggle dataset license: Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)
- Repository license: MIT for the work-at-olist-data repository; preserve the Kaggle dataset license and Olist attribution for the source data.
- Attribution: Olist, *Brazilian E-Commerce Public Dataset by Olist*.
- Acquisition note: CSV files were obtained once from Olist's official GitHub repository because direct Kaggle API download lacked local authentication.

### Source files

| File | Rows | Primary or key columns |
|---|---:|---|
| `olist_customers_dataset.csv` | 99,441 | `customer_id`, `customer_unique_id` |
| `olist_geolocation_dataset.csv` | 1,000,163 | zip prefix plus latitude/longitude |
| `olist_order_items_dataset.csv` | 112,650 | `order_id`, `order_item_id` |
| `olist_order_payments_dataset.csv` | 103,886 | `order_id`, `payment_sequential` |
| `olist_order_reviews_dataset.csv` | 99,224 | `review_id`, `order_id` |
| `olist_orders_dataset.csv` | 99,441 | `order_id`, `customer_id` |
| `olist_products_dataset.csv` | 32,951 | `product_id` |
| `olist_sellers_dataset.csv` | 3,095 | `seller_id` |
| `product_category_name_translation.csv` | 71 | `product_category_name` |

## License handling

- Retain source and license provenance in dataset records or ingestion metadata.
- UCI content permits sharing/adaptation with attribution under CC BY 4.0.
- Olist Kaggle content is CC BY-NC-SA 4.0: use is for non-commercial learning in this project unless commercial licensing is arranged, and preserve attribution/ShareAlike requirements.
- Do not state or imply that a source's anonymized identifiers correspond across UCI and Olist.
