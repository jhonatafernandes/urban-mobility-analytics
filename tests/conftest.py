"""Fixtures compartilhadas dos testes."""

import pytest


@pytest.fixture(scope="session")
def spark():
    """SparkSession local para os testes das regras de qualidade.

    Se o pyspark (ou o Java) não estiver disponível, os testes que usam esta
    fixture são automaticamente pulados.
    """
    pytest.importorskip("pyspark")
    from pyspark.sql import SparkSession

    session = (
        SparkSession.builder.master("local[1]")
        .appName("quality-rules-tests")
        .config("spark.sql.shuffle.partitions", "1")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    yield session
    session.stop()
