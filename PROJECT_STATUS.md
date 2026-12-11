# Project Status

## Phase 0 — Verified setup

- Workspace: `C:\datawarehouse`
- Python: 3.14.5
- pip: 26.1.1
- Git: 2.55.0.windows.3
- Python virtual environment: `.venv` created
- MariaDB/MySQL: XAMPP MariaDB 10.4.32 executable detected at `C:\xampp\mysql\bin\mysql.exe`; not on `PATH`
- No MySQL/MariaDB service detected during the environment audit

## Phase 1 — Dataset profiling completed

- UCI and Olist source files profiled
- Olist selected as the primary source
- UCI retained as a separate analytical source
- Deliverables created under `docs/`
- Profiling scripts created under `scripts/`

## Phase 2 — Data integration and synthetic data engineering completed

- Fixed random seed: `20260228`
- Olist canonical customers, orders, items, products and payments created
- Canonical returns table intentionally empty because no Olist return observations were found
- 61,543 eligible customers and derived churn labels created
- 1,000 valid Olist products received synthetic supplier mappings
- 100 synthetic suppliers created
- 25,000 synthetic weekly inventory snapshots created
- 75,000 synthetic stock movements created
- 1,500 synthetic customer complaints created for valid Olist customers
- No UCI identifiers were mapped or joined

## Phase 2 validation results

- Overall pass: `true`
- Invalid order item source IDs: 0
- Invalid inventory product IDs: 0
- Invalid lead-time product IDs: 0
- Invalid complaint customer IDs: 0
- Inventory reconciliation errors: 0
- Inventory continuity errors: 0
- Negative inventory or movement quantities: 0
- Invalid synthetic-origin rows: 0
- UCI identifier columns in outputs: 0

## Files created or modified in Phase 2

- `scripts/phase2_integration.py`
- `scripts/validate_phase2_data.py`
- `docs/data_integration_design.md`
- `docs/data_generation_report.md`
- `artifacts/phase2_generation_report.json`
- `artifacts/phase2_validation.json`
- Canonical and synthetic CSV outputs under `data/processed/`

## Known limitations

- No final warehouse tables loaded
- No ML models trained
- Synthetic inventory, complaints, suppliers and movements are educational scenarios, not observed facts
- Churn inactivity is a label definition, not a verified real-world explanation
- No observed return records were found

## Phase 3 — MySQL warehouse design completed

- Staging, dimensional and analytics/prediction DDL scripts prepared under `sql/phase3/`
- Fact grains and conformed dimensions documented
- ER and star schemas documented under `docs/phase3/`
- Read-only OLAP sample queries prepared
- Schema source-column validation passed
- No MySQL DDL was executed
- No ETL implementation was created
- No database tables were loaded

## Phase 3 validation results

- Missing processed source files: 0
- Missing required Phase 2 columns: 0
- Missing DDL tables: 0
- Forbidden UCI identifier or placeholder tokens: 0
- Overall schema validation: `true`

## Phase 3 files created

- `sql/phase3/01_staging.sql`
- `sql/phase3/02_dimensional.sql`
- `sql/phase3/03_analytics.sql`
- `sql/phase3/OLAP_queries.sql`
- `docs/phase3/warehouse_schema_design.md`
- `docs/phase3/ER_STAR_DIAGRAMS.md`
- `docs/phase3/table_relationships_and_data_dictionary.md`
- `scripts/validate_phase3_schema.py`
- `artifacts/phase3_schema_validation.json`

## Phase 5 — Customer churn prediction completed

- Python 3.11 environment `.venv311` created with pinned data/ML packages
- XAMPP MariaDB started and approved warehouse schema applied
- MySQL source rows loaded: 96,096 customers, 61,543 period rows and 1,500 complaints
- Chronological training, validation and test splits used fixed seed `20260228`
- Baseline, Logistic Regression, Random Forest and Hist Gradient Boosting compared
- Hist Gradient Boosting selected by validation macro-F1
- Complete pipeline/model/feature schema/evaluation artifacts saved under `artifacts/churn/`
- Reloadable prediction module created
- 61,543 predictions stored in `prediction_churn_score`

## Verified test metrics

- Test ROC-AUC: `0.5597468526141695`
- Test macro-F1: `0.5131632121000251`
- Test balanced accuracy: `0.5133502376517606`
- Churn recall: `0.9886052372082831`
- Active/label-zero recall: `0.0380952380952381`
- Stored prediction rows: `61543`
- Unique prediction customers: `61543`
- Probability range: `0.111145` to `0.947840`

## Phase 5 files created

- `scripts/load_phase5_churn_source.py`
- `src/models/train_churn.py`
- `src/models/predict_churn.py`
- `artifacts/churn/churn_model.joblib`
- `artifacts/churn/feature_schema.json`
- `artifacts/churn/evaluation_report.json`
- `artifacts/churn/permutation_importance.json`
- `docs/phase5/churn_evaluation_report.md`
- `docs/phase5/prediction_usage.md`

## Known limitations

- Class imbalance remains severe: 404 label-zero versus 61,139 label-one period rows
- Active-customer recall is weak
- Complaint and return history is limited or absent
- Churn represents future inactivity rather than verified real-world intent
- The model is a decision-support artifact, not an explanation of causality

## Phase 7 — Inventory management and recommendations completed

- Synthetic suppliers, inventory snapshots and stock movements loaded into MySQL
- Rule-based inventory engine implemented
- Historical Olist sales fallback used because no approved Phase 6 demand forecast exists
- 1,000 simulated inventory recommendations generated
- Customer-retention summary generated from stored churn risk predictions
- Recommendations persisted in `prediction_inventory_recommendation`
- No purchase orders are automatically created

## Phase 7 validation results

- Unit tests: 10 passed
- Inventory recommendations: 1,000
- Negative recommendation quantities: 0
- Negative inventory positions: 0
- Synthetic-origin recommendation rows: 1,000
- Slow moving: 840
- Overstock: 159
- Healthy: 1
- Low stock: 0
- Stockout risk: 0

## Phase 7 files created

- `src/inventory/inventory_engine.py`
- `scripts/load_phase7_inventory_data.py`
- `scripts/persist_phase7_recommendations.py`
- `tests/test_phase7_inventory.py`
- `docs/phase7/inventory_recommendation_logic.md`
- `docs/phase7/phase7_validation_report.md`
- `artifacts/inventory/inventory_recommendations.csv`
- `artifacts/inventory/business_recommendations.csv`

## Known limitations

- Phase 6 approved demand forecasts are absent
- Synthetic inventory is not verified real-world stock
- Reserved quantity and outstanding purchase orders are unsupported and set to zero
- Supplier minimum order quantity and pack size are assumed to be 1
- No observed stockout events are claimed
- No observed return records or product-linked complaints exist

## Phase 8 — FastAPI backend completed

- Modular repository, service, schema and route modules created under `app/api/`
- Read-only REST endpoints added for dashboard, churn, demand, inventory, recommendations, sales and model evaluation
- CORS restricted to local development frontend origins
- Database credentials remain environment-based
- Pagination and validation added
- Missing demand forecasts return an empty paginated result without fake data
- 10 live endpoint tests passed against MariaDB

## Phase 8 files created

- `app/api/config.py`
- `app/api/repository.py`
- `app/api/schemas.py`
- `app/api/services.py`
- `app/api/main.py`
- `tests/test_phase8_api.py`
- `docs/phase8/api_overview.md`

## Verified example counts

- Delivered sales lines: 110197
- Delivered gross sales: 13221498.11
- Churn predictions: 61543
- High-risk customers: 12505
- Inventory recommendations: 1000
- Sales summary groups: 1273
- Demand forecasts: 0

## Known limitations

- No demand forecast endpoint rows exist until an approved Phase 6 forecast is stored
- Inventory records remain synthetic/derived
- No frontend is created
- The API does not expose raw Olist customer identifiers

## Next verified step

Phase 8 API tests passed. Await approval before starting the dashboard frontend or another approved phase.

## GitHub migration preparation — verified

- Phases 0–5 source implementation is ready for migration review.
- Virtual environments `.venv`, `.venv311` and `.venv312` are excluded by `.gitignore`.
- Raw and processed datasets are excluded from Git.
- Model and generated artifacts are excluded from Git.
- No real `.env`, private key, Kaggle credential or password file was found.
- Requirements use pinned verified Python 3.11 dependency versions.
- MariaDB database `smart_retail_dw` is approximately 150.64 MB and must be preserved separately.
- No Git remote was configured and no GitHub push was performed.

## Separate database backup command

Run from `C:\datawarehouse`:

```powershell
New-Item -ItemType Directory -Force 'C:\datawarehouse_backups' | Out-Null
& 'C:\xampp\mysql\bin\mysqldump.exe' -u root -p smart_retail_dw --routines --events --result-file='C:\datawarehouse_backups\smart_retail_dw_20261128.sql'
```

The backup is not committed to the repository. Store it outside the project with appropriate local or cloud backup protection.

## Migration next step

Review the final commit file list below and approve Git staging. No files have been staged or pushed.

## Windows restoration — verified 29 November 2026

- Workspace: `E:\datawarehouse`. Source baseline: commit `7dc5b8e`. The local Git remote is configured. The existing staged `.gitignore` change was preserved.
- Recreated the environment as `.venv311-restored` using Python 3.11.9 and the pinned requirements. `pip check` passed. Local database settings are in the ignored `.env`.
- Reconstructed `smart_retail_dw` from the transferred CSVs and saved churn model because the original dump was unavailable. MariaDB 10.4.32 uses an isolated data directory at `artifacts/local-mariadb` and listens on `127.0.0.1:33316`. The rebuilt database may have different generated keys and timestamps.
- Applied the three Phase 03 schema scripts and the Phase 05 prediction-column migration. Ran the Phase 05 churn, Phase 06 sales, and Phase 07 inventory loaders in that order. Reused the saved churn model, regenerated inventory exports for the rebuilt keys, and persisted the recommendations.
- Phase 02 data validation and Phase 03 schema validation passed. All 10 Phase 07 inventory tests and all 10 Phase 08 API tests passed against the restored setup.
- Verified 110,197 delivered sales lines, 13,221,498.11 in gross sales, 61,543 unique churn predictions, 12,505 high-risk customers, and 1,000 simulated inventory recommendations. The demand endpoint returned zero records, matching the historical Phase 08 baseline.
- Created the local reconstruction dump at `artifacts/smart_retail_dw_reconstructed.sql`. The original transferred inventory exports and validator reports are preserved under `artifacts/pre-restore`.
- Restored the original project rules from the transferred conversation. Phase 04 standalone ETL and Phase 06 forecasting remain open. Phase 09 has not started.

## Phase 09 — Dashboard verified

- Added the HTML, CSS, JavaScript and Chart.js dashboard at `/dashboard/`. It uses the same FastAPI origin and reads the local warehouse.
- Verified dashboard navigation, charts, customer risk filtering and pagination, category and product demand filters, inventory, recommendations, model health, responsive layout, and network-error recovery in headless Chrome.
- The 20 existing inventory and API tests passed. Direct HTTP checks confirmed the new dashboard endpoints return warehouse data.
- Observed sales display alongside the forecast empty state. Inventory figures remain synthetic, and days of cover use the historical sales proxy. Dataset health reports observed date coverage because ingestion timestamps are unavailable.
- Phase 04 standalone ETL and Phase 06 forecasting remain open. Phase 10 integration and Phase 11 reporting are pending.

## Final implementation and verification

- Phase 04 now has a fresh warehouse ETL entry point, verified on an isolated MariaDB instance. A repeat invocation refused the existing schema safely.
- Phase 06 now publishes four-week historical-cutoff sales forecasts. The four-week mean won validation MAE; 439 eligible products produced 1,756 persisted rows. Held-out MAE was 0.4320 units and WAPE 120.49%.
- Phase 10 removed post-cutoff synthetic complaint leakage from churn training and scoring. Churn-v2 replaced the previous batch and serves 61,543 scores. Test ROC AUC was 0.5397 and active recall was 0.0571. Churn test metrics and the forecast CSV reproduced on repeat runs.
- Phase 10 verified source regeneration, storage constraints, reconciliation, all 25 Python tests and all six dashboard sections in Chrome. See [the test report](docs/phase10_test_report.md).
- Phase 11 delivered the [academic project report](docs/academic_project_report.md) and [presentation and viva guide](docs/presentation_and_viva.md).
- The final local backup is `artifacts/smart_retail_dw_final.sql`. Inventory remains synthetic and uses the historical proxy for the October planning date. A local academic deployment is the completed scope.

## Phase 13 — Warehouse and ETL architecture strengthening

- Created an enhancement branch and a 72.91 MB backup of the primary warehouse.
- Applied Phase 13 DDL only to the isolated copy on port 33317.
- Added usable staging for Olist customers, orders, items, products, payments, sellers, locations and synthetic entities.
- Added seller, customer-location and seller-location relationships.
- Added a separate `fact_order_payment` fact at order/payment-sequence grain.
- Added ETL run, stage, rejection, data-quality and model-run metadata tables.
- Verified two unchanged full-refresh reruns with 110,197 sales facts and BRL 13,221,498.11 reconciled revenue.
- The primary warehouse port 33316 was not migrated.
- Incremental loading is not implemented.

## Premium dashboard integration — verified status

- Added the React, TypeScript and Vite dashboard in `frontend/`; the existing FastAPI backend and HTML dashboard remain in the repository.
- Added dashboard data endpoints and a non-persistent inventory scenario endpoint. Local startup scripts target the isolated Phase 13 database on port 33317.
- `npm run build` passed after the final UI/API changes. The minified JavaScript bundle is 778.17 kB and Vite reports its >500 kB chunk warning.
- A focused demand-window unit test passed. The full database-backed integration suite and browser acceptance workflow were not completed for this final integration.
- The first isolated port-33317 data directory logged InnoDB page corruption in `smart_retail_dw/etl_rejected_record`. With user approval, it was left intact and a separate `recovered-mariadb` directory was initialized and restored from the Phase 12 SQL backup; no original port-33316 data was modified.
- Reapplied the Phase 13 migration and reran full-refresh ETL on the recovered isolated database: 110,197 sales rows, BRL 13,221,498.11 revenue, 103,886 payment facts, 3,095 sellers, 17,318 locations, and zero rejected sales.
- All 33 Python tests passed against port 33317. Live API health, overview, warehouse, both OLAP selectors, and sales analytics returned HTTP 200. Valid stockout simulation returned `STOCKOUT_RISK`; the frontend returned HTTP 200.
- `npm run build` passed. Browser navigation was exercised across all nine sections at a 1280px viewport without horizontal overflow. The production bundle warning remains (778.17 kB minified JavaScript, over Vite's 500 kB advisory threshold).
- The startup script now uses `artifacts/phase13/recovered-mariadb`. Full interactive-browser acceptance and the wider Phase 13 edge-case matrix (e.g. failure rollback and repeated full refresh) remain future coverage; current successful API and warehouse checks do not imply those cases were tested.
