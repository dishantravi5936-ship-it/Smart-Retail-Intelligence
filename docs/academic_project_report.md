# Smart Retail Intelligence
## Academic project report

**Contributors:** Dishant and Sujan

## Abstract

Smart Retail Intelligence is a local retail analytics application that combines a dimensional warehouse, Python data processing, churn classification, four-week sales forecasting, simulated inventory recommendations, and a web dashboard. Olist transactions supply observed sales. Synthetic stock, suppliers, movements, and complaints extend the case study while preserving their provenance. UCI Online Retail II is profiled independently. The verified warehouse serves 110,197 delivered sales lines, 61,543 churn scores, 1,756 forecast values, and 1,000 simulated inventory recommendations.

## 1. Background and problem

Retail transactions describe purchases and products. An analyst also needs repeatable answers about revenue, customer inactivity, future sales, and stock position. Source CSVs require repeated joins and transformations, and the public transaction data has incomplete return, stock, and supplier coverage. The baseline for this project is manual analysis of separate files. The proposed system transforms those files into consistently keyed tables and serves analysis through a single interface.

### Objectives and scope

- Track delivered revenue, order counts, customer counts, product counts, and monthly trends.
- Estimate 90-day inactivity and evaluate a four-week regression forecast for eligible products.
- Simulate stock alerts and reorder decisions using explicitly synthetic inputs.
- Provide an auditable local workflow with reproducible model evaluation. Enterprise authentication, live stock feeds, and automatic purchases are outside this academic implementation.

### Requirements

Functional requirements cover source ingestion, source-key validation, relational loading, saved models, prediction persistence, read-only endpoints, and six dashboard sections. Non-functional requirements include data provenance, configuration through environment variables, reproducible splits, parameterized SQL filters, responsive layout, and clear states for missing or unavailable results.

## 2. Architecture

```mermaid
flowchart LR
  O[Olist observed CSVs] --> P[Python integration and validation]
  U[UCI Online Retail II] --> Q[Separate profiling]
  S[Seeded synthetic records] --> P
  P --> C[Canonical and synthetic CSVs]
  C --> E[Fresh warehouse loader]
  E --> W[(MariaDB warehouse)]
  W --> M[Churn and demand models]
  W --> I[Inventory rules]
  M --> R[(Prediction tables)]
  I --> R
  M --> A[Saved model and evaluation files]
  W --> F[FastAPI]
  R --> F
  A --> F
  F --> D[HTML, CSS, JS and Chart.js dashboard]
```

### Warehouse and star schema

A **fact** records an event or measurement. A **dimension** describes an entity used to group or filter those measurements. **Grain** is the meaning of one row. In this schema one sales fact is one delivered Olist order item. A **star schema** connects facts to surrounding dimensions. **OLAP** uses those joins to summarize the same measures by business attributes, such as month and category.

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_SALES : sale_date
  DIM_CUSTOMER ||--o{ FACT_SALES : purchaser
  DIM_PRODUCT ||--o{ FACT_SALES : sold_product
  DIM_SALES_CHANNEL ||--o{ FACT_SALES : channel
  DIM_DATE ||--o{ FACT_INVENTORY_SNAPSHOT : snapshot_date
  DIM_PRODUCT ||--o{ FACT_INVENTORY_SNAPSHOT : stocked_product
  DIM_CUSTOMER ||--o{ FACT_CUSTOMER_PERIOD : observation
  DIM_CUSTOMER ||--o{ PREDICTION_CHURN_SCORE : scoring
  DIM_PRODUCT ||--o{ PREDICTION_DEMAND_FORECAST : forecast_product
  DIM_DATE ||--o{ PREDICTION_DEMAND_FORECAST : forecast_week_end
  DIM_PRODUCT ||--o{ PREDICTION_INVENTORY_RECOMMENDATION : planning_product
  DIM_SUPPLIER ||--o{ PREDICTION_INVENTORY_RECOMMENDATION : supplier
```

Sales grain is enforced by source, order and order-item uniqueness. Snapshot grain is product and date. A customer-period row stores one observation/follow-up window; current churn scores represent one customer per evaluated scoring run. Demand rows represent one product and weekly horizon date per published model version in this run. Several dimensions have version-capable warehouse keys; the current historical load is a snapshot. Seller, payment and location dimensions are available in the schema but the project does not populate those relationships across every sales row. See [warehouse dictionary](phase3/table_relationships_and_data_dictionary.md) for the full model.

## 3. Datasets and ETL

Olist supplies orders, items, customers, products, payments, and reviews for analysis. The loaded date range is September 2016 through August 2018. UCI is a separate profiling source because neither source provides a verified cross-dataset customer or product key. The phase 2 generator uses seed 20260228 for synthetic records; these support simulation and are marked at source and warehouse layers. The return output is empty because the integrated dataset offers no observed returns table.

**Extract, transform, load (ETL)** means reading source records, shaping and validating them, then inserting the result into a destination. The Python integration reads Olist, resolves canonical IDs within the dataset, standardizes types, builds activity and inactivity fields, and creates synthetic operational records. Validators check references, stock movements, continuity, provenance, and expected warehouse columns. The fresh-build command applies schema SQL and runs churn-source, sales, and inventory loaders in dependency order. The loaders consume processed CSVs directly; staging DDL is present for schema organization. A fresh isolated database is required, and recovery from a partial load uses a new isolated build. See [dataset inventory](dataset_inventory.md), [data dictionary](data_dictionary.md), and [data integration design](data_integration_design.md).

## 4. Machine learning

**Classification** predicts a discrete outcome, such as inactivity. **Regression** estimates a numeric value, such as weekly units. Time-aware validation ensures later outcomes are never available to an earlier prediction.

### Churn classification

The label is no delivered order during the 90-day follow-up after 29 April 2018. Features include order frequency, recency, monetary value and state. Audit found the historical model used synthetic complaints recorded after the observation cutoff. Churn-v2 imposes a per-row cutoff in training and scoring. All 1,500 currently loaded complaints occur later and contribute zero. Records are sorted by last observed purchase and split into 43,080 training, 9,231 validation and 9,232 test customers without customer overlap. All share a common observation cutoff, so this is an ordered holdout within one cohort rather than validation across multiple scoring dates. Threshold selection uses validation; the selected pipeline is fitted on training plus validation and evaluated on the untouched test partition.

Histogram gradient boosting won the v2 comparison. Test ROC AUC was **0.5397**, macro F1 **0.5243**, balanced accuracy **0.5235**, and active-customer recall **0.0571**. Six of 105 active test customers were correctly identified. The full eligible cohort had 404 active vs. 61,139 inactive labels. There are 15,926 high-, 43,329 medium-, and 2,288 low-risk scores. These are model outputs, and the class imbalance and weak performance limit their use for targeting.

### Demand forecasting

Use complete calendar weeks ending Sunday and delivered unit counts. Products qualify with sales in at least 12 training weeks. The **439** qualifying products are a subset of the catalog. Missing in-coverage sales weeks count as zero delivered units, and boundary partial weeks are excluded. Candidates are a trailing four-week mean, Ridge regression and histogram gradient boosting. The regressors consume lag values and statistics from earlier weeks only. Training ends 11 March 2018; validation ends 3 June; the untouched test window ends 26 August. Evaluation uses four-week rolling blocks. Validation MAE selected the trailing mean, with validation MAE 0.7192 versus 0.7842 for Ridge and 0.7991 for boosting.

The selected model's test MAE was **0.4320 units**, RMSE **1.2853**, WAPE **120.49%**, and mean bias **+0.0761 units** per product-week. WAPE divides total absolute error by total actual units; it can exceed 100%, especially when volume is low. The warehouse stores 1,756 estimates for 27 August through 23 September 2018. These are historical-cutoff forecasts of observed sales, and stockouts may hide unmet demand. No validated uncertainty intervals are provided.

## 5. Inventory and recommendations

Inventory position is on hand plus inbound minus reserved. Inbound and reserved data are unavailable and set to zero for the simulation. Inventory balance uses opening plus receipts minus sales minus adjustment losses. Weekly demand variability and lead time estimate safety stock. The reorder point is expected lead-time demand plus safety stock, rounded up. When position falls below reorder point, proposed quantity targets the reorder point plus the four-week proxy, with a minimum order and pack size of one in this dataset.

Inventory simulation uses the documented historical-sales proxy for its October planning date because the published forecast ends in September. Inventory classifications total 840 slow-moving, 159 overstock, and 1 healthy. No positive reorder action was found in this run. Retention suggestions use churn-risk bands; the system does not infer causes for individual customers.

## 6. Backend, dashboard and QA

FastAPI returns read-only JSON. The dashboard fetches from the same origin and displays actual data, predicted data and synthetic outputs under distinct labels. Sections include business trends, customer risk, demand filtering and horizon, inventory alerts, action suggestions, and model evaluation. Browser tests exercised both populated and empty demand states and network recovery. See the [Phase 10 test report](phase10_test_report.md) for commands and outcomes.

## 7. Conclusion and future work

The application demonstrates how a dimensional warehouse can serve sales analysis, ML experiments and stock simulation through one dashboard. The strongest verified result is the integrated, reproducible workflow. Model performance and data coverage constrain operational use. Future work includes validation across multiple churn cohorts, richer product or category demand signals, category-level forecasts for sparse products, observed stock and replenishment data, and production deployment and monitoring.

## References

- [Dataset inventory and source references](dataset_inventory.md)
- [Warehouse schema design](phase3/warehouse_schema_design.md)
- [Inventory formulas and assumptions](phase7/inventory_recommendation_logic.md)
- [Phase 08 API overview](phase8/api_overview.md)
