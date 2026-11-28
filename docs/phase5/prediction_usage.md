# Phase 5 Prediction Usage

## Reload prediction

Run from `C:\datawarehouse` using Python 3.11:

```powershell
& '.\.venv311\Scripts\python.exe' src\models\predict_churn.py
```

To generate and store predictions:

```powershell
& '.\.venv311\Scripts\python.exe' src\models\predict_churn.py --save-db
```

## Prediction fields

- `canonical_customer_id`: namespaced Olist customer identity
- `churn_probability`: model probability
- `predicted_label`: 1 above the validation-tuned threshold, otherwise 0
- `risk_category`: LOW below 0.40, MEDIUM from 0.40 to below 0.70, HIGH from 0.70
- `prediction_timestamp`: UTC-naive timestamp recorded for this run
- `model_name`: `hist_gradient_boosting`
- `model_version`: `churn-v1`

Risk categories are operational bands, not calibrated population probabilities. The stored probability and threshold should be used for formal decisions.
