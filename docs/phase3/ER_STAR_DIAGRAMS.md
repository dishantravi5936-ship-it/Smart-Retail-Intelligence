# ER and Star Schema Diagrams

## Entity relationship diagram

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_SALES : "buys"
    DIM_CUSTOMER ||--o{ FACT_COMPLAINT : "files synthetic"
    DIM_CUSTOMER ||--o{ FACT_CUSTOMER_PERIOD : "summarized for"
    DIM_CUSTOMER ||--o{ PREDICTION_CHURN_SCORE : "scored"

    DIM_PRODUCT ||--o{ FACT_SALES : "sold"
    DIM_PRODUCT ||--o{ FACT_INVENTORY_MOVEMENT : "moves synthetic"
    DIM_PRODUCT ||--o{ FACT_INVENTORY_SNAPSHOT : "snapshot synthetic"
    DIM_PRODUCT ||--o{ PREDICTION_DEMAND_FORECAST : "forecast"
    DIM_PRODUCT ||--o{ PREDICTION_INVENTORY_RECOMMENDATION : "recommended"

    DIM_DATE ||--o{ FACT_SALES : "sale date"
    DIM_DATE ||--o{ FACT_INVENTORY_MOVEMENT : "movement date"
    DIM_DATE ||--o{ FACT_INVENTORY_SNAPSHOT : "snapshot date"
    DIM_DATE ||--o{ FACT_COMPLAINT : "complaint date"

    DIM_SELLER ||--o{ FACT_SALES : "fulfilled"
    DIM_LOCATION ||--o{ FACT_SALES : "customer location"
    DIM_LOCATION ||--o{ PREDICTION_DEMAND_FORECAST : "optional location"
    DIM_SUPPLIER ||--o{ FACT_INVENTORY_MOVEMENT : "optional supplier"
    DIM_COMPLAINT_CATEGORY ||--o{ FACT_COMPLAINT : "categorized"
    DIM_SALES_CHANNEL ||--o{ FACT_SALES : "UNKNOWN_NOT_CAPTURED"
    DIM_PAYMENT_METHOD ||--o{ FACT_SALES : "payment method"
```

## Sales star

```mermaid
erDiagram
    FACT_SALES ||--|| DIM_DATE : "order date"
    FACT_SALES ||--|| DIM_CUSTOMER : "customer"
    FACT_SALES ||--|| DIM_PRODUCT : "product"
    FACT_SALES ||--o| DIM_SELLER : "seller"
    FACT_SALES ||--o| DIM_LOCATION : "location"
    FACT_SALES ||--|| DIM_SALES_CHANNEL : "channel"
    FACT_SALES ||--o| DIM_PAYMENT_METHOD : "method"
```

## Inventory star

```mermaid
erDiagram
    FACT_INVENTORY_SNAPSHOT ||--|| DIM_DATE : "snapshot date"
    FACT_INVENTORY_SNAPSHOT ||--|| DIM_PRODUCT : "product"
    FACT_INVENTORY_MOVEMENT ||--|| DIM_DATE : "movement date"
    FACT_INVENTORY_MOVEMENT ||--|| DIM_PRODUCT : "product"
    FACT_INVENTORY_MOVEMENT ||--o| DIM_SUPPLIER : "supplier"
```

## Customer/prediction star

```mermaid
erDiagram
    FACT_CUSTOMER_PERIOD ||--|| DIM_DATE : "period cutoff"
    FACT_CUSTOMER_PERIOD ||--|| DIM_CUSTOMER : "customer"
    PREDICTION_CHURN_SCORE ||--|| DIM_DATE : "prediction date"
    PREDICTION_CHURN_SCORE ||--|| DIM_CUSTOMER : "customer"
    PREDICTION_DEMAND_FORECAST ||--|| DIM_DATE : "prediction/forecast date"
    PREDICTION_DEMAND_FORECAST ||--|| DIM_PRODUCT : "product"
    PREDICTION_INVENTORY_RECOMMENDATION ||--|| DIM_DATE : "prediction date"
    PREDICTION_INVENTORY_RECOMMENDATION ||--|| DIM_PRODUCT : "product"
    PREDICTION_INVENTORY_RECOMMENDATION ||--o| DIM_SUPPLIER : "supplier"
```
