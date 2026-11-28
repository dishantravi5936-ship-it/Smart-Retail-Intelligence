from __future__ import annotations

import math
import os
from datetime import datetime, timezone
from pathlib import Path

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts" / "inventory"

SERVICE_LEVEL = 0.95
Z_95 = 1.645
MINIMUM_ORDER_QUANTITY = 1
PACK_SIZE = 1
FORECAST_WEEKS = 4


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "smart_retail_dw"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
    )


def inventory_position(on_hand: float, on_order: float = 0.0, reserved: float = 0.0) -> int:
    position = int(on_hand + on_order - reserved)
    return max(0, position)


def safety_stock(average_weekly_demand: float, demand_std_weeks: float, lead_time_days: int,
                 service_level: float = SERVICE_LEVEL) -> int:
    if not 0 < service_level <= 1:
        raise ValueError("service_level must be between 0 and 1")
    if average_weekly_demand < 0 or demand_std_weeks < 0 or lead_time_days < 0:
        raise ValueError("demand and lead time values must be non-negative")
    z = Z_95 if abs(service_level - 0.95) < 0.0001 else Z_95
    lead_weeks = lead_time_days / 7.0
    return max(0, math.ceil(z * demand_std_weeks * math.sqrt(max(lead_weeks, 0.0))))


def reorder_point(average_weekly_demand: float, lead_time_days: int, safety: int) -> int:
    lead_weeks = lead_time_days / 7.0
    return max(0, math.ceil(average_weekly_demand * lead_weeks + safety))


def recommended_order_quantity(inventory_position_value: int, four_week_demand: float,
                               reorder_point_value: int, minimum_order_quantity: int = MINIMUM_ORDER_QUANTITY,
                               pack_size: int = PACK_SIZE) -> int:
    if inventory_position_value < 0 or four_week_demand < 0:
        raise ValueError("inventory and demand must be non-negative")
    if minimum_order_quantity < 1 or pack_size < 1:
        raise ValueError("minimum order quantity and pack size must be positive")
    if inventory_position_value >= reorder_point_value:
        return 0

    target_stock = reorder_point_value + math.ceil(four_week_demand)
    shortfall = max(0, target_stock - inventory_position_value)
    constrained = max(minimum_order_quantity, shortfall)
    return math.ceil(constrained / pack_size) * pack_size


def classify_inventory(on_hand: int, inventory_position_value: int, reorder_point_value: int,
                       average_weekly_demand: float) -> str:
    if on_hand <= 0:
        return "STOCKOUT_RISK"
    if average_weekly_demand <= 0:
        return "SLOW_MOVING"
    coverage = inventory_position_value / average_weekly_demand
    if inventory_position_value < reorder_point_value:
        return "LOW_STOCK"
    if coverage > 26:
        return "OVERSTOCK"
    if average_weekly_demand < 0.25:
        return "SLOW_MOVING"
    return "HEALTHY"


def date_key(value: pd.Timestamp) -> int:
    return value.year * 10000 + value.month * 100 + value.day


def build_recommendations() -> pd.DataFrame:
    conn = connect()

    supplier_links = pd.read_csv(ROOT / "data" / "processed" / "synthetic_product_supplier_lead_times.csv")

    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT dp.product_key, dp.source_product_id, dp.category_name,
               fis.closing_stock, fis.snapshot_date_key
        FROM fact_inventory_snapshot fis
        JOIN dim_product dp ON dp.product_key=fis.product_key
        WHERE fis.data_origin='SYNTHETIC'
        ORDER BY fis.product_key, fis.snapshot_date_key DESC
    """)
    rows = list(cursor)
    cursor.close()

    cursor = conn.cursor()
    cursor.execute("SELECT supplier_key, supplier_id FROM dim_supplier WHERE is_current=TRUE")
    supplier_key_map = {supplier_id: int(key) for key, supplier_id in cursor}
    cursor.close()

    latest = pd.DataFrame(rows)
    if latest.empty:
        conn.close()
        raise RuntimeError("No synthetic inventory snapshots found")
    latest = latest.drop_duplicates("product_key", keep="first")

    cursor = conn.cursor()
    cursor.execute("""
        SELECT fs.product_key, d.full_date, SUM(fs.quantity) AS demand_units
        FROM fact_sales fs
        JOIN dim_date d ON d.date_key=fs.order_date_key
        WHERE fs.data_origin='OBSERVED'
        GROUP BY fs.product_key, d.full_date
    """)
    daily_sales = pd.DataFrame(cursor.fetchall(), columns=["product_key", "full_date", "demand_units"])
    cursor.close()

    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT dc.customer_key, pcs.churn_probability, pcs.risk_category
        FROM prediction_churn_score pcs
        JOIN dim_customer dc ON dc.customer_key=pcs.customer_key
        WHERE pcs.model_name='hist_gradient_boosting' AND pcs.model_version='churn-v1'
    """)
    churn = pd.DataFrame(list(cursor))
    cursor.close()
    conn.close()

    daily_sales["full_date"] = pd.to_datetime(daily_sales["full_date"])
    end_date = pd.Timestamp("2018-10-15")
    start_date = end_date - pd.Timedelta(weeks=8)
    daily_sales = daily_sales[(daily_sales["full_date"] >= start_date) & (daily_sales["full_date"] <= end_date)]

    if not daily_sales.empty:
        daily_sales["week"] = daily_sales["full_date"] - pd.to_timedelta(daily_sales["full_date"].dt.weekday, unit="D")
        weekly = daily_sales.groupby(["product_key", "week"], as_index=False)["demand_units"].sum()
        demand_stats = weekly.groupby("product_key")["demand_units"].agg(["mean", "std"]).reset_index()
        demand_stats["std"] = demand_stats["std"].fillna(0)
    else:
        demand_stats = pd.DataFrame(columns=["product_key", "mean", "std"])

    recommendations = []
    timestamp = datetime.now(timezone.utc).replace(tzinfo=None)

    for r in latest.itertuples(index=False):
        stats = demand_stats[demand_stats["product_key"] == r.product_key]
        average_weekly = float(stats.iloc[0]["mean"]) if not stats.empty else 0.0
        demand_std = float(stats.iloc[0]["std"]) if not stats.empty else 0.0
        supplier = supplier_links[supplier_links["source_record_id"] == r.source_product_id]
        lead_time = int(supplier.iloc[0]["lead_time_days"] if not supplier.empty else 14)

        on_hand = int(r.closing_stock)
        on_order = 0
        reserved = 0
        position = inventory_position(on_hand, on_order, reserved)
        safety = safety_stock(average_weekly, demand_std, lead_time, SERVICE_LEVEL)
        point = reorder_point(average_weekly, lead_time, safety)
        four_week_demand = average_weekly * FORECAST_WEEKS
        order_quantity = recommended_order_quantity(position, four_week_demand, point)
        classification = classify_inventory(on_hand, position, point, average_weekly)
        coverage = float(position / average_weekly) if average_weekly > 0 else 0.0

        if not supplier.empty:
            supplier_key = supplier_key_map.get(str(supplier.iloc[0]["supplier_id"]))
        else:
            supplier_key = None

        reasons = ["INVENTORY_DATA_SYNTHETIC", "NO_APPROVED_DEMAND_FORECAST", "HISTORICAL_SALES_PROXY", "NO_OBSERVED_RETURN_HISTORY", "SYNTHETIC_COMPLAINTS_NO_PRODUCT_LINK"]
        if on_order == 0:
            reasons.append("OUTSTANDING_PO_UNSUPPORTED")
        if reserved == 0:
            reasons.append("RESERVED_QUANTITY_UNSUPPORTED")
        if average_weekly == 0:
            reasons.append("NO_RECENT_SALES_IN_EIGHT_WEEK_PROXY")
        if point <= position:
            reasons.append("POSITION_ABOVE_REORDER_POINT")
        else:
            reasons.append("POSITION_BELOW_REORDER_POINT")

        recommendations.append({
            "calculation_timestamp": timestamp,
            "product_key": int(r.product_key),
            "source_product_id": str(r.source_product_id),
            "category_name": r.category_name,
            "supplier_key": supplier_key,
            "on_hand": on_hand,
            "reserved_quantity": reserved,
            "on_order_quantity": on_order,
            "inventory_position": position,
            "average_weekly_demand_proxy": round(average_weekly, 4),
            "four_week_demand_proxy": round(four_week_demand, 4),
            "lead_time_days": lead_time,
            "lead_time_demand": round(average_weekly * lead_time / 7.0, 4),
            "safety_stock": safety,
            "reorder_point": point,
            "recommended_order_quantity": order_quantity,
            "minimum_order_quantity": MINIMUM_ORDER_QUANTITY,
            "pack_size": PACK_SIZE,
            "coverage_weeks": round(coverage, 4),
            "classification": classification,
            "reason_codes": "|".join(reasons),
            "service_level": SERVICE_LEVEL,
            "data_origin": "DERIVED_SYNTHETIC",
            "forecast_source": "HISTORICAL_SALES_PROXY_NOT_APPROVED_FORECAST",
            "model_name": "rule_based_inventory_v1",
            "model_version": "inventory-v1",
        })

    result = pd.DataFrame(recommendations)
    if not churn.empty:
        high_risk_count = int((churn["risk_category"] == "HIGH").sum())
        medium_risk_count = int((churn["risk_category"] == "MEDIUM").sum())
        low_risk_count = int((churn["risk_category"] == "LOW").sum())
    else:
        high_risk_count = medium_risk_count = low_risk_count = 0

    retention = pd.DataFrame([{
        "calculation_timestamp": timestamp,
        "recommendation_type": "CUSTOMER_RETENTION",
        "high_risk_customers": high_risk_count,
        "medium_risk_customers": medium_risk_count,
        "low_risk_customers": low_risk_count,
        "recommended_action": "Prioritize high-risk customer outreach; use low-cost reactivation for medium-risk customers; do not infer individual reasons without approved causal analysis",
        "reason_codes": "CHURN_MODEL_HISTORICAL_INACTIVITY|NO_CAUSAL_RETENTION_EVIDENCE",
        "model_name": "hist_gradient_boosting",
        "model_version": "churn-v1",
        "data_origin": "DERIVED_SYNTHETIC_CHURN_LABEL",
    }])

    return result, retention


def main() -> None:
    recommendations, retention = build_recommendations()
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    recommendations.to_csv(ARTIFACTS / "inventory_recommendations.csv", index=False)
    retention.to_csv(ARTIFACTS / "business_recommendations.csv", index=False)
    print(recommendations.head(10).to_string(index=False))
    print(retention.to_string(index=False))


if __name__ == "__main__":
    main()
