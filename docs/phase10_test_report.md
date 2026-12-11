# Phase 10 end-to-end test report

Verified on 29 November 2026 from the repository root on Windows. The final application was tested with Python 3.11.9, MariaDB 10.4.32 on local port 33316, FastAPI, and headless Chrome. A separate instance on port 33317 held the fresh-build verification database.

## Results

- **Source ingestion and transformation passed.** Reran Phase 02 from raw Olist inputs into an isolated output directory. The regenerated outputs passed identifier, inventory continuity, adjustment, non-negativity, and provenance checks. The live source files stayed in place.
- **Schema and ETL passed.** The Phase 03 validator reported zero missing sources, columns, and tables. The fresh-build command applied the schema and loaded 110,197 delivered sales lines, 25,000 synthetic inventory snapshots and 75,000 synthetic movements. A second invocation refused the existing schema and the sales count stayed at 110,197.
- **Warehouse checks passed.** The sales calendar, product and customer joins had zero missing references; 25,000 snapshots reconciled using opening plus receipts minus sales and adjustment losses. MariaDB rejected an invalid product key (1452) and a duplicate sales line (1062) in rollback-only tests. Gross sales reconciled to BRL 13,221,498.11.
- **Churn audit passed after correction.** All 1,500 synthetic complaints were later than the original observation end. The old query included them. Training and scoring now enforce the cutoff, and churn-v2 replaced the compromised v1 scores in the historical scoring batch. A second fit reproduced the held-out metrics. The saved model loaded and stored 61,543 scores for 61,543 customers, with no out-of-range probabilities or duplicate scoring keys.
- **Forecast audit passed.** Training features exclude target weeks, and product eligibility uses training data. The persisted bundle was reloaded before generating 1,756 predictions for 439 products. A second run produced an identical forecast CSV and replaced the published rows without duplicate product/week/version keys.
- **Inventory passed.** The engine regenerated 1,000 synthetic outputs with 840 slow-moving, 159 overstock, and 1 healthy. Inventory continued to use the historical proxy for its October planning date.
- **API and dashboard passed.** All 25 Python tests passed, including FastAPI error handling and relational constraints. Chrome exercised all six views, charts, customer risk and demand filters, pagination, populated and empty demand states, a 390-pixel layout, and refresh after blocking API requests.
- **Configuration and restart passed.** Restarted Uvicorn and MariaDB, then verified the API and the persistence of all 1,756 unique forecast rows. The sandbox blocked MariaDB from reopening its InnoDB data file on the first attempt. The restart succeeded outside the sandbox. The actual environment file, model artifacts, and warehouse dumps are ignored by Git.
- **Backup created.** The post-integration database dump is at `artifacts/smart_retail_dw_final.sql`. Earlier churn artifacts and the original reconstruction dump remain available for comparison. The new dump was created successfully; it was not separately restored as part of this test run.

## Reproduce the checks

Run from the repository root with the restored environment and configured warehouse:

```powershell
$python = '.\.venv311-restored\Scripts\python.exe'
$env:OMP_NUM_THREADS = '2'
& $python scripts/validate_phase3_schema.py
& $python -c "from dotenv import load_dotenv; load_dotenv('.env'); import unittest; unittest.main(module=None)" discover -s tests -v
```

Repeat Phase 02 without writing to the working dataset:

```powershell
& $python -c "from pathlib import Path; from scripts import phase2_integration as ingest, validate_phase2_data as verify; scratch=Path('artifacts/phase10-ingestion'); ingest.OUT=scratch/'processed'; ingest.ARTIFACTS=scratch; ingest.main(); verify.PROCESSED=ingest.OUT; verify.ARTIFACTS=scratch; verify.main()"
```

For fresh ETL, start a separate empty MariaDB instance, export its `MYSQL_*` settings, and run the command below. This command requires a fresh target and the processed CSVs.

```powershell
& $python -m scripts.build_warehouse --mysql-client C:/xampp/mysql/bin/mysql.exe
```

For browser QA, start the application at 127.0.0.1:8000 and run an isolated headless Chrome session. The test uses Node's built-in WebSocket client and Chrome's local debugging endpoint:

```powershell
Start-Process -FilePath 'C:/Program Files/Google/Chrome/Application/chrome.exe' -ArgumentList '--headless=new','--remote-debugging-port=9227',"--user-data-dir=$PWD/artifacts/browser-qa",'about:blank' -WindowStyle Hidden
node tests/phase10_browser.mjs
```

See the [academic report](academic_project_report.md) for metrics, method and caveats.

## Retained limitations

The public dataset lacks observed inventory, returns, inbound purchase orders, and unrestricted demand. Forecasts cover a subset of products and have high error relative to total units. The churn classifier performs weakly on active customers and has only one scoring cohort. The fresh ETL loader commits batches and is designed for an empty isolated instance. If a partial run fails, rebuild in another fresh instance or restore an approved backup. Production deployment, live feeds, and monitoring were outside this test scope.

## Follow-up verification

After the Windows connector fix, both saved models were replayed read-only against the populated warehouse. All 61,543 churn scores and 1,756 forecasts matched storage at database precision. The dependency check, data and schema validators, and six-section browser test passed.

Raw ingestion regenerated the dataset in a scratch directory and passed validation. A fresh MariaDB instance on port 33318 verified the pure-Python ETL connections with 110,197 sales lines, 61,543 customer periods, 25,000 inventory snapshots, and 75,000 movement rows.

The follow-up found that the health endpoint returned HTTP 200 when the warehouse was unreachable. It now probes the database and returns HTTP 503 on a connection failure. A test checks both health and dashboard behavior during an outage. All 26 Python tests passed, and an unreachable-port check independently confirmed HTTP 503.

The demand experiment used 101 complete weeks across the historical sales calendar. The 439 qualifying products and 77 training weeks provided 26,779 overlapping product-origin training examples for each fitted candidate. Each origin has four weekly targets. Validation and test each span 12 later weeks. The four-week moving average selected by validation requires no fitted weights. The final churn model was refit on 52,311 development customers after candidate selection, with 9,232 reserved for testing.
