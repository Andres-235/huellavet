"""Conexiones PostgreSQL mediante psycopg 3."""
from __future__ import annotations

from typing import Any

import psycopg
from flask import current_app, has_app_context


def get_connection() -> psycopg.Connection[Any]:
    """Abre una conexión nueva usando la configuración Flask o el entorno."""
    if has_app_context():
        config = current_app.config
        database_url = config.get("DATABASE_URL")
        if database_url:
            return psycopg.connect(database_url)
        return psycopg.connect(
            host=config["DB_HOST"], port=config["DB_PORT"], dbname=config["DB_NAME"],
            user=config["DB_USER"], password=config["DB_PASSWORD"], sslmode=config["DB_SSLMODE"],
        )
    from app.config import Config
    if Config.DATABASE_URL:
        return psycopg.connect(Config.DATABASE_URL)
    return psycopg.connect(
        host=Config.DB_HOST, port=Config.DB_PORT, dbname=Config.DB_NAME,
        user=Config.DB_USER, password=Config.DB_PASSWORD, sslmode=Config.DB_SSLMODE,
    )
