from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.api.main import app


class Phase8ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)

    def test_dashboard_real_database(self):
        response = self.client.get("/api/v1/dashboard/kpis")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["delivered_sales_lines"], 0)
        self.assertGreater(data["churn_predictions"], 0)

    def test_customer_risk_pagination(self):
        response = self.client.get("/api/v1/customers/risk?page=1&page_size=5")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertLessEqual(len(data["items"]), 5)

    def test_customer_detail_not_found_is_safe(self):
        response = self.client.get("/api/v1/customers/2147483647")
        self.assertIn(response.status_code, (404, 200))

    def test_inventory_real_database(self):
        response = self.client.get("/api/v1/inventory/status?page=1&page_size=5")
        self.assertEqual(response.status_code, 200)

    def test_forecast_empty_is_safe(self):
        response = self.client.get("/api/v1/forecasts/demand?page=1&page_size=5")
        self.assertEqual(response.status_code, 200)

    def test_invalid_risk_category_rejected(self):
        response = self.client.get("/api/v1/customers/risk?risk_category=UNKNOWN")
        self.assertEqual(response.status_code, 422)

    def test_model_evaluation_real_report(self):
        response = self.client.get("/api/v1/models/evaluation")
        self.assertEqual(response.status_code, 200)

    def test_sales_summary_real_database(self):
        response = self.client.get("/api/v1/sales/summary?page=1&page_size=5")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["pagination"]["total"], 0)

    def test_recommendations_real_database(self):
        response = self.client.get("/api/v1/recommendations?page=1&page_size=5")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertLessEqual(len(data["items"]), 5)


if __name__ == "__main__":
    unittest.main()
