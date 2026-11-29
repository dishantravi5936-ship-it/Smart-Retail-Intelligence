import json

from fastapi import APIRouter, HTTPException, Query

from app.api.repository import WarehouseRepository
from app.api.services import ROOT

router = APIRouter(prefix="/api/v1/dashboard")
warehouse = WarehouseRepository()


@router.get("/overview")
def overview():
    totals = warehouse.fetch_one("""
        SELECT COALESCE(SUM(gross_sales_amount),0) AS revenue,
               COUNT(DISTINCT source_order_id) AS orders,
               COUNT(DISTINCT customer_key) AS customers,
               COUNT(DISTINCT product_key) AS products,
               MIN(d.full_date) AS first_sale, MAX(d.full_date) AS last_sale
        FROM fact_sales JOIN dim_date d ON d.date_key=order_date_key
        WHERE data_origin='OBSERVED'
    """)
    trend = warehouse.fetch_all("""
        SELECT d.year, d.month, SUM(fs.gross_sales_amount) AS revenue
        FROM fact_sales fs JOIN dim_date d ON d.date_key=fs.order_date_key
        WHERE fs.data_origin='OBSERVED' GROUP BY d.year,d.month ORDER BY d.year,d.month
    """)
    return {"totals": totals, "trend": trend}


@router.get("/readiness")
def readiness():
    risk = warehouse.fetch_all("""
        SELECT risk_category AS category, COUNT(*) AS total
        FROM prediction_churn_score GROUP BY risk_category
    """)
    prediction = warehouse.fetch_one("""
        SELECT prediction_timestamp AS last_prediction, model_version
        FROM prediction_churn_score WHERE prediction_timestamp IS NOT NULL
        ORDER BY prediction_timestamp DESC, churn_score_key DESC LIMIT 1
    """)
    inventory = warehouse.fetch_one("""
        SELECT MAX(model_version) AS model_version,
               MAX(d.full_date) AS latest_planning_date
        FROM prediction_inventory_recommendation p
        JOIN dim_date d ON d.date_key=p.prediction_date_key
    """)
    return {"risk": risk, "prediction": prediction, "inventory": inventory}


@router.get("/demand-options")
def demand_options():
    return warehouse.fetch_all("""
        SELECT DISTINCT p.category_name AS category FROM fact_sales s
        JOIN dim_product p ON p.product_key=s.product_key
        WHERE s.data_origin='OBSERVED'
        UNION
        SELECT DISTINCT p.category_name FROM prediction_demand_forecast f
        JOIN dim_product p ON p.product_key=f.product_key
        ORDER BY category
    """)


@router.get("/demand")
def demand(category: str | None = Query(None, max_length=200), product: int | None = Query(None, ge=1)):
    history = warehouse.fetch_all("""
        SELECT d.year, d.month, SUM(s.quantity) AS units
        FROM fact_sales s JOIN dim_date d ON d.date_key=s.order_date_key
        JOIN dim_product p ON p.product_key=s.product_key
        WHERE s.data_origin='OBSERVED'
          AND (%s IS NULL OR p.category_name=%s) AND (%s IS NULL OR p.product_key=%s)
        GROUP BY d.year,d.month ORDER BY d.year,d.month
    """, (category, category, product, product))
    forecast = warehouse.fetch_all("""
        SELECT d.full_date AS forecast_date, DATE_ADD(origin.full_date, INTERVAL 1 DAY) AS horizon_start,
               f.forecast_quantity AS units,
               f.model_version, p.product_key
        FROM prediction_demand_forecast f
        JOIN dim_date d ON d.date_key=f.forecast_date_key
        JOIN dim_date origin ON origin.date_key=f.prediction_date_key
        JOIN dim_product p ON p.product_key=f.product_key
        WHERE (%s IS NULL OR p.category_name=%s) AND (%s IS NULL OR p.product_key=%s)
        ORDER BY d.full_date, p.product_key, f.model_version
    """, (category, category, product, product))
    horizon = {
        "start": min(row["horizon_start"] for row in forecast),
        "end": forecast[-1]["forecast_date"],
    } if forecast else None
    return {"history": history, "forecast": forecast, "horizon": horizon}


@router.get("/demand-evaluation")
def demand_evaluation():
    path = ROOT / "artifacts" / "demand" / "evaluation.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Demand evaluation report not found")
    return json.loads(path.read_text(encoding="utf-8"))

