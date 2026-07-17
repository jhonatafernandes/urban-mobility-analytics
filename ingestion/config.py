"""
Configuração central da ingestão.

Lê variáveis do .env (quando presente) e expõe:
- parâmetros do dataset e da URL de origem na TLC;
- caminho da camada bronze (particionado por ano/mês);
- credenciais de conexão com o Data Warehouse (Postgres).

As conexões usam variáveis de ambiente para funcionar tanto localmente
(host = localhost, porta publicada) quanto dentro de containers
(host = postgres-dw), sem alterar código.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Raiz do projeto = diretório pai de ingestion/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Carrega o .env da raiz do projeto, se existir (não sobrescreve env já definido)
load_dotenv(PROJECT_ROOT / ".env")

# --- Dataset / origem ---------------------------------------------------------
DATASET = os.getenv("TLC_DATASET", "yellow_tripdata")
# CDN oficial de onde a TLC serve os arquivos parquet
BASE_URL = os.getenv(
    "TLC_BASE_URL", "https://d37ci6vzurychx.cloudfront.net/trip-data"
)

# --- Camada bronze (filesystem) ----------------------------------------------
BRONZE_ROOT = Path(os.getenv("BRONZE_ROOT", str(PROJECT_ROOT / "data" / "bronze")))

# --- Conexão com o Data Warehouse (Postgres) ---------------------------------
DB_CONFIG = {
    "host": os.getenv("POSTGRES_DW_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_DW_PORT", "5432")),
    "dbname": os.getenv("POSTGRES_DW_DB", "taxi_dw"),
    "user": os.getenv("POSTGRES_DW_USER", "taxi"),
    "password": os.getenv("POSTGRES_DW_PASSWORD", "taxi"),
}


def file_name(year: int, month: int) -> str:
    """Nome do arquivo parquet: yellow_tripdata_YYYY-MM.parquet."""
    return f"{DATASET}_{year:04d}-{month:02d}.parquet"


def source_url(year: int, month: int) -> str:
    """URL completa do arquivo na TLC."""
    return f"{BASE_URL}/{file_name(year, month)}"


def bronze_dir(year: int, month: int) -> Path:
    """Diretório particionado da bronze para a competência."""
    return BRONZE_ROOT / DATASET / f"year={year:04d}" / f"month={month:02d}"


def bronze_path(year: int, month: int) -> Path:
    """Caminho absoluto do parquet na bronze."""
    return bronze_dir(year, month) / file_name(year, month)


def relative_bronze_path(year: int, month: int) -> str:
    """Caminho do parquet relativo à raiz do projeto (para registrar no controle)."""
    return str(bronze_path(year, month).relative_to(PROJECT_ROOT).as_posix())
