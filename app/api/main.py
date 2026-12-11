from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from mysql.connector import InterfaceError, OperationalError

from app.api.config import get_settings
from app.api.dashboard import router as dashboard_router
from app.api.repository import WarehouseRepository
from app.api.schemas import (
    BusinessRecommendationPage, CustomerRiskDetail, CustomerRiskPage,
    DashboardKPIs, DemandForecastPage, InventoryStatusPage, ModelEvaluation,
    Pagination, SalesSummaryPage,
)
from app.api.services import (
    CustomerService, DashboardService, ForecastService, InventoryService,
    ModelEvaluationService, RecommendationService, SalesService,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("smart-retail-api")
settings = get_settings()
repository = WarehouseRepository()

app = FastAPI(
    title="Smart Retail Intelligence API",
    version="0.1.0",
    description="Read-only analytics API backed by the verified MySQL warehouse.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.exception_handler(RuntimeError)
async def warehouse_error_handler(request, exc: RuntimeError):
    logger.exception("Warehouse API failure")
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(InterfaceError)
@app.exception_handler(OperationalError)
async def warehouse_connection_error(request, exc):
    logger.warning("Warehouse connection failed: %s", exc)
    return JSONResponse(status_code=503, content={"detail": "Warehouse data is unavailable"})


@app.get("/api/v1/health")
def health():
    repository.fetch_one("SELECT 1 AS ready")
    return {"status": "ok", "database": settings.mysql_database}

@app.get("/api/v1/dashboard/kpis", response_model=DashboardKPIs)
def dashboard_kpis():
    try:
        return DashboardService(repository).kpis()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc

@app.get("/api/v1/customers/risk", response_model=CustomerRiskPage)
def customer_risk(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
    risk_category: str | None = Query(default=None, pattern="^(LOW|MEDIUM|HIGH)$"),
):
    try:
        total, rows = CustomerService(repository).risk_page(page, page_size, risk_category)
        items = [dict(row) for row in rows]
        return {"pagination": {"page": page, "page_size": page_size, "total": total}, "items": items}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc

@app.get("/api/v1/customers/{customer_key}", response_model=CustomerRiskDetail)
def customer_detail(customer_key: int):
    if customer_key < 1:
        raise HTTPException(status_code=422, detail="customer_key must be positive")
    try:
        row = CustomerService(repository).detail(customer_key)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Customer prediction not found")
    return row

@app.get("/api/v1/forecasts/demand", response_model=DemandForecastPage)
def demand_forecasts(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=500)):
    try:
        total, rows = ForecastService(repository).page(page, page_size)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc
    items = [
        {**row, "forecast_date": row["forecast_date"].isoformat()}
        for row in rows
    ]
    return {"pagination": {"page": page, "page_size": page_size, "total": total}, "items": items}

@app.get("/api/v1/inventory/status", response_model=InventoryStatusPage)
def inventory_status(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=500)):
    try:
        total, rows = InventoryService(repository).page(page, page_size)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc
    return {"pagination": {"page": page, "page_size": page_size, "total": total}, "items": rows}

@app.get("/api/v1/recommendations", response_model=BusinessRecommendationPage)
def recommendations(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=500)):
    try:
        total, rows = RecommendationService(repository).page(page, page_size)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc
    return {"pagination": {"page": page, "page_size": page_size, "total": total}, "items": rows}

@app.get("/api/v1/sales/summary", response_model=SalesSummaryPage)
def sales_summary(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=500)):
    try:
        total, rows = SalesService(repository).page(page, page_size)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Warehouse data is unavailable") from exc
    return {"pagination": {"page": page, "page_size": page_size, "total": total}, "items": rows}

@app.get("/api/v1/models/evaluation", response_model=ModelEvaluation)
def model_evaluation():
    row = ModelEvaluationService().churn()
    if row is None:
        raise HTTPException(status_code=404, detail="Churn evaluation report not found")
    return row

app.include_router(dashboard_router)
app.mount("/dashboard", StaticFiles(directory=Path(__file__).resolve().parents[2] / "dashboard", html=True), name="dashboard")
