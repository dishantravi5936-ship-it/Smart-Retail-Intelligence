from __future__ import annotations

import mysql.connector

from app.api.config import get_settings


class WarehouseRepository:
    def connect(self, *, use_database: bool = True):
        settings = get_settings()
        return mysql.connector.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            database=settings.mysql_database if use_database else None,
            user=settings.mysql_user,
            password=settings.mysql_password,
            connection_timeout=5,
            use_pure=True,
        )

    def fetch_one(self, query: str, params: tuple = (), *, use_database: bool = True):
        with self.connect(use_database=use_database) as connection, connection.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return cursor.fetchone()

    def fetch_all(self, query: str, params: tuple = ()):
        with self.connect() as connection, connection.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()


def database_error_safe(action):
    def wrapper(*args, **kwargs):
        try:
            return action(*args, **kwargs)
        except (mysql.connector.Error, TimeoutError, OSError) as exc:
            raise RuntimeError("The warehouse database is unavailable") from exc
    return wrapper
