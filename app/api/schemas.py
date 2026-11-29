from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Pagination(BaseModel):
    page: int
    page_size: int
    total: int


class DashboardKPIs(BaseModel):
    delivered_sales_lines: int
    delivered_gross_sales: float
    active_products: int
    churn_predictions: int
    high_risk_customers: int
    inventory_recommendations: int


class CustomerRiskItem(BaseModel):
    customer_key: int
    churn_probability: float = Field(ge=0, le=1)
    predicted_label: int = Field(ge=0, le=1)
    risk_category: Literal["LOW", "MEDIUM", "HIGH"]
    model_name: str
    model_version: str
    prediction_timestamp: datetime | None


class CustomerRiskPage(BaseModel):
    pagination: Pagination
    items: list[CustomerRiskItem]


class CustomerRiskDetail(BaseModel):
    customer_key: int
    churn_probability: float = Field(ge=0, le=1)
    predicted_label: int = Field(ge=0, le=1)
    risk_category: Literal["LOW", "MEDIUM", "HIGH"]
    model_name: str
    model_version: str
    delivered_order_count: int | None
    item_value: float | None


class DemandForecastItem(BaseModel):
    product_key: int
    forecast_date: str | None
    forecast_quantity: float
    lower_bound: float | None
    upper_bound: float | None
    model_name: str
    model_version: str


class DemandForecastPage(BaseModel):
    pagination: Pagination
    items: list[DemandForecastItem]


class InventoryStatusItem(BaseModel):
    product_key: int
    source_product_id: str
    opening_stock: int
    inventory_position: int
    days_of_cover: float | None
    reorder_point: int
    safety_stock: int
    recommended_order_quantity: int
    lead_time_days: int | None
    classification: str
    data_origin: str
    model_version: str


class InventoryStatusPage(BaseModel):
    pagination: Pagination
    items: list[InventoryStatusItem]


class BusinessRecommendation(BaseModel):
    product_key: int
    recommended_order_quantity: int
    forecast_quantity: float
    reorder_point: int
    reason: str
    model_name: str
    model_version: str
    data_origin: str


class BusinessRecommendationPage(BaseModel):
    pagination: Pagination
    items: list[BusinessRecommendation]


class SalesSummaryItem(BaseModel):
    category_name: str
    year: int
    month: int
    gross_sales: float
    sales_lines: int


class SalesSummaryPage(BaseModel):
    pagination: Pagination
    items: list[SalesSummaryItem]


class ModelEvaluation(BaseModel):
    model_name: str
    model_version: str
    source: str
    test_roc_auc: float | None
    test_macro_f1: float | None
    test_balanced_accuracy: float | None
    active_recall: float | None
