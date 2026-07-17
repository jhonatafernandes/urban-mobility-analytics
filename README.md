# Urban Mobility Analytics — Pipeline de Dados NYC TLC

Pipeline de dados **end-to-end** sobre a base pública **NYC TLC Yellow Taxi**,
seguindo a **arquitetura medalhão** (bronze → silver → gold), com **Python,
PySpark, PostgreSQL, dbt e Airflow**, tudo orquestrado em **Docker Compose**.

> Empresa fictícia *Urban Mobility Analytics*: baixar corridas de táxi, tratar
> inconsistências, carregar em PostgreSQL, modelar com dbt e orquestrar com Airflow.

---

## Arquitetura

```
                 ┌─────────────────────────────────────────────────────────┐
                 │                     AIRFLOW (orquestração)              │
                 │   download → silver (Spark) → gold (dbt) + refresh MV    │
                 └─────────────────────────────────────────────────────────┘
                          │                │                    │
                          ▼                ▼                    ▼
  NYC TLC   ──Python──►  BRONZE       ──PySpark──►  SILVER   ──dbt──►  GOLD
 (parquet web)          (filesystem)               (Postgres)         (Postgres)
                        data/bronze/               schema silver      schema gold
                        *.parquet                  (limpo + regras)   (fatos/dims + MV)
```

- **Bronze** — arquivos `.parquet` crus baixados da TLC, no filesystem, particionados por competência.
- **Silver** — dados consolidados e tratados (regras de qualidade + colunas de negócio) no PostgreSQL, gerados por PySpark.
- **Gold** — modelo dimensional (fato + dimensões) + materialized view de indicadores, construído com dbt.

---

## Por que cada ferramenta (justificativa técnica)

| Ferramenta | Onde é usada | Justificativa |
|---|---|---|
| **Python** | Ingestão (bronze), controle incremental | Simples para I/O de rede, download e "cola" entre camadas. |
| **PySpark** | Bronze → Silver | Processa ~28M de linhas de forma paralela/tolerante; aplica regras de qualidade e escreve no Postgres via JDBC. |
| **PostgreSQL** | Armazenamento silver e gold | Banco relacional maduro para modelagem analítica, materialized views e consumo por SQL/BI. |
| **dbt** | Silver → Gold | Transformações SQL versionadas, testáveis, documentadas e com lineage. |
| **Airflow** | Orquestração | Agenda semanal, dependências, retries, logs e observabilidade. |
| **Docker Compose** | Ambiente | Reprodutibilidade e isolamento; sobe todo o stack com um comando. |

---

## Estrutura do projeto

```
desafio-aquila/
├── docker-compose.yml          # Postgres (DW + metadados), Airflow, Spark (master/worker)
├── .env.example                # credenciais e portas (copie para .env)
├── Makefile                    # atalhos: up, down, logs, ps, psql, clean
├── requirements.txt            # deps Python (dev local)
├── pytest.ini                  # config dos testes
├── sql/                        # DDL do Postgres por camada
│   ├── 00_schemas.sql          #   schemas bronze/silver/gold
│   ├── 10_reference_payment_type.sql  # referência manual de pagamentos
│   ├── 20_ingestion_control.sql       # controle de carga incremental
│   └── 30_silver_trips.sql            # tabela silver.trips
├── ingestion/                  # download da bronze (Python)
│   ├── config.py               #   configuração central (paths, conexão)
│   ├── download_tlc.py         #   CLI de download incremental
│   └── ingestion_control.py    #   leitura/gravação do controle
├── spark/                      # silver (PySpark)
│   ├── quality_rules.py        #   as 5 regras de qualidade (reutilizáveis/testáveis)
│   └── jobs/bronze_to_silver.py       # o job PySpark
├── dbt/taxi_analytics/         # gold (dbt)
│   ├── models/staging/         #   stg_trips (view) + sources
│   ├── models/marts/dimensions # dim_payment_type, dim_vendor, dim_rate_code, dim_date
│   ├── models/marts/facts/     #   fact_trips
│   ├── models/marts/gold/      #   mv_indicadores_mensais (materialized view)
│   ├── seeds/                  #   dicionários vendor/rate_code
│   └── tests/                  #   testes singulares (invariantes)
├── airflow/                    # orquestração
│   ├── Dockerfile              #   imagem custom (docker CLI + deps + dbt isolado)
│   └── dags/taxi_pipeline_dag.py      # a DAG
├── tests/                      # pytest (config, ingestão, regras)
├── .github/workflows/ci.yml    # CI (pytest + dbt parse)
└── data/bronze/                # parquet cru (gerado; ignorado no git)
```

---

## Pré-requisitos

- **Docker Desktop** (com Docker Compose v2)
- **Python 3.11+** (para rodar ingestão/dbt/testes localmente, opcional)
- ~2 GB de espaço para os parquet + volumes do Postgres

---

## Como executar

### 1. Subir o ambiente

```bash
cp .env.example .env          # cria o .env (ou: make init)
docker compose build          # constrói a imagem custom do Airflow
docker compose up -d          # sobe Postgres, Airflow e Spark
```

UIs: **Airflow** http://localhost:8080 (admin/admin) · **Spark** http://localhost:8081 ·
**Agente (AgentOS)** http://localhost:7777 (ver passo 5)

> No Windows/PowerShell, `make` não é nativo — use os comandos `docker compose`
> diretamente (a tabela de equivalência está no `Makefile`).

### 2. Preparar o ambiente Python local (opcional, para rodar fora do Airflow)

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

### 3. Rodar o pipeline manualmente (camada a camada)

```bash
# Bronze — baixar competências (incremental)
.venv/Scripts/python -m ingestion.download_tlc --year 2025 --months 1-7

# Silver — job PySpark no cluster (idempotente por competência)
MSYS_NO_PATHCONV=1 docker compose exec spark-master /opt/spark/bin/spark-submit \
  --master spark://spark-master:7077 \
  --packages org.postgresql:postgresql:42.7.4 --conf spark.jars.ivy=/tmp/.ivy2 \
  /opt/spark-apps/jobs/bronze_to_silver.py --year 2025 --month 1

# Gold — dbt (dims + fato + materialized view)
cd dbt/taxi_analytics
../../.venv/Scripts/dbt seed --profiles-dir .
# Incremental: processa só a competência (fato e dims são incrementais)
../../.venv/Scripts/dbt run  --profiles-dir . --vars '{competencia: 202501}'
../../.venv/Scripts/dbt test --profiles-dir .
# Reconstruir tudo do zero (baseline): ../../.venv/Scripts/dbt run --full-refresh --profiles-dir .
```

### 4. Rodar tudo orquestrado pela DAG

```bash
docker compose exec airflow-scheduler airflow dags unpause taxi_pipeline
docker compose exec airflow-scheduler airflow dags trigger taxi_pipeline \
  --conf '{"year":2025,"month":1}'
```

Ou pela UI do Airflow: DAG `taxi_pipeline` → **Trigger DAG w/ config**.

### 5. Executar o agente Agno (AgentOS)

Agente conversacional **somente-leitura** que responde perguntas de negócio sobre a
camada gold (gera e executa SQL por baixo dos panos). Ideal para analistas não técnicos.
Código isolado em `agent/` — não altera o pipeline. Detalhes em [`agent/README.md`](agent/README.md).

```bash
# Dependências do agente (no mesmo venv)
.venv/Scripts/python -m pip install -r agent/requirements.txt

# Chave da API OpenAI no .env da raiz
echo "OPENAI_API_KEY=sk-..." >> .env

# Data Warehouse no ar + subir o agente (AgentOS na porta 7777)
docker compose up -d postgres-dw
.venv/Scripts/python -m agent.gold_agent
```

**Interface gráfica:** abra **https://os.agno.com** e conecte o runtime local
**http://localhost:7777** — o navegador fala direto com o runtime na sua máquina
(nenhum dado sai). Dali é só **conversar com o agente** no chat. Docs REST: http://localhost:7777/docs

> O agente é **read-only** (conexão `default_transaction_read_only=on` + tools de escrita
> desabilitadas) e usa a materialized view `gold.mv_indicadores_mensais` para perguntas
> mensais, economizando varreduras na fato `gold.fact_trips`.

---

## Modelagem de dados

| Schema | Objeto | Descrição |
|---|---|---|
| `bronze` | `payment_type` | Referência manual de pagamentos (dicionário TLC). |
| `bronze` | `ingestion_control` | Controle de carga incremental por competência. |
| `silver` | `trips` | Corridas tratadas + colunas de negócio. |
| `gold` | `dim_payment_type`, `dim_vendor`, `dim_rate_code`, `dim_date` | Dimensões. |
| `gold` | `fact_trips` | Fato (grão = 1 corrida). |
| `gold` | `mv_indicadores_mensais` | Materialized view de indicadores. |

### Regras de qualidade (silver)

| Código (`invalid_reason`) | Regra |
|---|---|
| `DURATION_GT_6H` | Duração > 6 horas (anomalia) |
| `DISTANCE_GT_100MI` | Distância > 100 milhas (anomalia) |
| `ZERO_DISTANCE` | Distância ≤ 0 (corrida que não se moveu) |
| `NON_POSITIVE_DURATION` | Duração ≤ 0 |
| `INVALID_PASSENGER_COUNT` | Passageiros nulo ou ≤ 0 |
| `NEGATIVE_TOTAL_AMOUNT` | Valor total < 0 |
| `NEGATIVE_FARE_AMOUNT` | Tarifa-base < 0 (estorno/disputa/erro) |
| `PICKUP_OUT_OF_COMPETENCE` | Embarque em competência ≠ à do arquivo de origem |

**Colunas de negócio:** `pickup_date`, `pickup_year_month`, `trip_duration_minutes`,
`is_valid_payment`, `is_valid_trip`, `invalid_reason`.
**Receita válida** = corrida válida **e** pagamento válido (`is_valid_revenue`).

### Indicadores (materialized view, por vendor × competência)

- Total de corridas por mês
- Valor total das corridas válidas
- Ticket médio por corrida
- Distância média

---

## Testes e CI

```bash
# Python (config, ingestão) — roda local
.venv/Scripts/python -m pytest

# Regras de qualidade (PySpark) — roda no container Spark
docker cp ./tests uma-spark-master:/tmp/tests
docker compose exec -e HOME=/tmp spark-master bash -c \
  'export PYTHONPATH=/opt/spark/python:$(ls /opt/spark/python/lib/py4j-*.zip):/opt/spark-apps; \
   python3 -m pytest /tmp/tests/test_quality_rules.py -q'

# Dados (dbt)
cd dbt/taxi_analytics && ../../.venv/Scripts/dbt test --profiles-dir .
```

O **CI** (`.github/workflows/ci.yml`) roda `pytest` (com pyspark) e `dbt parse`
(offline) a cada push/PR.

---

## Idempotência e carga incremental

Todas as etapas podem ser re-executadas sem duplicar dados:
- **Ingestão** consulta `bronze.ingestion_control` e pula meses já baixados.
- **Silver** faz *delete-then-append* por `source_month` (competência do arquivo).
- **Gold** é **incremental por competência**: fato e dimensões usam
  `delete+insert` pela competência (var `competencia`), processando só o mês do run;
  a materialized view é atualizada via `REFRESH`. Use `--full-refresh` para reconstruir tudo.

---

## Limitações conhecidas / próximos passos

- **Contenção de recursos**: Spark + Postgres + Airflow na mesma máquina competem
  por CPU; em produção, serviços separados.
- **`docker.sock`** dá bastante poder ao Airflow; em produção, usar
  KubernetesPodOperator / Spark on K8s ou um operator dedicado.
- **Materialized view** de indicadores usa `REFRESH` completo (limitação do
  Postgres); para volumes muito maiores, avaliar agregação incremental.

---

**Autor:** Jhonata Fernandes
