# Phase 8 FastAPI Backend

## Run

From `C:\datawarehouse`:

```powershell
& '.\.venv311\Scripts\python.exe' -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Open:

- Swagger: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

## Endpoints

- `GET /api/v1/health`
- `GET /api/v1/dashboard/kpis`
- `GET /api/v1/customers/risk`
- `GET /api/v1/customers/{customer_key}`
- `GET /api/v1/forecasts/demand`
- `GET /api/v1/inventory/status`
- `GET /api/v1/recommendations`
- `GET /api/v1/sales/summary`
- `GET /api/v1/models/evaluation`

All endpoints are read-only. The API does not execute ETL or retrain models.

## Security

- Database credentials come only from environment variables.
- CORS is restricted to local frontend origins 5500 and 127.0.0.1:5500.
- Raw Olist customer IDs are not exposed; API customer records use warehouse surrogate keys.
- The API returns safe database service errors rather than credentials or SQL details.

## Pagination

Use `page` and `page_size` with `page_size` limited to 500.

## Example: dashboard

```json
{
  "delivered_sales_lines": 110197,
  "delivered_gross_sales": 13221498.11,
  "active_products": 32216,
  "churn_predictions": 61543,
  "high_risk_customers": 12505,
  "inventory_recommendations": 1000
}
```

## Example: customer risk

```json
{
  "pagination": {"page": 1, "page_size": 2, "total": 61543},
  "items": [
    {
      "customer_key": 1088,
      "churn_probability": 0.94784,
      "predicted_label": 1,
      "risk_category": "HIGH",
      "model_name": "hist_gradient_boosting",
      "model_version": "churn-v1",
      "prediction_timestamp": "2026-11-28T11:29:49.256000"
    }
  ]
}
```

## Data limitations

- Demand forecast data is currently empty because no approved Phase 6 forecast exists.
- Inventory records are marked as synthetic/derived in the warehouse and API data origins.
- Recommendations currently contain no positive order quantities in the verified result set.
