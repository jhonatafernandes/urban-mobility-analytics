"""
DAG do pipeline Urban Mobility Analytics (arquitetura medalhão).

Encadeia as três etapas construídas:

    download (Python)  ->  silver (PySpark)  ->  gold (dbt)

- download: reusa o módulo de ingestão (baixa o parquet do mês para a bronze).
- silver  : dispara o job PySpark no cluster Spark via `docker exec spark-submit`.
- gold    : roda `dbt run` + `dbt test` incremental (só a competência) e atualiza a MV.

A competência (year/month) é parametrizável no trigger (params), permitindo
reprocessar qualquer mês. Todas as etapas são idempotentes.
"""

from __future__ import annotations

import pendulum
from airflow.models.dag import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

# --- Parâmetros de conexão do Spark/Postgres (dentro da rede do compose) ---
SPARK_MASTER_CONTAINER = "uma-spark-master"
SPARK_SUBMIT = "/opt/spark/bin/spark-submit"
SPARK_JOB = "/opt/spark-apps/jobs/bronze_to_silver.py"
POSTGRES_JDBC_PACKAGE = "org.postgresql:postgresql:42.7.4"
DBT_PROJECT_DIR = "/opt/airflow/dbt/taxi_analytics"
DBT_BIN = "/home/airflow/dbt-venv/bin/dbt"  # dbt isolado em virtualenv


def _download(**context):
    """Baixa a competência para a bronze reusando o módulo de ingestão."""
    import sys

    sys.path.insert(0, "/opt/airflow")  # torna o pacote `ingestion` importável
    from ingestion.download_tlc import download_month

    year = int(context["params"]["year"])
    month = int(context["params"]["month"])
    if not download_month(year, month):
        raise RuntimeError(f"Falha ao baixar a competência {year}-{month:02d}")


default_args = {
    "owner": "data-eng",
    "retries": 1,
    "retry_delay": pendulum.duration(minutes=5),
}

with DAG(
    dag_id="taxi_pipeline",
    description="Pipeline medalhão: download -> silver (Spark) -> gold (dbt)",
    default_args=default_args,
    schedule="@weekly",
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=["nyc-tlc", "medallion"],
    params={"year": 2025, "month": 1},
) as dag:

    # 1) Bronze — download do parquet do mês
    download = PythonOperator(
        task_id="download_bronze",
        python_callable=_download,
    )

    # 2) Silver — job PySpark no cluster (via docker exec no spark-master)
    silver = BashOperator(
        task_id="process_silver",
        bash_command=(
            f"docker exec {SPARK_MASTER_CONTAINER} {SPARK_SUBMIT} "
            "--master spark://spark-master:7077 "
            f"--packages {POSTGRES_JDBC_PACKAGE} "
            "--conf spark.jars.ivy=/tmp/.ivy2 "
            f"{SPARK_JOB} "
            "--year {{ params.year }} --month {{ params.month }}"
        ),
    )

    # 3) Gold — dbt run + test (processa só a competência do run e atualiza a MV).
    #    A var `competencia` (yyyymm) faz o fato e as dimensões serem incrementais.
    #    Concatenação (não f-string) para não escapar as chaves do JSON de --vars.
    gold = BashOperator(
        task_id="process_gold",
        bash_command=(
            "cd " + DBT_PROJECT_DIR + " && "
            + DBT_BIN + " run --profiles-dir . "
            "--vars '{\"competencia\": {{ params.year * 100 + params.month }}}' && "
            + DBT_BIN + " test --profiles-dir ."
        ),
    )

    download >> silver >> gold
