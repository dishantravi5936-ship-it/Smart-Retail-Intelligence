import unittest
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from mysql.connector import IntegrityError, OperationalError

from app.api.main import app
from app.api.repository import WarehouseRepository
from src.models.forecast_demand import examples, features


class DemandWindowTests(unittest.TestCase):
    def test_target_weeks_never_enter_lookback(self):
        values = np.arange(40, dtype=float).reshape(-1, 1)
        x, y = examples(values, 20, 28)
        np.testing.assert_array_equal(x[0], features(values[:20])[0])
        np.testing.assert_array_equal(y[0], [20, 21, 22, 23])
        np.testing.assert_array_equal(y[-1], [24, 25, 26, 27])


class DashboardIntegrationTests(unittest.TestCase):
    def test_premium_dashboard_new_endpoints(self):
        with TestClient(app) as client:
            sales = client.get("/api/v1/dashboard/sales-analytics")
            self.assertEqual(sales.status_code, 200)
            self.assertIn("categories", sales.json())

            warehouse = client.get("/api/v1/dashboard/warehouse")
            self.assertEqual(warehouse.status_code, 200)
            self.assertIn("tables", warehouse.json())

            simulation = client.post("/api/v1/dashboard/inventory/simulate", json={
                "on_hand": 0,
                "incoming": 0,
                "reserved": 0,
                "expected_demand": 5,
                "lead_time": 14,
                "safety_stock": 10,
            })
            self.assertEqual(simulation.status_code, 200)
            self.assertEqual(simulation.json()["classification"], "STOCKOUT_RISK")
    def test_unavailable_warehouse_reports_service_unavailable(self):
        with TestClient(app) as client, patch.object(
            WarehouseRepository, "fetch_one", side_effect=OperationalError("database offline")
        ):
            for route in ("/api/v1/health", "/api/v1/dashboard/overview"):
                with self.subTest(route=route):
                    response = client.get(route)
                    self.assertEqual(response.status_code, 503)
                    self.assertEqual(response.json(), {"detail": "Warehouse data is unavailable"})

    def test_dashboard_and_observed_revenue_reconcile(self):
        with TestClient(app) as client:
            self.assertIn("Smart Retail Intelligence", client.get("/dashboard/").text)
            overview = client.get("/api/v1/dashboard/overview").json()
            self.assertGreater(overview["totals"]["orders"], 0)
            self.assertAlmostEqual(
                overview["totals"]["revenue"],
                sum(row["revenue"] for row in overview["trend"]),
                places=2,
            )

    def test_demand_filter_and_persisted_predictions(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/v1/dashboard/demand?product=0").status_code, 422)
            data = client.get("/api/v1/dashboard/demand").json()
            self.assertTrue(data["history"])
            if data["forecast"]:
                key = data["forecast"][0]["product_key"]
                filtered = client.get(f"/api/v1/dashboard/demand?product={key}").json()
                self.assertTrue(filtered["forecast"])
                self.assertTrue(all(row["product_key"] == key for row in filtered["forecast"]))
                self.assertLessEqual(filtered["horizon"]["start"], filtered["horizon"]["end"])
            response = client.get("/api/v1/forecasts/demand?page_size=1")
            self.assertEqual(response.status_code, 200)

    def test_prediction_keys_remain_unique(self):
        repository = WarehouseRepository()
        counts = repository.fetch_one("""
            SELECT COUNT(*) AS total,
                   COUNT(DISTINCT product_key, forecast_date_key, model_version) AS distinct_rows
            FROM prediction_demand_forecast WHERE model_version='demand-v1'
        """)
        self.assertEqual(counts["total"], counts["distinct_rows"])

    def test_sales_rejects_invalid_relationship_and_duplicate_line(self):
        with WarehouseRepository().connect() as connection, connection.cursor() as cursor:
            cursor.execute("""
                SELECT sales_key, source_system, source_order_id, source_order_item_id
                FROM fact_sales ORDER BY sales_key LIMIT 2
            """)
            original, other = cursor.fetchall()
            try:
                with self.assertRaises(IntegrityError) as invalid:
                    cursor.execute("UPDATE fact_sales SET product_key=0 WHERE sales_key=%s", (other[0],))
                self.assertEqual(invalid.exception.errno, 1452)
                with self.assertRaises(IntegrityError) as duplicate:
                    cursor.execute("""
                        UPDATE fact_sales SET source_system=%s, source_order_id=%s, source_order_item_id=%s
                        WHERE sales_key=%s
                    """, (*original[1:], other[0]))
                self.assertEqual(duplicate.exception.errno, 1062)
            finally:
                connection.rollback()


if __name__ == "__main__":
    unittest.main()
