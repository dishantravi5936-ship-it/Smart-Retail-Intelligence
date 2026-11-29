# Presentation outline and viva guide

## Presentation outline

1. **Title and contributors.** Smart Retail Intelligence, Dishant and Sujan.
2. **Problem.** Show why separate transaction files make consistent reporting and forecasting difficult.
3. **Data sources.** Show Olist, separately profiled UCI, and where synthetic data is used.
4. **Architecture.** Walk through source CSVs, Python ETL, MariaDB, model outputs, FastAPI and the dashboard.
5. **Warehouse design.** Explain the sales star schema and the delivered order-item grain.
6. **Customer inactivity.** Explain the 90-day label, corrected complaint cutoff and held-out metrics.
7. **Demand prediction.** Explain weekly product eligibility, the four-week window, baseline selection and high WAPE.
8. **Inventory.** Explain reorder point, cover, and why the dated simulation still uses the historical sales proxy.
9. **Live demonstration.** Open Overview, filter low-risk customers, select a demand category, and open Inventory and Model health.
10. **QA and results.** Summarize the relational checks, repeatable forecasts, API and browser tests, and current warehouse counts.
11. **Limitations and future work.** Discuss synthetic inventory, sparsity, class imbalance and validation on newer data.

## Likely questions

**What makes this a data warehouse?**  
It organizes historical business measurements at defined grains with descriptive dimensions, enabling consistent analytical queries.

**Why is sales grain an order item?**  
It supports product-level analysis and order totals. Counting fact rows counts lines; counting distinct source order IDs counts orders.

**How do fact and dimension tables differ?**  
Facts hold quantities, prices or observations. Dimensions supply descriptive attributes such as product category or calendar month.

**What is OLAP?**  
Online analytical processing summarizes facts by dimensions and lets an analyst change the level of detail. Monthly revenue by category is an example.

**What does ETL do here?**  
Python extracts CSV records, maps canonical source IDs, validates relationships and provenance, then loads the dimensional tables in dependency order.

**Why keep UCI and Olist separate?**  
Their keys belong to separate systems. Treating equal-looking identifiers as matches would invent customers or products.

**What does the churn label mean?**  
It represents no delivered purchase in the next 90 days. It cannot confirm why a customer stopped purchasing.

**What leakage did you find?**  
The original code counted complaints after the scoring cutoff. The corrected query allows complaints only through the customer observation end and the model was retrained.

**How did you prevent leakage in forecasting?**  
Product eligibility uses training data only, and every lag or rolling statistic uses weeks before the forecast origin. Model selection uses validation; test blocks come later.

**Why did a simple mean win?**  
It had the lowest validation MAE. The active SKUs still have sparse demand, and added model complexity did not improve the chosen validation metric.

**How can WAPE exceed 100%?**  
It divides total absolute error by actual total units. It exceeds 100% when that error is larger than the actual volume.

**How do you calculate reorder point?**  
Add expected demand during supplier lead time to safety stock. Order suggestions depend on stock position falling below that point.

**Why are there no positive reorder actions?**  
In this synthetic run, the stock positions stayed above the calculated reorder thresholds. Simulated overstock and slow-moving alerts still appear.

**How do you know the system works?**  
Warehouse reconciliation, rollback-only constraint tests, model replay, backend tests, and browser journeys each check a different part of the workflow. See the [test report](phase10_test_report.md).
