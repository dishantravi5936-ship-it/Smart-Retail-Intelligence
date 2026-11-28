-- Smart Retail Intelligence - read-only analytical sample queries
USE smart_retail_dw;

-- 1. Delivered sales by month and product category
SELECT d.year,
       d.month,
       dp.category_name,
       SUM(fs.gross_sales_amount) AS gross_sales,
       COUNT(*) AS order_item_lines
FROM fact_sales fs
JOIN dim_date d ON d.date_key = fs.order_date_key
JOIN dim_product dp ON dp.product_key = fs.product_key
GROUP BY d.year, d.month, dp.category_name
ORDER BY d.year, d.month, gross_sales DESC;

-- 2. Customer repeat behavior and churn label counts
SELECT fcp.churn_label,
       COUNT(*) AS customers,
       AVG(fcp.delivered_order_count) AS avg_delivered_orders,
       AVG(fcp.item_value) AS avg_observation_item_value
FROM fact_customer_period fcp
GROUP BY fcp.churn_label;

-- 3. Synthetic inventory closing balance by product and latest snapshot
SELECT dp.source_product_id,
       dp.category_name,
       fis.snapshot_date_key,
       fis.opening_stock,
       fis.receipts,
       fis.sales,
       fis.adjustments,
       fis.closing_stock
FROM fact_inventory_snapshot fis
JOIN dim_product dp ON dp.product_key = fis.product_key
WHERE NOT EXISTS (
  SELECT 1
  FROM fact_inventory_snapshot newer
  WHERE newer.product_key = fis.product_key
    AND newer.snapshot_date_key > fis.snapshot_date_key
)
ORDER BY fis.closing_stock ASC;

-- 4. Synthetic complaint rate by category and month
SELECT d.year,
       d.month,
       dc.category_name,
       COUNT(*) AS complaint_count
FROM fact_complaint fc
JOIN dim_date d ON d.date_key = fc.complaint_date_key
JOIN dim_complaint_category dc ON dc.complaint_category_key = fc.complaint_category_key
GROUP BY d.year, d.month, dc.category_name
ORDER BY d.year, d.month, complaint_count DESC;

-- 5. Inventory recommendations requiring replenishment
SELECT dp.source_product_id,
       pir.opening_stock,
       pir.reorder_point,
       pir.recommended_order_quantity,
       pir.lead_time_days,
       pir.service_level,
       pir.recommendation_reason
FROM prediction_inventory_recommendation pir
JOIN dim_product dp ON dp.product_key = pir.product_key
WHERE pir.recommended_order_quantity > 0
ORDER BY pir.recommended_order_quantity DESC;

-- 6. Churn score ranking for a model/version
SELECT dc.source_customer_id,
       pcs.churn_probability,
       pcs.predicted_label
FROM prediction_churn_score pcs
JOIN dim_customer dc ON dc.customer_key = pcs.customer_key
WHERE pcs.model_name = 'REPLACE_WITH_APPROVED_MODEL'
  AND pcs.model_version = 'REPLACE_WITH_APPROVED_VERSION'
ORDER BY pcs.churn_probability DESC
LIMIT 100;
