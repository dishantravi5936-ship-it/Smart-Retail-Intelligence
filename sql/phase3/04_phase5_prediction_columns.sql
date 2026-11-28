-- Additive Phase 5 columns required for risk-category and prediction-time auditability.
-- No existing rows or data are deleted.
USE smart_retail_dw;

ALTER TABLE prediction_churn_score
  ADD COLUMN prediction_timestamp DATETIME(3) NOT NULL AFTER prediction_date_key,
  ADD COLUMN risk_category VARCHAR(20) NOT NULL AFTER predicted_label;
