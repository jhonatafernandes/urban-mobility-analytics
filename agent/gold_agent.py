"""
Agente Agno (read-only) de consulta à camada gold, servido via AgentOS.

Executar:
    .venv/Scripts/python -m agent.gold_agent

Depois abra a interface gráfica em https://os.agno.com e conecte o runtime local
em http://localhost:7777 (o browser fala direto com o runtime; nenhum dado sai
para a Agno). Docs REST interativos: http://localhost:7777/docs

Tools:
- PostgresTools (read-only, schema gold): explorar tabelas e rodar SQL de leitura.
- consultar_indicadores_mensais: atalho barato para a materialized view mensal.
"""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.openai import OpenAIChat
from agno.os import AgentOS
from agno.tools import tool
from agno.tools.postgres import PostgresTools

from ingestion import config

from agent.db_readonly import get_readonly_connection
from agent.instructions import AGENT_DESCRIPTION, AGENT_INSTRUCTIONS

# --------------------------------------------------------------------------- #
# Carregamento de ambiente
# --------------------------------------------------------------------------- #
# Carrega o .env da RAIZ e depois o agent/.env (mais específico vence), sempre com
# override=True para que o valor do arquivo prevaleça sobre uma OPENAI_API_KEY
# obsoleta que possa existir no ambiente do sistema operacional.
_AGENT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _AGENT_DIR.parent
load_dotenv(_PROJECT_ROOT / ".env", override=True)
load_dotenv(_AGENT_DIR / ".env", override=True)

# Lê a chave e remove espaços/aspas acidentais (causa comum de 401 "Incorrect API key").
OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip().strip('"').strip("'")
if not OPENAI_API_KEY:
    raise RuntimeError(
        "OPENAI_API_KEY não encontrada. Defina-a em agent/.env ou no .env da raiz "
        "(ex.: OPENAI_API_KEY=sk-proj-...)."
    )

# (Opcional) Organização/Projeto — necessários apenas em algumas contas OpenAI.
OPENAI_ORG = (os.getenv("OPENAI_ORG_ID") or "").strip() or None
OPENAI_PROJECT = (os.getenv("OPENAI_PROJECT_ID") or "").strip() or None

# ID do modelo OpenAI (configurável). Requer OPENAI_API_KEY no ambiente/.env.
# gpt-4o é um bom equilíbrio para conversação, insights e geração de SQL; pode ser
# trocado por um modelo mais novo (ex.: gpt-5.x) via AGENT_MODEL_ID.
MODEL_ID = os.getenv("AGENT_MODEL_ID", "gpt-4o")

# Storage próprio do Agno (sessões/memória do chat) — arquivo local isolado do DW.
_AGENT_DB_FILE = os.path.join(os.path.dirname(__file__), "agno.db")


# --------------------------------------------------------------------------- #
# Tools
# --------------------------------------------------------------------------- #
# Passamos os PARÂMETROS de conexão (não uma conexão pronta): assim o PostgresTools
# gerencia o ciclo de vida e RECONECTA sozinho se a conexão cair — evitando o erro
# "no password supplied" que ocorria quando ele tentava reconectar sem credenciais.
# O próprio PostgresTools garante o read-only (define conn.read_only = True) e
# restringe o search_path ao schema gold. include_tools omite funções de escrita/export.
_db = config.DB_CONFIG
postgres_tools = PostgresTools(
    host=_db["host"],
    port=_db["port"],
    db_name=_db["dbname"],
    user=_db["user"],
    password=_db["password"],
    table_schema="gold",
    include_tools=[
        "show_tables",
        "describe_table",
        "summarize_table",
        "inspect_query",
        "run_query",
    ],
)


def _coerce(value):
    """Converte Decimal em float para serialização limpa do resultado da tool."""
    return float(value) if isinstance(value, Decimal) else value


@tool(
    name="consultar_indicadores_mensais",
    description=(
        "Consulta indicadores mensais agregados por fornecedor (vendor) direto da "
        "materialized view gold.mv_indicadores_mensais. Use SEMPRE que a pergunta for "
        "sobre totais/médias mensais por vendor (total de corridas, corridas válidas, "
        "faturamento válido, ticket médio, distância média) — é muito mais barato do "
        "que varrer a tabela fato gold.fact_trips."
    ),
)
def consultar_indicadores_mensais(
    vendor_id: int | None = None,
    competencia_ini: int | None = None,
    competencia_fim: int | None = None,
) -> list[dict]:
    """
    Retorna linhas de gold.mv_indicadores_mensais (ordenadas por competência e vendor).

    Args:
        vendor_id: filtra por fornecedor (ex.: 1, 2, 6, 7). None = todos.
        competencia_ini: competência inicial no formato yyyymm (ex.: 202501). None = sem limite.
        competencia_fim: competência final no formato yyyymm (ex.: 202512). None = sem limite.
    """
    clauses: list[str] = []
    params: list[int] = []
    if vendor_id is not None:
        clauses.append("vendor_id = %s")
        params.append(vendor_id)
    if competencia_ini is not None:
        clauses.append("year_month >= %s")
        params.append(competencia_ini)
    if competencia_fim is not None:
        clauses.append("year_month <= %s")
        params.append(competencia_fim)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = f"""
        SELECT vendor_id, vendor_name, year_month, total_corridas,
               total_corridas_validas, valor_total_valido, ticket_medio, distancia_media
        FROM gold.mv_indicadores_mensais
        {where}
        ORDER BY year_month, vendor_id
    """

    conn = get_readonly_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            # row_factory=dict_row → cada linha já é um dict {coluna: valor}
            return [{k: _coerce(v) for k, v in row.items()} for row in cur.fetchall()]
    finally:
        conn.close()


# --------------------------------------------------------------------------- #
# Agent + AgentOS
# --------------------------------------------------------------------------- #
gold_agent = Agent(
    name="Gold Analytics Agent",
    model=OpenAIChat(
        id=MODEL_ID,
        temperature=0,
        api_key=OPENAI_API_KEY,
        organization=OPENAI_ORG,
        # project só é enviado quando definido (algumas contas exigem para chaves sk-proj-)
        default_headers=(
            {"OpenAI-Project": OPENAI_PROJECT} if OPENAI_PROJECT else None
        ),
    ),
    tools=[postgres_tools, consultar_indicadores_mensais],
    db=SqliteDb(db_file=_AGENT_DB_FILE),
    description=AGENT_DESCRIPTION,
    instructions=AGENT_INSTRUCTIONS,
    add_history_to_context=True,
    markdown=True,
)

agent_os = AgentOS(agents=[gold_agent], name="Gold Analytics OS")
app = agent_os.get_app()


if __name__ == "__main__":
    # Porta padrão do AgentOS: 7777. Host/porta podem ser sobrescritos por
    # AGENT_OS_HOST / AGENT_OS_PORT.
    agent_os.serve("agent.gold_agent:app", host="localhost", port=7777, reload=True)
