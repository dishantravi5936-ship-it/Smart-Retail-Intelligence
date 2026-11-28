from __future__ import annotations

import mysql.connector

from app.api.config import get_settings


class WarehouseRepository:
    def _connect(self):
        settings = get_settings()
        return mysql.connector.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            database=settings.mysql_database,
            user=settings.mysql_user,
            password=settings.mysql_password,
            connection_timeout=5,
        )

    def fetch_one(self, query: str, params: tuple = ()):
        connection = self._connect()
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(query, params)
            return cursor.fetchone()
        finally:
            cursor.close()
            connection.close()

    def fetch_all(self, query: str, params: tuple = ()):
        connection = self._connect()
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            connection.close()


def database_error_safe(action):
    def wrapper(*args, **kwargs):
        try:
            return action(*args, **kwargs)
        except (mysql.connector.Error, TimeoutError, OSError) as exc:
            raise RuntimeError("The warehouse database is unavailable") from exc
    return wrapper
