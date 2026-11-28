-- Smart Retail Intelligence - dimensional warehouse layer
USE smart_retail_dw;

CREATE TABLE IF NOT EXISTS dim_date (
  date_key INTEGER UNSIGNED NOT NULL,
  full_date DATE NOT NULL,
  year SMALLINT UNSIGNED NOT NULL,
  quarter TINYINT UNSIGNED NOT NULL,
  month TINYINT UNSIGNED NOT NULL,
  month_name VARCHAR(12) NOT NULL,
  week TINYINT UNSIGNED NOT NULL,
  day_of_month TINYINT UNSIGNED NOT NULL,
  day_of_week TINYINT UNSIGNED NOT NULL,
  is_weekend BOOLEAN NOT NULL,
  PRIMARY KEY (date_key),
  UNIQUE KEY uq_dim_date_full (full_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_customer (
  customer_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  source_system VARCHAR(20) NOT NULL,
  source_customer_id VARCHAR(64) NOT NULL,
  canonical_customer_id VARCHAR(80) NOT NULL,
  zip_code_prefix VARCHAR(10) NULL,
  city VARCHAR(100) NULL,
  state VARCHAR(20) NULL,
  order_customer_id_count INTEGER UNSIGNED NULL,
  effective_from DATE NOT NULL,
  effective_to DATE NULL,
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  row_hash CHAR(64) NULL,
  PRIMARY KEY (customer_key),
  UNIQUE KEY uq_dim_customer_source (source_system, source_customer_id, effective_from),
  INDEX ix_dim_customer_current (is_current),
  INDEX ix_dim_customer_location (state, city)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_product (
  product_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  source_system VARCHAR(20) NOT NULL,
  source_product_id VARCHAR(64) NOT NULL,
  canonical_product_id VARCHAR(80) NOT NULL,
  category_name VARCHAR(100) NULL,
  product_name_length SMALLINT UNSIGNED NULL,
  product_description_length INTEGER UNSIGNED NULL,
  photos_qty SMALLINT UNSIGNED NULL,
  weight_g INTEGER UNSIGNED NULL,
  length_cm SMALLINT UNSIGNED NULL,
  height_cm SMALLINT UNSIGNED NULL,
  width_cm SMALLINT UNSIGNED NULL,
  effective_from DATE NOT NULL,
  effective_to DATE NULL,
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  row_hash CHAR(64) NULL,
  PRIMARY KEY (product_key),
  UNIQUE KEY uq_dim_product_source (source_system, source_product_id, effective_from),
  INDEX ix_dim_product_category (category_name),
  INDEX ix_dim_product_current (is_current)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_location (
  location_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  zip_code_prefix VARCHAR(10) NULL,
  city VARCHAR(100) NOT NULL,
  state VARCHAR(20) NOT NULL,
  location_role VARCHAR(20) NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  PRIMARY KEY (location_key),
  UNIQUE KEY uq_dim_location (source_system, location_role, zip_code_prefix, city, state)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_seller (
  seller_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  source_system VARCHAR(20) NOT NULL,
  source_seller_id VARCHAR(64) NOT NULL,
  seller_city VARCHAR(100) NULL,
  seller_state VARCHAR(20) NULL,
  PRIMARY KEY (seller_key),
  UNIQUE KEY uq_dim_seller_source (source_system, source_seller_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_supplier (
  supplier_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  supplier_id VARCHAR(64) NOT NULL,
  supplier_name VARCHAR(100) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  lead_time_days TINYINT UNSIGNED NOT NULL,
  effective_from DATE NOT NULL,
  effective_to DATE NULL,
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  PRIMARY KEY (supplier_key),
  UNIQUE KEY uq_dim_supplier (supplier_id, effective_from),
  CONSTRAINT chk_supplier_origin CHECK (data_origin = 'SYNTHETIC')
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_sales_channel (
  channel_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  channel_name VARCHAR(50) NOT NULL,
  channel_source VARCHAR(20) NOT NULL,
  is_supported BOOLEAN NOT NULL,
  PRIMARY KEY (channel_key),
  UNIQUE KEY uq_dim_channel (channel_name, channel_source)
) ENGINE=InnoDB;

INSERT IGNORE INTO dim_sales_channel (channel_name, channel_source, is_supported)
VALUES ('UNKNOWN_NOT_CAPTURED', 'OLIST', FALSE);

CREATE TABLE IF NOT EXISTS dim_payment_method (
  payment_method_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  payment_type VARCHAR(30) NOT NULL,
  PRIMARY KEY (payment_method_key),
  UNIQUE KEY uq_payment_type (payment_type)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_complaint_category (
  complaint_category_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  category_name VARCHAR(30) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  PRIMARY KEY (complaint_category_key),
  UNIQUE KEY uq_complaint_category (category_name),
  CONSTRAINT chk_complaint_category_origin CHECK (data_origin = 'SYNTHETIC')
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_sales (
  sales_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  order_item_natural_key VARCHAR(96) NOT NULL,
  order_date_key INTEGER UNSIGNED NOT NULL,
  customer_key BIGINT UNSIGNED NOT NULL,
  product_key BIGINT UNSIGNED NOT NULL,
  seller_key BIGINT UNSIGNED NULL,
  location_key BIGINT UNSIGNED NULL,
  channel_key BIGINT UNSIGNED NOT NULL,
  payment_method_key BIGINT UNSIGNED NULL,
  source_system VARCHAR(20) NOT NULL,
  source_order_id VARCHAR(32) NOT NULL,
  source_order_item_id SMALLINT UNSIGNED NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  quantity INTEGER UNSIGNED NOT NULL,
  unit_price DECIMAL(12,2) NOT NULL,
  freight_amount DECIMAL(12,2) NOT NULL,
  gross_sales_amount DECIMAL(14,2) NOT NULL,
  PRIMARY KEY (sales_key),
  UNIQUE KEY uq_fact_sales_line (source_system, source_order_id, source_order_item_id),
  INDEX ix_fact_sales_date (order_date_key),
  INDEX ix_fact_sales_customer (customer_key),
  INDEX ix_fact_sales_product (product_key),
  CONSTRAINT fk_sales_date FOREIGN KEY (order_date_key) REFERENCES dim_date (date_key),
  CONSTRAINT fk_sales_customer FOREIGN KEY (customer_key) REFERENCES dim_customer (customer_key),
  CONSTRAINT fk_sales_product FOREIGN KEY (product_key) REFERENCES dim_product (product_key),
  CONSTRAINT fk_sales_seller FOREIGN KEY (seller_key) REFERENCES dim_seller (seller_key),
  CONSTRAINT fk_sales_location FOREIGN KEY (location_key) REFERENCES dim_location (location_key),
  CONSTRAINT fk_sales_channel FOREIGN KEY (channel_key) REFERENCES dim_sales_channel (channel_key),
  CONSTRAINT fk_sales_payment_method FOREIGN KEY (payment_method_key) REFERENCES dim_payment_method (payment_method_key),
  CONSTRAINT chk_fact_sales_origin CHECK (data_origin = 'OBSERVED'),
  CONSTRAINT chk_fact_sales_quantity CHECK (quantity = 1)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_inventory_movement (
  inventory_movement_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  movement_natural_key VARCHAR(64) NOT NULL,
  movement_date_key INTEGER UNSIGNED NOT NULL,
  product_key BIGINT UNSIGNED NOT NULL,
  supplier_key BIGINT UNSIGNED NULL,
  movement_type VARCHAR(20) NOT NULL,
  quantity INTEGER UNSIGNED NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  source_record_id VARCHAR(64) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  PRIMARY KEY (inventory_movement_key),
  UNIQUE KEY uq_fact_inventory_movement (movement_natural_key),
  INDEX ix_fact_inv_movement_date_product (movement_date_key, product_key),
  CONSTRAINT fk_inv_movement_date FOREIGN KEY (movement_date_key) REFERENCES dim_date (date_key),
  CONSTRAINT fk_inv_movement_product FOREIGN KEY (product_key) REFERENCES dim_product (product_key),
  CONSTRAINT fk_inv_movement_supplier FOREIGN KEY (supplier_key) REFERENCES dim_supplier (supplier_key),
  CONSTRAINT chk_inv_origin CHECK (data_origin = 'SYNTHETIC'),
  CONSTRAINT chk_inv_movement_type CHECK (movement_type IN ('RECEIPT','SALE','ADJUSTMENT_IN','ADJUSTMENT_OUT'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_inventory_snapshot (
  inventory_snapshot_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  snapshot_natural_key VARCHAR(64) NOT NULL,
  snapshot_date_key INTEGER UNSIGNED NOT NULL,
  product_key BIGINT UNSIGNED NOT NULL,
  opening_stock INTEGER UNSIGNED NOT NULL,
  receipts INTEGER UNSIGNED NOT NULL,
  sales INTEGER UNSIGNED NOT NULL,
  adjustments INTEGER UNSIGNED NOT NULL,
  closing_stock INTEGER UNSIGNED NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  source_record_id VARCHAR(64) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  PRIMARY KEY (inventory_snapshot_key),
  UNIQUE KEY uq_fact_inventory_snapshot (snapshot_date_key, product_key),
  INDEX ix_fact_inventory_product_date (product_key, snapshot_date_key),
  CONSTRAINT fk_inv_snapshot_date FOREIGN KEY (snapshot_date_key) REFERENCES dim_date (date_key),
  CONSTRAINT fk_inv_snapshot_product FOREIGN KEY (product_key) REFERENCES dim_product (product_key),
  CONSTRAINT chk_inv_snapshot_origin CHECK (data_origin = 'SYNTHETIC'),
  CONSTRAINT chk_inv_snapshot_math CHECK (closing_stock = opening_stock + receipts - sales - adjustments)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_return (
  return_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  return_natural_key VARCHAR(96) NOT NULL,
  return_date_key INTEGER UNSIGNED NOT NULL,
  order_key BIGINT UNSIGNED NULL,
  customer_key BIGINT UNSIGNED NULL,
  product_key BIGINT UNSIGNED NULL,
  returned_quantity INTEGER UNSIGNED NOT NULL,
  return_reason VARCHAR(100) NULL,
  source_system VARCHAR(20) NOT NULL,
  source_record_id VARCHAR(96) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  PRIMARY KEY (return_key),
  UNIQUE KEY uq_fact_return (return_natural_key),
  INDEX ix_fact_return_date (return_date_key)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_complaint (
  complaint_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  complaint_natural_key VARCHAR(64) NOT NULL,
  complaint_date_key INTEGER UNSIGNED NOT NULL,
  customer_key BIGINT UNSIGNED NOT NULL,
  complaint_category_key BIGINT UNSIGNED NOT NULL,
  complaint_status VARCHAR(20) NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  source_record_id VARCHAR(64) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  PRIMARY KEY (complaint_key),
  UNIQUE KEY uq_fact_complaint (complaint_natural_key),
  INDEX ix_fact_complaint_date (complaint_date_key),
  INDEX ix_fact_complaint_customer (customer_key),
  CONSTRAINT fk_complaint_date FOREIGN KEY (complaint_date_key) REFERENCES dim_date (date_key),
  CONSTRAINT fk_complaint_customer FOREIGN KEY (customer_key) REFERENCES dim_customer (customer_key),
  CONSTRAINT fk_complaint_category FOREIGN KEY (complaint_category_key) REFERENCES dim_complaint_category (complaint_category_key),
  CONSTRAINT chk_complaint_origin CHECK (data_origin = 'SYNTHETIC')
) ENGINE=InnoDB;
