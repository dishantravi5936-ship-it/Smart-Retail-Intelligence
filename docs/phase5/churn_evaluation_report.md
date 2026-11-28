# Phase 5 Customer Churn Evaluation

## Reproducibility

- Random seed: `20260228`
- Runtime: Python 3.11, scikit-learn 1.3.2
- Source: MySQL `fact_customer_period`, `dim_customer` and `fact_complaint`
- Total period rows: 61,543
- Split method: chronological 70% train, 15% validation and 15% test
- Customer overlap across splits: none

## Label and leakage controls

- Observation window: 2017-04-30 through 2018-04-29
- Future label window: 2018-04-30 through 2018-07-29
- Label 1: no delivered Olist purchase in the future window
- Label 0: at least one delivered purchase in the future window
- `followup_delivered_order_count` was excluded from features

## Features

- Purchase frequency
- Recency in days
- Monetary value
- Average order value
- Purchase span
- Synthetic complaint count
- Return count (observed count is zero because no source return facts exist)
- Customer state

## Class imbalance

- 404 active/label-zero rows
- 61,139 churn/label-one rows
- Class-weight handling was used for Logistic Regression, Random Forest and Gradient Boosting

## Validation comparison

| Model | Macro-F1 | Balanced accuracy | ROC-AUC | Active recall |
|---|---:|---:|---:|---:|
| Most-frequent baseline | 0.4983 | 0.5000 | 0.5000 | 0.0000 |
| Logistic Regression | 0.5376 | 0.5361 | 0.5164 | 0.0781 |
| Random Forest | 0.5098 | 0.5068 | 0.5592 | 0.0156 |
| Hist Gradient Boosting | 0.5484 | 0.5443 | 0.5442 | 0.0938 |

The Hist Gradient Boosting model was selected using validation macro-F1.

## Test metrics

- Macro-F1: 0.5132
- Balanced accuracy: 0.5134
- ROC-AUC: 0.5597
- Churn precision: 0.9889
- Churn recall: 0.9886
- Active precision: 0.0370
- Active recall: 0.0381
- Confusion matrix: `[[4, 101], [104, 9023]]`

The class imbalance makes accuracy misleading. Performance for the minority label-zero class remains weak.

## Permutation importance

Test-set permutation importance, measured as mean ROC-AUC decrease:

1. Monetary value: 0.0724
2. Purchase frequency: 0.0509
3. State: 0.0207
4. Purchase span: 0.0044
5. Complaint count: 0.0008

Recency and observed returns showed zero importance in this run. Average order value had negative importance and should not be interpreted as a harmful causal effect.

## Limitations

- Churn is defined as future inactivity, not verified cancellation or exit intent.
- The 404/61,139 class imbalance is severe.
- Complaint and return features are limited or synthetic/absent.
- The test ROC-AUC is near weak discrimination rather than strong ranking performance.
- State is categorical and may capture historical sampling differences, not true causal churn drivers.
- The model is unsuitable for claiming individual customer reasons for churn without calibrated and business-validated thresholds.

## Artifacts

- `artifacts/churn/churn_model.joblib`
- `artifacts/churn/evaluation_report.json`
- `artifacts/churn/feature_schema.json`
- `artifacts/churn/permutation_importance.json`
