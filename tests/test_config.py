"""Testes das funções auxiliares de configuração da ingestão (sem I/O)."""

from ingestion import config


def test_file_name_formata_com_zero_a_esquerda():
    assert config.file_name(2025, 1) == "yellow_tripdata_2025-01.parquet"
    assert config.file_name(2025, 12) == "yellow_tripdata_2025-12.parquet"


def test_source_url_usa_base_url():
    url = config.source_url(2025, 7)
    assert url.endswith("/yellow_tripdata_2025-07.parquet")
    assert url.startswith("http")


def test_bronze_path_particionado_por_ano_mes():
    p = config.bronze_path(2025, 3).as_posix()
    assert "year=2025" in p
    assert "month=03" in p
    assert p.endswith("yellow_tripdata_2025-03.parquet")


def test_relative_bronze_path_e_relativo_ao_projeto():
    rel = config.relative_bronze_path(2025, 3)
    assert rel.startswith("data/bronze/")
    assert not rel.startswith("/")
