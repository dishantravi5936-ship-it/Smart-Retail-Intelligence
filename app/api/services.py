from __future__ import annotations

import json
from pathlib import Path

from app.api.repository import WarehouseRepository

ROOT = Path(__file__).resolve().parents[2]


class DashboardService:
    def __init__(self, repository: WarehouseRepository):
        self.repository = repository

    def kpis(self):
        sales = self.repository.fetch_one("""
            SELECT COUNT(*) AS sales_lines, ROUND(COALESCE(SUM(gross_sales_amount),0),2) AS gross_sales,
                   COUNT(DISTINCT product_key) AS active_products
            FROM fact_sales WHERE data_origin='OBSERVED'
        """)
        churn = self.repository.fetch_one("""
            SELECT COUNT(*) AS churn_predictions,
                   SUM(CASE WHEN risk_category='HIGH' THEN 1 ELSE 0 END) AS high_risk
            FROM prediction_churn_score
        """)
        inventory = self.repository.fetch_one("SELECT COUNT(*) AS recommendation_count FROM prediction_inventory_recommendation")
        return {
            "delivered_sales_lines": int(sales["sales_lines"]),
            "delivered_gross_sales": float(sales["gross_sales"]),
            "active_products": int(sales["active_products"]),
            "churn_predictions": int(churn["churn_predictions"]),
            "high_risk_customers": int(churn["high_risk"] or 0),
            "inventory_recommendations": int(inventory["recommendation_count"]),
        }


class CustomerService:
    def __init__(self, repository: WarehouseRepository):
        self.repository = repository

    def risk_page(self, page: int, page_size: int, risk_category: str | None):
        where = ""
        params: list = []
        if risk_category:
            where = "WHERE risk_category=%s"
            params.append(risk_category)
        total_row = self.repository.fetch_one(f"SELECT COUNT(*) AS total FROM prediction_churn_score {where}", tuple(params))
        offset = (page - 1) * page_size
        rows = self.repository.fetch_all(f"""
            SELECT customer_key, churn_probability, predicted_label, risk_category,
                   model_name, model_version, prediction_timestamp
            FROM prediction_churn_score
            {where}
            ORDER BY churn_probability DESC, customer_key ASC
            LIMIT %s OFFSET %s
        """, tuple(params + [page_size, offset]))
        return int(total_row["total"]), rows

    def detail(self, customer_key: int):
        return self.repository.fetch_one("""
            SELECT pcs.customer_key, pcs.churn_probability, pcs.predicted_label, pcs.risk_category,
                   pcs.model_name, pcs.model_version,
                   fcp.delivered_order_count, fcp.item_value
            FROM prediction_churn_score pcs
            LEFT JOIN fact_customer_period fcp ON fcp.customer_key=pcs.customer_key
            WHERE pcs.customer_key=%s
            ORDER BY pcs.prediction_date_key DESC
            LIMIT 1
        """, (customer_key,))


class ForecastService:
    def __init__(self, repository: WarehouseRepository):
        self.repository = repository

    def page(self, page: int, page_size: int):
        total_row = self.repository.fetch_one("SELECT COUNT(*) AS total FROM prediction_demand_forecast")
        offset = (page - 1) * page_size
        rows = self.repository.fetch_all("""
            SELECT pdf.product_key, d.full_date AS forecast_date,
                   pdf.forecast_quantity, pdf.forecast_lower_bound AS lower_bound,
                   pdf.forecast_upper_bound AS upper_bound, pdf.model_name, pdf.model_version
            FROM prediction_demand_forecast pdf
            JOIN dim_date d ON d.date_key=pdf.forecast_date_key
            ORDER BY d.full_date ASC, pdf.product_key ASC
            LIMIT %s OFFSET %s
        """, (page_size, offset))
        return int(total_row["total"]), rows


class InventoryService:
    def __init__(self, repository: WarehouseRepository):
        self.repository = repository

    def page(self, page: int, page_size: int):
        total_row = self.repository.fetch_one("SELECT COUNT(*) AS total FROM prediction_inventory_recommendation")
        offset = (page - 1) * page_size
        rows = self.repository.fetch_all("""
            SELECT pir.product_key, dp.source_product_id,
                   pir.opening_stock, pir.opening_stock AS inventory_position, pir.reorder_point, pir.safety_stock,
                   pir.opening_stock * 28 / NULLIF(pir.forecast_quantity, 0) AS days_of_cover,
                   pir.recommended_order_quantity, pir.lead_time_days,
                   CASE
                     WHEN pir.opening_stock=0 THEN 'STOCKOUT_RISK'
                     WHEN pir.forecast_quantity <= 0 THEN 'SLOW_MOVING'
                     WHEN pir.opening_stock < pir.reorder_point THEN 'LOW_STOCK'
                     WHEN pir.opening_stock > 26 * pir.forecast_quantity / 4 THEN 'OVERSTOCK'
                     WHEN pir.forecast_quantity < 1 THEN 'SLOW_MOVING'
                     ELSE 'HEALTHY'
                   END AS classification,
                   pir.data_origin, pir.model_version
            FROM prediction_inventory_recommendation pir
            JOIN dim_product dp ON dp.product_key=pir.product_key
            ORDER BY pir.recommended_order_quantity DESC, pir.product_key ASC
            LIMIT %s OFFSET %s
        """, (page_size, offset))
        return int(total_row["total"]), rows


class RecommendationService:
    def __init__(self, repository: WarehouseRepository):
        self.repository = repository

    def page(self, page: int, page_size: int):
        total_row = self.repository.fetch_one("SELECT COUNT(*) AS total FROM prediction_inventory_recommendation WHERE recommended_order_quantity>0")
        offset = (page - 1) * page_size
        rows = self.repository.fetch_all("""
            SELECT product_key, recommended_order_quantity, forecast_quantity,
                   reorder_point, recommendation_reason AS reason,
                   model_name, model_version, data_origin
            FROM prediction_inventory_recommendation
            WHERE recommended_order_quantity>0
            ORDER BY recommended_order_quantity DESC, product_key ASC
            LIMIT %s OFFSET %s
        """, (page_size, offset))
        return int(total_row["total"]), rows


class SalesService:
    def __init__(self, repository: WarehouseRepository):
        self.repository = repository

    def page(self, page: int, page_size: int):
        total_row = self.repository.fetch_one("""
            SELECT COUNT(*) AS total FROM (
                SELECT dp.category_name, d.year, d.month
                FROM fact_sales fs
                JOIN dim_product dp ON dp.product_key=fs.product_key
                JOIN dim_date d ON d.date_key=fs.order_date_key
                GROUP BY dp.category_name, d.year, d.month
            ) grouped
        """)
        offset = (page - 1) * page_size
        rows = self.repository.fetch_all("""
            SELECT dp.category_name, d.year, d.month,
                   ROUND(SUM(fs.gross_sales_amount),2) AS gross_sales,
                   COUNT(*) AS sales_lines
            FROM fact_sales fs
            JOIN dim_product dp ON dp.product_key=fs.product_key
            JOIN dim_date d ON d.date_key=fs.order_date_key
            WHERE fs.data_origin='OBSERVED'
            GROUP BY dp.category_name, d.year, d.month
            ORDER BY d.year DESC, d.month DESC, gross_sales DESC
            LIMIT %s OFFSET %s
        """, (page_size, offset))
        return int(total_row["total"]), rows


class ModelEvaluationService:
    def churn(self):
        path = ROOT / "artifacts" / "churn" / "evaluation_report.json"
        if not path.exists():
            return None
        report = json.loads(path.read_text(encoding="utf-8"))
        test = report.get("test_metrics", {})
        return {
            "model_name": report.get("winner", "unknown"),
            "model_version": report.get("model_version", "churn-v1"),
            "source": report.get("source", "unknown"),
            "test_roc_auc": test.get("roc_auc"),
            "test_macro_f1": test.get("macro_f1"),
            "test_balanced_accuracy": test.get("balanced_accuracy"),
            "active_recall": test.get("recall_active_0"),
        }
