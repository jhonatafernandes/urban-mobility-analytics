"""Testes do parser de meses da CLI de ingestão."""

from ingestion.download_tlc import _parse_months


def test_parse_months_intervalo():
    assert _parse_months("1-7") == [1, 2, 3, 4, 5, 6, 7]


def test_parse_months_lista():
    assert _parse_months("1,3,7") == [1, 3, 7]


def test_parse_months_mes_unico_como_lista():
    assert _parse_months("5") == [5]


def test_parse_months_ignora_espacos():
    assert _parse_months(" 2 , 4 ") == [2, 4]
