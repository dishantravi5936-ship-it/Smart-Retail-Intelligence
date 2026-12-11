from __future__ import annotations

import os
import unittest

from app.api.repository import WarehouseRepository


class Phase13WarehouseTests(unittest.TestCase):
    def setUp(self) -> None:
        if int(os.getenv("MYSQL_PORT", "3306")) != 33317:
            self.skipTest("Isolated Phase 13 database required")
        self.repository = WarehouseRepository()

    def test_phase13_tables_exist(self):
        for table in (
            "stg_olist_sellers",
            "stg_olist_locations",
            "etl_run",
            "etl_stage_metric",
            "etl_rejected_record",
            "data_quality_result",
            "model_run_metadata",
            "fact_order_payment",
        ):
            row = self.repository.fetch_one(
                "SELECT COUNT(*) AS present FROM information_schema.tables "
                "WHERE table_schema=DATABASE() AND table_name=%s",
                (table,),
            )
            self.assertEqual(row["present"], 1, table)

    def test_phase13_staging_and_dimensions_are_populated(self):
        rows = self.repository.fetch_one(
            "SELECT "
            "(SELECT COUNT(*) FROM stg_olist_customers) AS customers,"
            "(SELECT COUNT(*) FROM stg_olist_sellers) AS sellers,"
            "(SELECT COUNT(*) FROM stg_olist_locations) AS locations,"
            "(SELECT COUNT(*) FROM stg_olist_payments) AS payments,"
            "(SELECT COUNT(*) FROM fact_sales) AS sales,"
            "(SELECT COUNT(*) FROM fact_order_payment) AS payment_facts"
        )
        self.assertGreater(rows["customers"], 0)
        self.assertGreater(rows["sellers"], 0)
        self.assertGreater(rows["locations"], 0)
        self.assertGreater(rows["payments"], 0)
        self.assertEqual(rows["sales"], 110197)
        self.assertEqual(rows["payment_facts"], 103886)

    def test_sales_revenue_reconciles(self):
        source_count = self.repository.fetch_one(
            "SELECT COUNT(*) AS count FROM fact_sales"
        )
        revenue = self.repository.fetch_one(
            "SELECT ROUND(SUM(gross_sales_amount),2) AS revenue FROM fact_sales"
        )
        self.assertEqual(source_count["count"], 110197)
        self.assertEqual(float(revenue["revenue"]), 13221498.11)

    def test_seller_and_location_relationships_are_complete(self):
        row = self.repository.fetch_one(
            "SELECT COUNT(*) AS sales_rows,"
            "SUM(seller_key IS NULL) AS missing_seller,"
            "SUM(location_key IS NULL) AS missing_location "
            "FROM fact_sales"
        )
        self.assertEqual(row["sales_rows"], 110197)
        self.assertEqual(row["missing_seller"], 0)
        self.assertEqual(row["missing_location"], 0)

    def test_payment_cardinality_is_separate_from_sales(self):
        row = self.repository.fetch_one(
            "SELECT COUNT(*) AS payment_rows,"
            "COUNT(DISTINCT source_order_id, payment_sequential) AS distinct_payments "
            "FROM fact_order_payment"
        )
        self.assertEqual(row["payment_rows"], row["distinct_payments"])
        self.assertGreater(row["payment_rows"], 0)

    def test_etl_success_metadata_and_dq_exist(self):
        run = self.repository.fetch_one(
            "SELECT execution_status, rejected_rows "
            "FROM etl_run ORDER BY start_time DESC LIMIT 1"
        )
        self.assertEqual(run["execution_status"], "SUCCEEDED")
        quality = self.repository.fetch_one(
            "SELECT COUNT(*) AS failed FROM data_quality_result WHERE passed=FALSE"
        )
        self.assertEqual(quality["failed"], 0)


if __name__ == "__main__":
    unittest.main()
