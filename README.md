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
- HTML, CSS, JavaScript and Chart.js
- VS Code and Git

## Current verified scope

The project currently contains verified work for Phases 0–5 and additional implemented warehouse/API artifacts. Phase 6 demand forecasting and the frontend are not approved complete phases.

## Data sources

- UCI Online Retail II — separate analytical source, CC BY 4.0
- Olist Brazilian E-Commerce — primary source, CC BY-NC-SA 4.0

UCI and Olist customer and product identifiers are never joined. Source datasets and generated data are excluded from Git and should remain outside source control or be restored through documented acquisition steps.

## Local setup

Run commands from `C:\datawarehouse`:

```powershell
py -3.11 -m venv .venv311
& '.\.venv311\Scripts\Activate.ps1'
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set local MariaDB values in `.env`. Never commit `.env` or credentials.

## Start services

Start XAMPP MariaDB, then run:

```powershell
Set-Location 'C:\datawarehouse'
& '.\.venv311\Scripts\python.exe' -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Swagger documentation is available at `http://127.0.0.1:8000/docs`.

## Tests

```powershell
Set-Location 'C:\datawarehouse'
& '.\.venv311\Scripts\python.exe' -m unittest tests.test_phase7_inventory -v
& '.\.venv311\Scripts\python.exe' -m unittest tests.test_phase8_api -v
```

## Project rules

Follow `AI_PROJECT_RULES.md`. Verified progress is tracked in `PROJECT_STATUS.md`. Database dumps must be stored separately from GitHub.
