# =============================================================================
# Urban Mobility Analytics — atalhos de operação do ambiente
# Uso: make <target>   (requer Docker + Docker Compose)
# =============================================================================

# Carrega variáveis do .env, se existir (para o target psql etc.)
ifneq (,$(wildcard .env))
include .env
export
endif

COMPOSE := docker compose

.PHONY: help init up down restart logs ps psql psql-airflow spark-ui airflow-ui clean

help: ## Lista os targets disponíveis
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

init: ## Cria o arquivo .env a partir do .env.example
	@test -f .env || cp .env.example .env
	@echo ".env pronto. Edite as credenciais se necessário."

up: ## Sobe todo o stack em background
	$(COMPOSE) up -d

down: ## Derruba o stack (mantém os volumes/dados)
	$(COMPOSE) down

restart: down up ## Reinicia o stack

logs: ## Segue os logs de todos os serviços
	$(COMPOSE) logs -f

ps: ## Mostra o status dos containers
	$(COMPOSE) ps

psql: ## Abre um psql no Data Warehouse
	$(COMPOSE) exec postgres-dw psql -U $(POSTGRES_DW_USER) -d $(POSTGRES_DW_DB)

psql-airflow: ## Abre um psql no banco de metadados do Airflow
	$(COMPOSE) exec postgres-airflow psql -U $(POSTGRES_AIRFLOW_USER) -d $(POSTGRES_AIRFLOW_DB)

airflow-ui: ## Mostra a URL da UI do Airflow
	@echo "Airflow: http://localhost:$(AIRFLOW_WEBSERVER_PORT) (user/pass em .env)"

spark-ui: ## Mostra a URL da UI do Spark master
	@echo "Spark master: http://localhost:$(SPARK_MASTER_WEBUI_PORT)"

clean: ## Derruba o stack E remove os volumes (APAGA os dados dos bancos)
	$(COMPOSE) down -v
