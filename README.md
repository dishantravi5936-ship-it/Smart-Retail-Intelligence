# Smart Retail Intelligence

Smart Retail Intelligence is a modular retail business intelligence platform for MySQL, Python ETL, machine learning, inventory decision support, a FastAPI backend, and a web dashboard.

## Contributors

- Dishant
- Sujan

## Technology stack

- Python 3.11 for ML and backend development
- MariaDB/MySQL
- Pandas, NumPy, SciPy
- Scikit-learn
- FastAPI and Uvicorn
- Pydantic
- React, TypeScript, Vite, Tailwind CSS, TanStack Query/Table, Recharts and Lucide
- Existing HTML, CSS, JavaScript and Chart.js dashboard
- VS Code and Git

## Current verified scope

The project includes a warehouse ETL entry point, churn classifier, four-week observed-sales forecasting, simulated inventory analytics, FastAPI, the existing browser dashboard and a new React dashboard. See [Project Status](PROJECT_STATUS.md) for verification and remaining acceptance work. The premium dashboard's database-backed features require the isolated Phase 13 MariaDB instance on port 33317 to be healthy; its latest run found corruption in that isolated copy. The original port-33316 database was not changed.

## Data sources

- UCI Online Retail II — separate analytical source, CC BY 4.0
- Olist Brazilian E-Commerce — primary source, CC BY-NC-SA 4.0

UCI and Olist customer and product identifiers are never joined. Source datasets and generated data are excluded from Git and should remain outside source control or be restored through documented acquisition steps.

## Local setup

Run commands from the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv311-restored
& '.\.venv311-restored\Scripts\python.exe' -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set local MariaDB values in `.env` or export the corresponding `MYSQL_*` variables in PowerShell. Never commit `.env` or credentials.

On the restored laptop, select `.venv311-restored\Scripts\python.exe` as the VS Code interpreter. The project pins Python 3.11 dependencies and uses Connector/Python's pure-Python mode to avoid a native connector crash observed on Windows.

## Start services

Start the MariaDB instance containing `smart_retail_dw`, then run from the repository root:

For the recovered isolated Phase 13 MariaDB instance, start it with the following command if it is stopped:

```powershell
$dbData = (Resolve-Path 'artifacts/phase13/recovered-mariadb').Path
Start-Process -FilePath 'C:/xampp/mysql/bin/mysqld.exe' -ArgumentList '--no-defaults', '--basedir=C:/xampp/mysql', "--datadir=`"$dbData`"", '--port=33317', '--bind-address=127.0.0.1', '--innodb-use-native-aio=0' -WindowStyle Hidden
```

Start the API:

```powershell
& '.\.venv311-restored\Scripts\python.exe' -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000 --env-file .env
```

Swagger documentation is available at `http://127.0.0.1:8000/docs`.
The Phase 09 dashboard is available at `http://127.0.0.1:8000/dashboard/`.
FastAPI serves the dashboard and all its assets, including the pinned Chart.js build.

## Tests

```powershell
& '.\.venv311-restored\Scripts\python.exe' -c "from dotenv import load_dotenv; import unittest; load_dotenv(); unittest.main(module=None)" discover -s tests -v
```

## Project deliverables

- [End-to-end test report and reproducible checks](docs/phase10_test_report.md)
- [Academic report and architecture diagrams](docs/academic_project_report.md)
- [Presentation outline and viva guide](docs/presentation_and_viva.md)

For a fresh warehouse, follow the isolated build procedure in the test report. With the populated warehouse, regenerate the model outputs from the repository root:

```powershell
$python = '.\.venv311-restored\Scripts\python.exe'
$env:OMP_NUM_THREADS = '2'
& $python -c "from dotenv import load_dotenv; load_dotenv('.env'); from src.models.train_churn import main; main()"
& $python -c "from dotenv import load_dotenv; load_dotenv('.env'); from src.models.predict_churn import main; main()" --save-db
& $python -c "from dotenv import load_dotenv; load_dotenv('.env'); from src.models.forecast_demand import main; main()" --save-db
& $python -c "from dotenv import load_dotenv; load_dotenv('.env'); from src.inventory.inventory_engine import main; main()"
& $python -c "from dotenv import load_dotenv; load_dotenv('.env'); from scripts.persist_phase7_recommendations import main; main()"
```

These commands replace the corresponding local prediction batch and generated model or inventory artifacts. Stop on any error before running the next command.

## Phase 13 isolated warehouse ETL

Apply the Phase 13 migration and run a full staging-to-warehouse refresh only against an
isolated MariaDB target:

```powershell
$env:MYSQL_HOST = '127.0.0.1'
$env:MYSQL_PORT = '33317'
$env:MYSQL_DATABASE = 'smart_retail_dw'
$env:MYSQL_USER = 'root'
$env:MYSQL_PASSWORD = ''
& '.\.venv311-restored\Scripts\python.exe' -m scripts.phase13_warehouse_etl --load-mode FULL_REFRESH
```

Incremental mode is not implemented. The primary warehouse should not be migrated before
isolated tests are approved.

## Final one-command demo startup

From the repository root:

```powershell
& '.\scripts\start-smart-retail.ps1'
```

Open `http://127.0.0.1:5173/` for the premium React dashboard. The FastAPI
documentation is at `http://127.0.0.1:8000/docs`. Database-backed dashboard
features are unavailable until the isolated MariaDB instance is healthy.

Stop the application:

```powershell
& '.\scripts\stop-smart-retail.ps1'
```

The final demo configuration uses port `33317` and the isolated upgraded warehouse.

## Project rules

Follow `AI_PROJECT_RULES.md`. Verified progress is tracked in `PROJECT_STATUS.md`. Database dumps must be stored separately from GitHub.
