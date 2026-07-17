"""Testes das regras de qualidade da silver (executam com PySpark).

O módulo inteiro é pulado se o pyspark não estiver instalado.
"""

import pytest

pytest.importorskip("pyspark")

from pyspark.sql import functions as F
from pyspark.sql import types as T

import quality_rules as qr

# Schema das colunas usadas pelas regras
_SCHEMA = T.StructType([
    T.StructField("trip_duration_minutes", T.DoubleType()),
    T.StructField("trip_distance", T.DoubleType()),
    T.StructField("passenger_count", T.IntegerType()),
    T.StructField("total_amount", T.DoubleType()),
    T.StructField("fare_amount", T.DoubleType()),
    T.StructField("pickup_year_month", T.IntegerType()),
    T.StructField("source_month", T.IntegerType()),
])


def _evaluate(
    spark,
    duration,
    distance,
    passengers,
    total,
    fare=10.0,
    pickup_year_month=202501,
    source_month=202501,
):
    """Roda as regras sobre uma única linha e devolve (invalid_reason, is_valid_trip).

    Os parâmetros extras (fare/pickup_year_month/source_month) têm defaults
    *válidos*, de modo que os testes antigos continuam exercitando só a sua regra.
    """
    df = spark.createDataFrame(
        [(duration, distance, passengers, total, fare, pickup_year_month, source_month)],
        _SCHEMA,
    )
    row = (
        df.withColumn("invalid_reason", qr.invalid_reason_expr())
        .withColumn("is_valid_trip", qr.is_valid_trip_expr())
        .collect()[0]
    )
    return row["invalid_reason"], row["is_valid_trip"]


def test_corrida_valida(spark):
    reason, valid = _evaluate(spark, 10.0, 2.0, 1, 20.0)
    assert reason is None
    assert valid is True


def test_duracao_acima_6h(spark):
    reason, valid = _evaluate(spark, 400.0, 2.0, 1, 20.0)
    assert reason == "DURATION_GT_6H"
    assert valid is False


def test_distancia_acima_100mi(spark):
    reason, valid = _evaluate(spark, 10.0, 150.0, 1, 20.0)
    assert reason == "DISTANCE_GT_100MI"
    assert valid is False


def test_duracao_nao_positiva(spark):
    reason, valid = _evaluate(spark, 0.0, 2.0, 1, 20.0)
    assert reason == "NON_POSITIVE_DURATION"
    assert valid is False


def test_passageiros_nulo(spark):
    reason, valid = _evaluate(spark, 10.0, 2.0, None, 20.0)
    assert reason == "INVALID_PASSENGER_COUNT"
    assert valid is False


def test_passageiros_zero(spark):
    reason, valid = _evaluate(spark, 10.0, 2.0, 0, 20.0)
    assert reason == "INVALID_PASSENGER_COUNT"
    assert valid is False


def test_total_negativo(spark):
    reason, valid = _evaluate(spark, 10.0, 2.0, 1, -5.0)
    assert reason == "NEGATIVE_TOTAL_AMOUNT"
    assert valid is False


def test_distancia_zero(spark):
    reason, valid = _evaluate(spark, 10.0, 0.0, 1, 20.0)
    assert reason == "ZERO_DISTANCE"
    assert valid is False


def test_distancia_negativa(spark):
    reason, valid = _evaluate(spark, 10.0, -1.0, 1, 20.0)
    assert reason == "ZERO_DISTANCE"
    assert valid is False


def test_fare_amount_negativo(spark):
    reason, valid = _evaluate(spark, 10.0, 2.0, 1, 20.0, fare=-3.0)
    assert reason == "NEGATIVE_FARE_AMOUNT"
    assert valid is False


def test_pickup_fora_da_competencia(spark):
    reason, valid = _evaluate(
        spark, 10.0, 2.0, 1, 20.0, pickup_year_month=202412, source_month=202501
    )
    assert reason == "PICKUP_OUT_OF_COMPETENCE"
    assert valid is False


def test_pickup_year_month_nulo_nao_marca(spark):
    # NULL-safe: pickup nulo não deve inventar motivo de competência.
    reason, valid = _evaluate(
        spark, 10.0, 2.0, 1, 20.0, pickup_year_month=None, source_month=202501
    )
    assert reason is None
    assert valid is True


def test_multiplos_motivos_concatenados(spark):
    reason, valid = _evaluate(spark, 500.0, 2.0, 1, -5.0)
    assert reason == "DURATION_GT_6H,NEGATIVE_TOTAL_AMOUNT"
    assert valid is False


def test_trip_duration_minutes_expr(spark):
    df = spark.createDataFrame(
        [("2025-01-01 10:00:00", "2025-01-01 10:30:00")],
        ["tpep_pickup_datetime", "tpep_dropoff_datetime"],
    ).select(
        F.to_timestamp("tpep_pickup_datetime").alias("tpep_pickup_datetime"),
        F.to_timestamp("tpep_dropoff_datetime").alias("tpep_dropoff_datetime"),
    )
    dur = df.withColumn("dur", qr.trip_duration_minutes_expr()).collect()[0]["dur"]
    assert dur == 30.0
