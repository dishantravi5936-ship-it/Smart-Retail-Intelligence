-- Smart Retail Intelligence - Phase 3 staging layer
-- MySQL 8.0. This script does not execute data loads.
-- Public Olist fields and Phase 2 synthetic fields remain in separate staging tables.

CREATE DATABASE IF NOT EXISTS smart_retail_dw
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smart_retail_dw;

CREATE TABLE IF NOT EXISTS stg_olist_customers (
  customer_id VARCHAR(32) NOT NULL,
  customer_unique_id VARCHAR(32) NOT NULL,
  customer_zip_code_prefix VARCHAR(10) NULL,
  customer_city VARCHAR(100) NULL,
  customer_state VARCHAR(20) NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (customer_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_olist_orders (
  order_id VARCHAR(32) NOT NULL,
  customer_id VARCHAR(32) NOT NULL,
  order_status VARCHAR(20) NOT NULL,
  order_purchase_timestamp DATETIME(3) NULL,
  order_approved_at DATETIME(3) NULL,
  order_delivered_carrier_date DATETIME(3) NULL,
  order_delivered_customer_date DATETIME(3) NULL,
  order_estimated_delivery_date DATE NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (order_id),
  INDEX ix_stg_orders_customer (customer_id),
  INDEX ix_stg_orders_status_date (order_status, order_purchase_timestamp)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_olist_order_items (
  order_id VARCHAR(32) NOT NULL,
  order_item_id SMALLINT UNSIGNED NOT NULL,
  product_id VARCHAR(32) NOT NULL,
  seller_id VARCHAR(32) NOT NULL,
  shipping_limit_date DATETIME(3) NULL,
  price DECIMAL(12,2) NOT NULL,
  freight_value DECIMAL(12,2) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (order_id, order_item_id),
  INDEX ix_stg_items_product (product_id),
  INDEX ix_stg_items_seller (seller_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_olist_products (
  product_id VARCHAR(32) NOT NULL,
  product_category_name VARCHAR(100) NULL,
  product_name_lenght SMALLINT UNSIGNED NULL,
  product_description_lenght INTEGER UNSIGNED NULL,
  product_photos_qty SMALLINT UNSIGNED NULL,
  product_weight_g INTEGER UNSIGNED NULL,
  product_length_cm SMALLINT UNSIGNED NULL,
  product_height_cm SMALLINT UNSIGNED NULL,
  product_width_cm SMALLINT UNSIGNED NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_olist_payments (
  order_id VARCHAR(32) NOT NULL,
  payment_sequential SMALLINT UNSIGNED NOT NULL,
  payment_type VARCHAR(30) NOT NULL,
  payment_installments SMALLINT UNSIGNED NOT NULL,
  payment_value DECIMAL(12,2) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (order_id, payment_sequential)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_olist_reviews (
  review_id VARCHAR(32) NOT NULL,
  order_id VARCHAR(32) NOT NULL,
  review_score TINYINT UNSIGNED NULL,
  review_comment_title TEXT NULL,
  review_comment_message TEXT NULL,
  review_creation_date DATETIME(3) NULL,
  review_answer_timestamp DATETIME(3) NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (review_id),
  INDEX ix_stg_reviews_order (order_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_synthetic_inventory_snapshot (
  inventory_snapshot_id VARCHAR(64) NOT NULL,
  snapshot_date DATE NOT NULL,
  canonical_product_id VARCHAR(80) NOT NULL,
  source_product_id VARCHAR(32) NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  opening_stock INTEGER NOT NULL,
  receipts INTEGER NOT NULL,
  sales INTEGER NOT NULL,
  adjustments INTEGER NOT NULL,
  closing_stock INTEGER NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (inventory_snapshot_id),
  UNIQUE KEY uq_stg_inventory_product_date (source_product_id, snapshot_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_synthetic_stock_movement (
  movement_id VARCHAR(64) NOT NULL,
  movement_date DATE NOT NULL,
  canonical_product_id VARCHAR(80) NOT NULL,
  source_product_id VARCHAR(32) NOT NULL,
  movement_type VARCHAR(20) NOT NULL,
  quantity INTEGER UNSIGNED NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (movement_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_synthetic_complaints (
  complaint_id VARCHAR(64) NOT NULL,
  complaint_date DATE NOT NULL,
  canonical_customer_id VARCHAR(80) NOT NULL,
  source_system VARCHAR(20) NOT NULL,
  source_record_id VARCHAR(32) NOT NULL,
  complaint_type VARCHAR(30) NOT NULL,
  status VARCHAR(20) NOT NULL,
  data_origin VARCHAR(20) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  ingested_at DATETIME(3) NOT NULL,
  PRIMARY KEY (complaint_id)
) ENGINE=InnoDB;
