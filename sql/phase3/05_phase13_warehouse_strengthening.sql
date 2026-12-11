USE smart_retail_dw;

ALTER TABLE stg_olist_customers
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id,
  ADD COLUMN IF NOT EXISTS canonical_customer_id VARCHAR(80) NULL AFTER customer_unique_id;

ALTER TABLE stg_olist_orders
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id,
  ADD COLUMN IF NOT EXISTS canonical_customer_id VARCHAR(80) NULL AFTER customer_id,
  ADD COLUMN IF NOT EXISTS canonical_order_id VARCHAR(96) NULL AFTER canonical_customer_id;

ALTER TABLE stg_olist_order_items
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

ALTER TABLE stg_olist_products
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

ALTER TABLE stg_olist_payments
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

ALTER TABLE stg_olist_reviews
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

ALTER TABLE stg_synthetic_inventory_snapshot
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

ALTER TABLE stg_synthetic_stock_movement
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

ALTER TABLE stg_synthetic_complaints
  ADD COLUMN IF NOT EXISTS batch_id CHAR(36) NULL AFTER ingested_at,
  ADD COLUMN IF NOT EXISTS source_checksum CHAR(64) NULL AFTER batch_id;

CREATE TABLE IF NOT EXISTS stg_olist_sellers (
  seller_id VARCHAR(32) NOT NULL,
  seller_zip_code_prefix VARCHAR(10) NULL,
  seller_city VARCHAR(100) NULL,
  seller_state VARCHAR(20) NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  batch_id CHAR(36) NULL,
  source_checksum CHAR(64) NULL,
  PRIMARY KEY (seller_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_olist_locations (
  location_natural_key VARCHAR(120) NOT NULL,
  location_role VARCHAR(20) NOT NULL,
  zip_code_prefix VARCHAR(10) NULL,
  city VARCHAR(100) NOT NULL,
  state VARCHAR(20) NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  batch_id CHAR(36) NULL,
  source_checksum CHAR(64) NULL,
  PRIMARY KEY (location_natural_key),
  INDEX ix_stg_location_lookup (source_system, location_role, zip_code_prefix)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS etl_run (
  run_id CHAR(36) NOT NULL,
  batch_id CHAR(36) NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  pipeline VARCHAR(100) NOT NULL,
  load_mode VARCHAR(20) NOT NULL,
  start_time DATETIME(3) NOT NULL,
  end_time DATETIME(3) NULL,
  execution_status VARCHAR(20) NOT NULL,
  extracted_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  staged_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  loaded_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  updated_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  rejected_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  error_summary VARCHAR(1000) NULL,
  PRIMARY KEY (run_id),
  INDEX ix_etl_run_pipeline_time (pipeline, start_time)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS etl_stage_metric (
  metric_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  run_id CHAR(36) NOT NULL,
  pipeline_stage VARCHAR(50) NOT NULL,
  source_file VARCHAR(255) NULL,
  source_checksum CHAR(64) NULL,
  extracted_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  staged_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  loaded_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  rejected_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  started_at DATETIME(3) NOT NULL,
  ended_at DATETIME(3) NULL,
  execution_status VARCHAR(20) NOT NULL,
  error_summary VARCHAR(1000) NULL,
  PRIMARY KEY (metric_key),
  CONSTRAINT fk_etl_stage_run FOREIGN KEY (run_id) REFERENCES etl_run(run_id),
  INDEX ix_etl_stage_run_stage (run_id, pipeline_stage)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS etl_rejected_record (
  rejected_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  run_id CHAR(36) NOT NULL,
  pipeline_stage VARCHAR(50) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  source_row_number BIGINT UNSIGNED NULL,
  source_natural_key VARCHAR(150) NULL,
  rejection_reason VARCHAR(500) NOT NULL,
  raw_payload TEXT NULL,
  rejected_at DATETIME(3) NOT NULL,
  PRIMARY KEY (rejected_key),
  CONSTRAINT fk_etl_rejected_run FOREIGN KEY (run_id) REFERENCES etl_run(run_id),
  INDEX ix_etl_rejected_run (run_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS data_quality_result (
  quality_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  run_id CHAR(36) NOT NULL,
  check_name VARCHAR(100) NOT NULL,
  check_scope VARCHAR(100) NOT NULL,
  passed BOOLEAN NOT NULL,
  observed_value DECIMAL(20,4) NULL,
  expected_value VARCHAR(255) NULL,
  details VARCHAR(1000) NULL,
  checked_at DATETIME(3) NOT NULL,
  PRIMARY KEY (quality_key),
  CONSTRAINT fk_dq_run FOREIGN KEY (run_id) REFERENCES etl_run(run_id),
  INDEX ix_dq_run_check (run_id, check_name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS model_run_metadata (
  model_run_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  run_id CHAR(36) NULL,
  model_type VARCHAR(30) NOT NULL,
  model_name VARCHAR(100) NOT NULL,
  model_version VARCHAR(50) NOT NULL,
  training_start_date DATE NULL,
  training_end_date DATE NULL,
  evaluation_status VARCHAR(20) NOT NULL,
  output_rows BIGINT UNSIGNED NOT NULL DEFAULT 0,
  artifact_name VARCHAR(255) NULL,
  started_at DATETIME(3) NOT NULL,
  ended_at DATETIME(3) NULL,
  PRIMARY KEY (model_run_key),
  INDEX ix_model_run_name_version (model_name, model_version)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_order_payment (
  order_payment_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  payment_natural_key VARCHAR(96) NOT NULL,
  order_date_key INTEGER UNSIGNED NULL,
  customer_key BIGINT UNSIGNED NULL,
  payment_method_key BIGINT UNSIGNED NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  source_order_id VARCHAR(32) NOT NULL,
  payment_sequential SMALLINT UNSIGNED NOT NULL,
  payment_installments SMALLINT UNSIGNED NOT NULL,
  payment_amount DECIMAL(14,2) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  PRIMARY KEY (order_payment_key),
  UNIQUE KEY uq_order_payment (source_system, source_order_id, payment_sequential),
  INDEX ix_order_payment_order (source_order_id),
  INDEX ix_order_payment_customer (customer_key),
  CONSTRAINT fk_order_payment_date FOREIGN KEY (order_date_key) REFERENCES dim_date(date_key),
  CONSTRAINT fk_order_payment_customer FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
  CONSTRAINT fk_order_payment_method FOREIGN KEY (payment_method_key) REFERENCES dim_payment_method(payment_method_key),
  CONSTRAINT chk_order_payment_origin CHECK (data_origin='OBSERVED'),
  CONSTRAINT chk_order_payment_amount CHECK (payment_amount >= 0)
) ENGINE=InnoDB;
