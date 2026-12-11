import json
import math

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.repository import WarehouseRepository
from app.api.services import ROOT

router = APIRouter(prefix="/api/v1/dashboard")
warehouse = WarehouseRepository()


class InventorySimulationRequest(BaseModel):
    on_hand: int = Field(ge=0)
    incoming: int = Field(default=0, ge=0)
    reserved: int = Field(default=0, ge=0)
    expected_demand: float = Field(ge=0, allow_inf_nan=False)
    lead_time: int = Field(default=14, ge=0)
    safety_stock: int = Field(default=0, ge=0)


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


@router.get("/sales-analytics")
def sales_analytics():
    categories = warehouse.fetch_all("""
        SELECT dp.category_name AS category,
               ROUND(SUM(fs.gross_sales_amount),2) AS revenue,
               COUNT(*) AS sales_lines
        FROM fact_sales fs
        JOIN dim_product dp ON dp.product_key=fs.product_key
        WHERE fs.data_origin='OBSERVED'
        GROUP BY dp.category_name
        ORDER BY revenue DESC
        LIMIT 12
    """)
    payments = warehouse.fetch_all("""
        SELECT pm.payment_type,
               COUNT(*) AS payment_rows,
               ROUND(SUM(fop.payment_amount),2) AS amount
        FROM fact_order_payment fop
        JOIN dim_payment_method pm ON pm.payment_method_key=fop.payment_method_key
        GROUP BY pm.payment_type
        ORDER BY amount DESC
    """) if warehouse.fetch_one("""
        SELECT COUNT(*) AS present
        FROM information_schema.tables
        WHERE table_schema=DATABASE() AND table_name='fact_order_payment'
    """)["present"] else []
    sellers = warehouse.fetch_all("""
        SELECT ds.source_seller_id AS seller_id,
               ds.seller_city,
               ds.seller_state,
               ROUND(SUM(fs.gross_sales_amount),2) AS revenue,
               COUNT(*) AS sales_lines
        FROM fact_sales fs
        JOIN dim_seller ds ON ds.seller_key=fs.seller_key
        WHERE fs.data_origin='OBSERVED'
        GROUP BY ds.source_seller_id, ds.seller_city, ds.seller_state
        ORDER BY revenue DESC
        LIMIT 10
    """) if warehouse.fetch_one("""
        SELECT COUNT(*) AS present
        FROM dim_seller
    """)["present"] else []
    locations = warehouse.fetch_all("""
        SELECT dl.state,
               ROUND(SUM(fs.gross_sales_amount),2) AS revenue
        FROM fact_sales fs
        JOIN dim_location dl ON dl.location_key=fs.location_key
        WHERE fs.data_origin='OBSERVED' AND dl.location_role='CUSTOMER'
        GROUP BY dl.state
        ORDER BY revenue DESC
        LIMIT 12
    """) if warehouse.fetch_one("""
        SELECT COUNT(*) AS present
        FROM dim_location
    """)["present"] else []
    return {"categories": categories, "payments": payments, "sellers": sellers, "locations": locations}


@router.get("/warehouse")
def warehouse_explorer():
    tables = warehouse.fetch_all("""
        SELECT table_name,
               table_rows
        FROM information_schema.tables
        WHERE table_schema=DATABASE()
          AND table_type='BASE TABLE'
        ORDER BY table_name
    """)
    for table in tables:
        name = str(table["table_name"]).replace("`", "")
        count = warehouse.fetch_one(f"SELECT COUNT(*) AS row_count FROM `{name}`")
        table["rows"] = int(count["row_count"])
        table.pop("table_rows", None)
    staging = [table for table in tables if str(table["table_name"]).startswith("stg_")]
    etl_runs = warehouse.fetch_all("""
        SELECT run_id,batch_id,pipeline,load_mode,start_time,end_time,
               execution_status,extracted_rows,staged_rows,loaded_rows,
               rejected_rows,error_summary
        FROM etl_run
        ORDER BY start_time DESC
        LIMIT 20
    """) if warehouse.fetch_one("""
        SELECT COUNT(*) AS present
        FROM information_schema.tables
        WHERE table_schema=DATABASE() AND table_name='etl_run'
    """)["present"] else []
    quality = warehouse.fetch_all("""
        SELECT check_name,check_scope,passed,observed_value,expected_value,details,checked_at
        FROM data_quality_result
        ORDER BY checked_at DESC
        LIMIT 50
    """) if warehouse.fetch_one("""
        SELECT COUNT(*) AS present
        FROM information_schema.tables
        WHERE table_schema=DATABASE() AND table_name='data_quality_result'
    """)["present"] else []
    return {"tables": tables, "staging": staging, "etl_runs": etl_runs, "quality": quality}


@router.get("/olap")
def olap(dimension: str = "month", measure: str = "revenue"):
    dimensions = {
        "month": ("CONCAT(d.year,'-',LPAD(d.month,2,'0'))", "d.year,d.month",
                  "JOIN dim_date d ON d.date_key=fs.order_date_key"),
        "category": ("dp.category_name", "dp.category_name",
                     "JOIN dim_product dp ON dp.product_key=fs.product_key"),
        "customer_state": ("dl.state", "dl.state",
                           "LEFT JOIN dim_location dl ON dl.location_key=fs.location_key"),
        "seller": ("ds.source_seller_id", "ds.source_seller_id",
                   "LEFT JOIN dim_seller ds ON ds.seller_key=fs.seller_key"),
    }
    measures = {
        "revenue": "ROUND(SUM(fs.gross_sales_amount),2)",
        "quantity": "SUM(fs.quantity)",
        "orders": "COUNT(DISTINCT fs.source_order_id)",
    }
    if dimension not in dimensions:
        raise HTTPException(status_code=422, detail="Unsupported OLAP dimension")
    if measure not in measures:
        raise HTTPException(status_code=422, detail="Unsupported OLAP measure")
    select, group, join = dimensions[dimension]
    return warehouse.fetch_all(f"""
        SELECT {select} AS label,
               {measures[measure]} AS value
        FROM fact_sales fs
        {join}
        WHERE fs.data_origin='OBSERVED'
        GROUP BY {group}
        ORDER BY value DESC
        LIMIT 24
    """)


@router.post("/inventory/simulate")
def inventory_simulate(payload: InventorySimulationRequest):
    on_hand = payload.on_hand
    incoming = payload.incoming
    reserved = payload.reserved
    demand = payload.expected_demand
    lead_time = payload.lead_time
    safety_stock = payload.safety_stock
    position = max(0, on_hand + incoming - reserved)
    lead_demand = demand * lead_time / 7.0
    reorder = max(0, math.ceil(lead_demand + safety_stock))
    coverage = position / demand if demand > 0 else None
    if on_hand <= 0:
        classification = "STOCKOUT_RISK"
    elif demand <= 0:
        classification = "SLOW_MOVING"
    elif position < reorder:
        classification = "LOW_STOCK"
    elif coverage is not None and coverage > 26:
        classification = "OVERSTOCK"
    elif demand < 0.25:
        classification = "SLOW_MOVING"
    else:
        classification = "HEALTHY"
    target_stock = reorder + math.ceil(demand * 4)
    order_quantity = 0 if position >= reorder else max(1, target_stock - position)
    return {
        "inventory_position": position,
        "reorder_point": reorder,
        "stock_coverage_weeks": round(coverage, 4) if coverage is not None else None,
        "suggested_order_quantity": order_quantity,
        "classification": classification,
        "explanation": (
            "Replenishment suggested to restore stock to reorder point plus four weeks of expected demand."
            if order_quantity > 0 else
            "No replenishment suggested because inventory position meets or exceeds the reorder point."
        ),
    }

