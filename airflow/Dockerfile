# Imagem custom do Airflow para o pipeline Urban Mobility Analytics.
# Estende a imagem oficial e adiciona:
#   - deps da ingestão (requests, pyarrow, python-dotenv)  -> tarefa de download
#   - dbt-postgres                                          -> tarefa da gold
#   - cliente Docker (binário estático)                    -> disparar spark-submit
#     no container do cluster Spark via `docker exec`
FROM apache/airflow:2.10.4-python3.11

# --- Cliente Docker (apenas o binário CLI, leve) ---
USER root
RUN curl -fsSL https://download.docker.com/linux/static/stable/x86_64/docker-27.3.1.tgz \
    | tar xz -C /usr/local/bin --strip-components=1 docker/docker \
    && chmod +x /usr/local/bin/docker

# --- Deps leves da ingestão no ambiente principal ---
USER airflow
COPY requirements-airflow.txt /requirements-airflow.txt
RUN pip install --no-cache-dir -r /requirements-airflow.txt

# --- dbt isolado em virtualenv (evita conflito de deps com o Airflow) ---
RUN python -m venv /home/airflow/dbt-venv \
    && /home/airflow/dbt-venv/bin/pip install --no-cache-dir --upgrade pip \
    && /home/airflow/dbt-venv/bin/pip install --no-cache-dir "dbt-core>=1.9,<2" "dbt-postgres>=1.9,<2"
