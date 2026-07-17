# Agente Agno — Consulta à camada Gold (AgentOS)

Agente conversacional **somente-leitura** que responde perguntas de negócio sobre os
dados da camada `gold` (NYC TLC Yellow Taxi), gerando SQL por baixo dos panos e
servido por **AgentOS** com interface gráfica para um analista não técnico.

> Pacote **isolado**: não altera código, dados ou estrutura do pipeline existente.
> Reutiliza a conexão do DW definida em `ingestion/config.py` (schema `gold`).

## Componentes

| Arquivo | Papel |
|---|---|
| `gold_agent.py` | Define o agente, as tools, o AgentOS e o `app` (FastAPI). Ponto de entrada. |
| `db_readonly.py` | Fábrica de conexão psycopg (v3) **read-only** (reusa `ingestion.config.DB_CONFIG`). |
| `instructions.py` | Semantic layer: esquema estrela da gold + regra de roteamento (MV vs. fato). |
| `requirements.txt` | Dependências do agente (`agno`, `openai`, `psycopg[binary]`, `sqlalchemy`, `fastapi`, `uvicorn`). |
| `.env.example` | Variáveis do agente (`OPENAI_API_KEY`, opcionais). |

## Tools do agente

- **PostgresTools** (read-only, schema `gold`): `show_tables`, `describe_table`,
  `summarize_table`, `inspect_query` (EXPLAIN) e `run_query` (SQL de leitura).
- **`consultar_indicadores_mensais`**: atalho barato que lê direto a materialized view
  `gold.mv_indicadores_mensais`, evitando varreduras na fato `gold.fact_trips`.

## Como executar

```bash
# 1. Dependências (no venv do projeto)
.venv/Scripts/python -m pip install -r agent/requirements.txt

# 2. Configurar a chave da API no .env da raiz (ou no ambiente)
#    OPENAI_API_KEY=sk-...

# 3. Garantir o Data Warehouse no ar
docker compose up -d postgres-dw

# 4. Subir o agente (AgentOS na porta 7777)
.venv/Scripts/python -m agent.gold_agent
```

## Interface gráfica

1. Abra **https://os.agno.com** no navegador.
2. Conecte um runtime local apontando para **http://localhost:7777**.
3. Use o **Chat** para conversar com o agente. O browser fala direto com o runtime
   local — **nenhum dado sai da sua máquina**.

Docs REST interativos: **http://localhost:7777/docs**.

## Garantia de somente-leitura

A conexão é aberta com `set_session(readonly=True)` + `default_transaction_read_only=on`.
Qualquer INSERT/UPDATE/DELETE/DDL falha no próprio Postgres. As tools de escrita/export
do PostgresTools ficam desabilitadas (`include_tools`).
