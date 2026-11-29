"""Build a fresh smart_retail_dw warehouse from the existing processed inputs."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

from app.api.config import get_settings
from app.api.repository import WarehouseRepository

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = (
    "01_staging.sql", "02_dimensional.sql", "03_analytics.sql",
    "04_phase5_prediction_columns.sql",
)
LOADERS = (
    "scripts.load_phase5_churn_source", "scripts.load_phase6_sales",
    "scripts.load_phase7_inventory_data",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql-client", required=True)
    args = parser.parse_args()
    settings = get_settings()
    if settings.mysql_database != "smart_retail_dw":
        parser.error("The existing DDL requires MYSQL_DATABASE=smart_retail_dw.")
    repository = WarehouseRepository()
    existing = repository.fetch_one("""
        SELECT COUNT(*) AS present FROM information_schema.schemata
        WHERE schema_name=%s
    """, (settings.mysql_database,), use_database=False)
    if existing["present"]:
        parser.error("The target already contains smart_retail_dw. Use a fresh isolated MariaDB instance.")
    command = [
        args.mysql_client, "--no-defaults", "--protocol=TCP",
        "--host", settings.mysql_host, "--port", str(settings.mysql_port),
        "--user", settings.mysql_user,
    ]
    env = dict(os.environ, MYSQL_PWD=settings.mysql_password)
    for filename in SCHEMA:
        path = ROOT / "sql" / "phase3" / filename
        with path.open("rb") as schema:
            subprocess.run(command, stdin=schema, env=env, cwd=ROOT, check=True)
    for module in LOADERS:
        subprocess.run([sys.executable, "-m", module], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
