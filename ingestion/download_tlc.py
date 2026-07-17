"""
Ingestão da camada bronze — download dos parquet da NYC TLC.

Baixa os arquivos yellow_tripdata_YYYY-MM.parquet e grava na camada bronze
(filesystem, particionado por ano/mês). A carga é INCREMENTAL: competências
já baixadas com sucesso (registradas em bronze.ingestion_control) são puladas,
salvo uso de --force.

Uso (CLI):
    python -m ingestion.download_tlc --year 2025 --month 1
    python -m ingestion.download_tlc --year 2025 --months 1-7
    python -m ingestion.download_tlc --year 2025 --months 1,3,7 --force

Requer as dependências de ingestão (requirements.txt) e o Postgres no ar.
"""

import argparse
import logging
import os
import sys
import tempfile

import requests

try:
    import pyarrow.parquet as pq
except ImportError:  # pragma: no cover - dependência opcional para contagem
    pq = None

from . import config, ingestion_control

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("ingestion")

CHUNK_SIZE = 1 << 20  # 1 MiB
REQUEST_TIMEOUT = 120  # segundos


def _count_rows(path) -> int:
    """Conta linhas do parquet lendo apenas o rodapé (metadata), se pyarrow existir."""
    if pq is None:
        logger.warning("pyarrow não instalado — pulando contagem de linhas.")
        return -1
    return pq.ParquetFile(path).metadata.num_rows


def download_month(year: int, month: int, force: bool = False) -> bool:
    """
    Baixa uma competência para a bronze e registra o resultado no controle.

    Retorna True se o arquivo ficou disponível na bronze (baixado agora ou já
    presente), False em caso de falha.
    """
    url = config.source_url(year, month)
    dest = config.bronze_path(year, month)
    rel = config.relative_bronze_path(year, month)

    # --- Incremental: pula se já ingerido com sucesso ---
    if not force and ingestion_control.is_ingested(year, month):
        logger.info("Pulando %04d-%02d — já ingerido (use --force para rebaixar).", year, month)
        return True

    logger.info("Baixando %04d-%02d de %s", year, month, url)
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Baixa para arquivo temporário e só então move (evita parquet parcial na bronze)
    tmp_fd, tmp_name = tempfile.mkstemp(suffix=".parquet.part", dir=str(dest.parent))
    os.close(tmp_fd)
    try:
        with requests.get(url, stream=True, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status_code == 404:
                msg = "arquivo não disponível na TLC (404)"
                logger.error("Falha %04d-%02d: %s", year, month, msg)
                ingestion_control.record_failed(year, month, msg, source_url=url)
                return False
            resp.raise_for_status()
            with open(tmp_name, "wb") as fh:
                for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                    if chunk:
                        fh.write(chunk)

        rows = _count_rows(tmp_name)
        os.replace(tmp_name, dest)  # move atômico para o caminho final
        size_mb = dest.stat().st_size / (1024 * 1024)
        logger.info(
            "OK %04d-%02d — %.1f MB, %s linhas -> %s",
            year, month, size_mb, f"{rows:,}" if rows >= 0 else "?", rel,
        )
        ingestion_control.record_success(year, month, rows, rel, url)
        return True

    except requests.RequestException as exc:
        logger.error("Erro de rede em %04d-%02d: %s", year, month, exc)
        ingestion_control.record_failed(year, month, str(exc), source_url=url)
        return False
    finally:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)


def _parse_months(spec: str) -> list[int]:
    """Interpreta '1-7' (intervalo) ou '1,3,7' (lista) em uma lista de meses."""
    spec = spec.strip()
    if "-" in spec:
        start, end = spec.split("-", 1)
        return list(range(int(start), int(end) + 1))
    return [int(m) for m in spec.split(",") if m.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingestão TLC -> bronze (incremental).")
    parser.add_argument("--year", type=int, default=2025, help="Ano (default: 2025).")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--month", type=int, help="Mês único (1-12).")
    group.add_argument("--months", type=str, help="Intervalo '1-7' ou lista '1,3,7'.")
    parser.add_argument(
        "--force", action="store_true", help="Rebaixa mesmo se já ingerido."
    )
    args = parser.parse_args(argv)

    months = [args.month] if args.month else _parse_months(args.months)
    logger.info("Competências a processar: %s/%s", args.year, months)

    failures = 0
    for month in months:
        if not download_month(args.year, month, force=args.force):
            failures += 1

    logger.info("Concluído: %d/%d com sucesso.", len(months) - failures, len(months))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
