"""
Fábrica de conexões **somente-leitura** com o Data Warehouse (psycopg v3).

Reutiliza `ingestion.config.DB_CONFIG` (host/porta/db/usuário/senha já resolvidos
para localhost ou para o container `postgres-dw`). Toda conexão é aberta em modo
read-only na própria sessão do Postgres — qualquer INSERT/UPDATE/DELETE/DDL falha
no servidor, garantindo que o agente jamais altere o projeto/dados existentes.

Usa psycopg v3 com `dict_row` porque é o driver esperado pelo `PostgresTools` do Agno.
"""

from __future__ import annotations

import psycopg
from psycopg.rows import dict_row

from ingestion import config

# Força a sessão em somente-leitura no servidor (independe da boa vontade da lib/LLM).
_READONLY_OPTIONS = "-c default_transaction_read_only=on"


def get_readonly_connection() -> "psycopg.Connection":
    """Abre uma nova conexão psycopg v3 em modo somente-leitura com o DW (schema gold)."""
    cfg = config.DB_CONFIG  # chaves: host, port, dbname, user, password
    conn = psycopg.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["dbname"],
        user=cfg["user"],
        password=cfg["password"],
        options=_READONLY_OPTIONS,
        row_factory=dict_row,
        autocommit=True,
    )
    # Reforço: marca a conexão como read-only (SET SESSION CHARACTERISTICS).
    conn.read_only = True
    return conn
