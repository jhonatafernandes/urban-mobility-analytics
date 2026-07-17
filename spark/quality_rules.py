"""
Regras de qualidade da camada silver.

As regras são expressas como *expressões de coluna* do Spark (Catalyst), o que
as torna:
- reutilizáveis (o job apenas as compõe);
- testáveis isoladamente;
- executadas de forma vetorizada (sem UDFs Python).

Regras de qualidade:
  1. DURATION_GT_6H            : duração > 6 horas  (possível anomalia)
  2. DISTANCE_GT_100MI         : distância > 100 milhas (possível anomalia)
  3. ZERO_DISTANCE             : distância <= 0 (corrida que não se moveu)
  4. NON_POSITIVE_DURATION     : duração <= 0 (dropoff antes/igual ao pickup)
  5. INVALID_PASSENGER_COUNT   : passageiros nulo ou <= 0
  6. NEGATIVE_TOTAL_AMOUNT     : total da corrida negativo
  7. NEGATIVE_FARE_AMOUNT      : tarifa-base negativa (estorno/disputa/erro)
  8. PICKUP_OUT_OF_COMPETENCE  : embarque em competência != à do arquivo de origem

A validade do PAGAMENTO (receita válida) é tratada à parte (is_valid_payment),
pois o enunciado separa "receita válida" de "viagem válida".
"""

from __future__ import annotations  # anotações lazy (compat. com Python 3.8 do Spark)

from pyspark.sql import Column
from pyspark.sql import functions as F

# Limiares das anomalias
DURATION_ANOMALY_MINUTES = 6 * 60   # 6 horas
DISTANCE_ANOMALY_MILES = 100


def trip_duration_minutes_expr(
    pickup_col: str = "tpep_pickup_datetime",
    dropoff_col: str = "tpep_dropoff_datetime",
) -> Column:
    """Duração da viagem em minutos (diferença de timestamps em segundos / 60).

    Os timestamps do parquet chegam como TIMESTAMP_NTZ; convertê-los para
    ``timestamp`` antes de ``long`` evita o erro de cast NTZ -> BIGINT.
    """
    return (
        F.col(dropoff_col).cast("timestamp").cast("long")
        - F.col(pickup_col).cast("timestamp").cast("long")
    ) / F.lit(60.0)


def quality_rules() -> list[tuple[Column, str]]:
    """
    Lista (condição -> código do motivo). A ordem define a ordem em invalid_reason.

    Construída dentro de uma função (lazy): expressões de coluna do Spark exigem
    uma sessão ativa, então não podem ser criadas no import do módulo.
    """
    return [
        (F.col("trip_duration_minutes") > DURATION_ANOMALY_MINUTES, "DURATION_GT_6H"),
        (F.col("trip_distance") > DISTANCE_ANOMALY_MILES, "DISTANCE_GT_100MI"),
        (F.col("trip_distance") <= 0, "ZERO_DISTANCE"),
        (F.col("trip_duration_minutes") <= 0, "NON_POSITIVE_DURATION"),
        (F.col("passenger_count").isNull() | (F.col("passenger_count") <= 0), "INVALID_PASSENGER_COUNT"),
        (F.col("total_amount") < 0, "NEGATIVE_TOTAL_AMOUNT"),
        (F.col("fare_amount") < 0, "NEGATIVE_FARE_AMOUNT"),
        # Coerência temporal: embarque fora da competência do arquivo de origem.
        # NULL-safe: se pickup_year_month for nulo, a comparação vira NULL e não marca.
        (F.col("pickup_year_month") != F.col("source_month"), "PICKUP_OUT_OF_COMPETENCE"),
    ]


def invalid_reason_expr() -> Column:
    """
    Concatena os motivos de invalidade em uma string separada por vírgula.
    Retorna NULL quando nenhuma regra dispara (viagem válida).
    """
    # concat_ws ignora os NULLs vindos dos when(cond) sem otherwise
    reasons = F.concat_ws(",", *[F.when(cond, F.lit(code)) for cond, code in quality_rules()])
    return F.when(reasons == "", None).otherwise(reasons)


def is_valid_trip_expr(invalid_reason_col: str = "invalid_reason") -> Column:
    """Viagem é válida quando não há nenhum motivo de invalidade."""
    return F.col(invalid_reason_col).isNull()
