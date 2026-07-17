"""
Controle de ingestão (carga incremental).

Encapsula o acesso à tabela bronze.ingestion_control, permitindo:
- verificar se uma competência já foi ingerida com sucesso (is_ingested);
- registrar sucesso ou falha de cada execução (upsert por dataset/ano/mês).

Isso é o que torna a ingestão idempotente: meses já baixados são pulados.
"""

import logging
from contextlib import contextmanager

import psycopg2

from . import config

logger = logging.getLogger(__name__)

STATUS_SUCCESS = "SUCCESS"
STATUS_FAILED = "FAILED"


@contextmanager
def get_connection():
    """Context manager de conexão psycopg2 com o Data Warehouse."""
    conn = psycopg2.connect(**config.DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()


def is_ingested(year: int, month: int, dataset: str = config.DATASET) -> bool:
    """Retorna True se a competência já foi ingerida com status SUCCESS."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1 FROM bronze.ingestion_control
            WHERE dataset = %s AND year = %s AND month = %s
              AND status = %s
            """,
            (dataset, year, month, STATUS_SUCCESS),
        )
        return cur.fetchone() is not None


def _upsert(
    year: int,
    month: int,
    status: str,
    dataset: str,
    row_count: int | None,
    file_path: str | None,
    source_url: str | None,
    message: str | None,
) -> None:
    """Insere/atualiza o registro de controle da competência."""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO bronze.ingestion_control
                (dataset, year, month, status, row_count, file_path, source_url, message, ingested_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, now())
            ON CONFLICT (dataset, year, month) DO UPDATE SET
                status      = EXCLUDED.status,
                row_count   = EXCLUDED.row_count,
                file_path   = EXCLUDED.file_path,
                source_url  = EXCLUDED.source_url,
                message     = EXCLUDED.message,
                ingested_at = now()
            """,
            (dataset, year, month, status, row_count, file_path, source_url, message),
        )
        conn.commit()


def record_success(
    year: int,
    month: int,
    row_count: int,
    file_path: str,
    source_url: str,
    dataset: str = config.DATASET,
) -> None:
    """Registra ingestão bem-sucedida."""
    _upsert(year, month, STATUS_SUCCESS, dataset, row_count, file_path, source_url, None)
    logger.info(
        "Controle atualizado: %s %04d-%02d SUCCESS (%s linhas)",
        dataset, year, month, f"{row_count:,}",
    )


def record_failed(
    year: int,
    month: int,
    message: str,
    source_url: str | None = None,
    dataset: str = config.DATASET,
) -> None:
    """Registra falha na ingestão."""
    _upsert(year, month, STATUS_FAILED, dataset, None, None, source_url, message)
    logger.warning("Controle atualizado: %s %04d-%02d FAILED — %s", dataset, year, month, message)
