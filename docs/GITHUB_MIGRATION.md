# GitHub Migration Preparation

## Repository scope

Do not commit virtual environments, raw datasets, processed datasets, model artifacts, logs or database backups. These are reproducible or large local artifacts.

## Source files prepared for GitHub

The final commit candidate includes project source code, SQL scripts, tests and documentation. Generated CSV, JSON, Joblib and database dump files remain excluded.

## Credentials

- Commit `.env.example` only.
- Never commit `.env`.
- Database credentials must come from environment variables.
- No real credential file was found during migration preparation.

## File-size findings

- Largest raw file: `olist_geolocation_dataset.csv`, approximately 61.3 MB.
- UCI ZIP/XLSX copies: approximately 45.6 MB each.
- No source file found above GitHub's 100 MB hard limit.
- The 61.3 MB Olist CSV exceeds GitHub's 50 MB recommended limit and is excluded.
- The churn model Joblib file is approximately 111 KB and is excluded as a generated artifact.

## Database backup

Create a backup outside the Git repository before migration:

```powershell
New-Item -ItemType Directory -Force 'C:\datawarehouse_backups' | Out-Null
& 'C:\xampp\mysql\bin\mysqldump.exe' -u root -p smart_retail_dw --routines --events --result-file='C:\datawarehouse_backups\smart_retail_dw_20261128.sql'
```

The estimated warehouse data size is 150.64 MB. Keep the SQL dump separate from source control and restore it on the destination laptop after reproducing the DDL and environment.

## Push status

No Git remote is configured. No staging or push has occurred.
