"""
Job PySpark — camada BRONZE -> SILVER.

Lê os parquet crus de uma competência (year/month) na bronze, normaliza e
tipa as colunas, deriva as colunas de negócio, aplica as regras de qualidade
(quality_rules) e grava em silver.trips no Postgres via JDBC.

Idempotência: antes de inserir, apaga as linhas da competência (source_month),
o que permite reprocessar um mês sem duplicar.

Execução (via cluster Spark, dentro dos containers):
    docker compose exec spark-master /opt/spark/bin/spark-submit \
        --master spark://spark-master:7077 \
        --packages org.postgresql:postgresql:42.7.4 \
        --conf spark.jars.ivy=/tmp/.ivy2 \
        /opt/spark-apps/jobs/bronze_to_silver.py --year 2025 --month 1
"""

import argparse
import os
import sys

# Permite importar quality_rules.py (em /opt/spark-apps) a partir de jobs/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

import quality_rules as qr

# Diretório da bronze visível dentro dos containers Spark (volume ./data)
BRONZE_ROOT = os.getenv("BRONZE_ROOT_CONTAINER", "/opt/data/bronze")
DATASET = "yellow_tripdata"

# Mapeamento das colunas originais (já em lowercase) -> snake_case da silver
RENAME_MAP = {
    "vendorid": "vendor_id",
    "ratecodeid": "ratecode_id",
    "pulocationid": "pu_location_id",
    "dolocationid": "do_location_id",
}

# Colunas monetárias / numéricas convertidas para double
DOUBLE_COLS = [
    "trip_distance", "fare_amount", "extra", "mta_tax", "tip_amount",
    "tolls_amount", "improvement_surcharge", "total_amount",
    "congestion_surcharge", "airport_fee",
]
INT_COLS = ["vendor_id", "passenger_count", "ratecode_id",
            "pu_location_id", "do_location_id", "payment_type"]

# Colunas finais gravadas em silver.trips (loaded_at usa DEFAULT do banco)
SILVER_COLUMNS = [
    "source_month", "vendor_id", "tpep_pickup_datetime", "tpep_dropoff_datetime",
    "passenger_count", "trip_distance", "ratecode_id", "store_and_fwd_flag",
    "pu_location_id", "do_location_id", "payment_type", "fare_amount", "extra",
    "mta_tax", "tip_amount", "tolls_amount", "improvement_surcharge",
    "total_amount", "congestion_surcharge", "airport_fee", "pickup_date",
    "pickup_year_month", "trip_duration_minutes", "is_valid_payment",
    "is_valid_trip", "invalid_reason",
]


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Job bronze -> silver (PySpark).")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--month", type=int, required=True)
    p.add_argument("--pg-host", default=os.getenv("POSTGRES_DW_HOST", "postgres-dw"))
    p.add_argument("--pg-port", default=os.getenv("POSTGRES_DW_PORT", "5432"))
    p.add_argument("--pg-db", default=os.getenv("POSTGRES_DW_DB", "taxi_dw"))
    p.add_argument("--pg-user", default=os.getenv("POSTGRES_DW_USER", "taxi"))
    p.add_argument("--pg-password", default=os.getenv("POSTGRES_DW_PASSWORD", "taxi"))
    return p.parse_args(argv)


def normalize_columns(df):
    """Lowercase em todas as colunas e renomeia para snake_case."""
    df = df.toDF(*[c.lower() for c in df.columns])
    for src, dst in RENAME_MAP.items():
        if src in df.columns:
            df = df.withColumnRenamed(src, dst)
    return df


def build_silver(df, source_month, payment_ref):
    """Aplica tipos, colunas de negócio, join de pagamento e regras de qualidade."""
    # Tipagem
    for c in INT_COLS:
        if c in df.columns:
            df = df.withColumn(c, F.col(c).cast("int"))
    for c in DOUBLE_COLS:
        if c in df.columns:
            df = df.withColumn(c, F.col(c).cast("double"))

    # Colunas de negócio
    df = (
        df.withColumn("source_month", F.lit(source_month))
        .withColumn("pickup_date", F.to_date("tpep_pickup_datetime"))
        .withColumn(
            "pickup_year_month",
            F.date_format("tpep_pickup_datetime", "yyyyMM").cast("int"),
        )
        .withColumn("trip_duration_minutes", qr.trip_duration_minutes_expr())
    )

    # Receita válida: join com a referência de pagamentos (broadcast: tabela pequena)
    df = df.join(F.broadcast(payment_ref), on="payment_type", how="left")
    df = df.withColumn("is_valid_payment", F.coalesce(F.col("is_valid_payment"), F.lit(False)))

    # Regras de qualidade
    df = df.withColumn("invalid_reason", qr.invalid_reason_expr())
    df = df.withColumn("is_valid_trip", qr.is_valid_trip_expr())

    return df.select(*SILVER_COLUMNS)


def delete_competency(spark, jdbc_url, user, password, source_month):
    """Apaga a competência em silver.trips (idempotência) usando JDBC via JVM."""
    jvm = spark.sparkContext._jvm
    conn = jvm.java.sql.DriverManager.getConnection(jdbc_url, user, password)
    try:
        stmt = conn.createStatement()
        deleted = stmt.executeUpdate(
            f"DELETE FROM silver.trips WHERE source_month = {int(source_month)}"
        )
        stmt.close()
        print(f"[silver] linhas removidas da competência {source_month}: {deleted}")
    finally:
        conn.close()


def main(argv=None):
    args = parse_args(argv)
    source_month = args.year * 100 + args.month
    path = f"{BRONZE_ROOT}/{DATASET}/year={args.year:04d}/month={args.month:02d}/"
    jdbc_url = f"jdbc:postgresql://{args.pg_host}:{args.pg_port}/{args.pg_db}"

    spark = (
        SparkSession.builder.appName(f"bronze_to_silver_{source_month}")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )

    print(f"[silver] lendo bronze: {path}")
    raw = normalize_columns(spark.read.parquet(path))

    # Referência de pagamentos (para is_valid_payment)
    payment_ref = (
        spark.read.format("jdbc")
        .option("url", jdbc_url)
        .option("dbtable", "bronze.payment_type")
        .option("user", args.pg_user)
        .option("password", args.pg_password)
        .option("driver", "org.postgresql.Driver")
        .load()
        .select("payment_type", "is_valid_payment")
    )

    silver = build_silver(raw, source_month, payment_ref)

    total = silver.count()
    validas = silver.filter(F.col("is_valid_trip")).count()
    print(f"[silver] competência {source_month}: {total} linhas | válidas={validas} | inválidas={total - validas}")

    # Idempotência: remove a competência antes de inserir
    delete_competency(spark, jdbc_url, args.pg_user, args.pg_password, source_month)

    (
        silver.write.format("jdbc")
        .option("url", jdbc_url)
        .option("dbtable", "silver.trips")
        .option("user", args.pg_user)
        .option("password", args.pg_password)
        .option("driver", "org.postgresql.Driver")
        .option("batchsize", 10000)
        .mode("append")
        .save()
    )
    print(f"[silver] gravação concluída em silver.trips ({total} linhas).")

    spark.stop()


if __name__ == "__main__":
    main()
