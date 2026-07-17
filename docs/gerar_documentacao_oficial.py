"""
Gera a documentação oficial do projeto (Word .docx) para stakeholders.

Uso:
    .venv/Scripts/python docs/gerar_documentacao_oficial.py

Saída:
    Documentacao_Oficial_Urban_Mobility_Analytics.docx (na raiz do projeto)
"""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

AUTHOR = "Jhonata Fernandes"
DATE_STR = "Julho de 2026"
VERSION = "1.0"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = PROJECT_ROOT / "Documentacao_Oficial_Urban_Mobility_Analytics.docx"

BRAND = RGBColor(0x1F, 0x3A, 0x5F)   # azul escuro
ACCENT = RGBColor(0x2E, 0x6D, 0xA4)  # azul médio
HEADER_BG = "1F3A5F"


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def set_cell_background(cell, hex_color):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    cell._tc.get_or_add_tcPr().append(shd)


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(h)
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size = Pt(9.5)
        set_cell_background(cell, HEADER_BG)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(val))
            r.font.size = Pt(9.5)
    doc.add_paragraph()
    return table


def add_toc(doc):
    """Insere um campo de sumário automático (atualizável no Word)."""
    p = doc.add_paragraph()
    run = p.add_run()
    fldChar = OxmlElement("w:fldChar")
    fldChar.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "Atualize este sumário no Word: clique com o botão direito → Atualizar campo."
    fldChar3 = OxmlElement("w:fldChar")
    fldChar3.set(qn("w:fldCharType"), "end")
    for el in (fldChar, instr, fldChar2, t, fldChar3):
        run._r.append(el)


def h1(doc, text):
    doc.add_heading(text, level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


def para(doc, text, bold=False, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    return p


def bullets(doc, items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def code_block(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(9)
    p.paragraph_format.left_indent = Pt(12)


# --------------------------------------------------------------------------- #
# Documento
# --------------------------------------------------------------------------- #
def build():
    doc = Document()

    # Propriedades / metadados
    doc.core_properties.author = AUTHOR
    doc.core_properties.title = "Urban Mobility Analytics — Documentação Oficial"
    doc.core_properties.category = "Engenharia de Dados"
    doc.core_properties.comments = "Pipeline de dados NYC TLC (arquitetura medalhão)"

    # Estilo base
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    # ---------------- Capa ----------------
    for _ in range(6):
        doc.add_paragraph()
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = t.add_run("Urban Mobility Analytics")
    run.bold = True
    run.font.size = Pt(30)
    run.font.color.rgb = BRAND

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub.add_run("Pipeline de Dados de Corridas de Táxi (NYC TLC)")
    run.font.size = Pt(16)
    run.font.color.rgb = ACCENT

    sub2 = doc.add_paragraph()
    sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub2.add_run("Documentação Oficial da Solução")
    run.italic = True
    run.font.size = Pt(13)

    for _ in range(8):
        doc.add_paragraph()

    for label, value in [
        ("Autor", AUTHOR),
        ("Data", DATE_STR),
        ("Versão", VERSION),
        ("Arquitetura", "Medalhão (Bronze · Silver · Gold)"),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"{label}: ")
        r.bold = True
        p.add_run(value)

    doc.add_page_break()

    # ---------------- Sumário ----------------
    h1(doc, "Sumário")
    add_toc(doc)
    doc.add_page_break()

    # ---------------- 1. Sumário Executivo ----------------
    h1(doc, "1. Sumário Executivo")
    para(
        doc,
        "Este documento descreve a solução de engenharia de dados construída para a "
        "Urban Mobility Analytics, cujo objetivo é analisar corridas de táxi da cidade "
        "de Nova York a partir da base pública NYC TLC (Taxi & Limousine Commission). "
        "A solução implementa um pipeline completo — da ingestão dos dados brutos até a "
        "disponibilização de indicadores de negócio — seguindo a arquitetura medalhão "
        "(Bronze, Silver e Gold) e podendo ser executada de forma automatizada e semanal.",
    )
    para(
        doc,
        "Foram processadas 27.982.347 corridas referentes a sete competências (janeiro a "
        "julho de 2025), com aplicação de regras de qualidade, modelagem dimensional e "
        "cálculo de indicadores como faturamento válido, ticket médio e distância média "
        "por fornecedor e mês. Todo o fluxo é orquestrado, testado e reprodutível.",
    )
    para(doc, "Destaques da solução:", bold=True)
    bullets(doc, [
        "Pipeline end-to-end com Python, PySpark, PostgreSQL, dbt e Airflow, containerizado em Docker.",
        "Reconciliação perfeita de volume entre camadas (zero perda de dados).",
        "Regras de qualidade que evidenciaram problemas reais na origem dos dados.",
        "Carga incremental e idempotente: reprocessamentos não duplicam dados.",
        "Cobertura de testes automatizados (dados e lógica) e integração contínua.",
    ])

    # ---------------- 2. Contexto e Objetivo ----------------
    h1(doc, "2. Contexto e Objetivo de Negócio")
    para(
        doc,
        "A Urban Mobility Analytics deseja compreender o comportamento das corridas de "
        "táxi amarelo de Nova York para apoiar decisões analíticas. Para isso, é "
        "necessário transformar arquivos públicos, volumosos e com inconsistências, em "
        "informação confiável e pronta para análise.",
    )
    para(doc, "Objetivos do projeto:", bold=True)
    bullets(doc, [
        "Ingerir automaticamente os arquivos de corridas (formato Parquet) da NYC TLC.",
        "Tratar inconsistências e sinalizar anomalias com regras de qualidade.",
        "Carregar e modelar os dados em PostgreSQL para consumo analítico.",
        "Disponibilizar indicadores de negócio por fornecedor e competência.",
        "Orquestrar e automatizar o fluxo, com testes e documentação.",
    ])

    # ---------------- 3. Visão Geral ----------------
    h1(doc, "3. Visão Geral da Solução")
    para(
        doc,
        "A solução adota a arquitetura medalhão, que organiza os dados em três camadas de "
        "qualidade crescente. Cada camada tem uma responsabilidade clara, o que facilita a "
        "manutenção, o rastreamento e a governança dos dados.",
    )
    add_table(
        doc,
        ["Camada", "Conteúdo", "Tecnologia"],
        [
            ["Bronze", "Arquivos Parquet crus da TLC (filesystem, por competência)", "Python"],
            ["Silver", "Dados tratados, com regras de qualidade e colunas de negócio", "PySpark → PostgreSQL"],
            ["Gold", "Modelo dimensional (fato + dimensões) e indicadores", "dbt → PostgreSQL"],
        ],
    )
    para(doc, "Fluxo de ponta a ponta:", bold=True)
    code_block(
        doc,
        "NYC TLC → [Python] → BRONZE (parquet) → [PySpark] → SILVER (Postgres)\n"
        "        → [dbt] → GOLD (fato/dimensões + materialized view)\n"
        "Tudo orquestrado pelo Apache Airflow (execução semanal).",
    )

    # ---------------- 4. Tecnologias ----------------
    h1(doc, "4. Tecnologias Utilizadas e Justificativas")
    para(
        doc,
        "Cada ferramenta foi escolhida pelo seu papel específico no pipeline, priorizando "
        "robustez, reprodutibilidade e aderência aos padrões de mercado.",
    )
    add_table(
        doc,
        ["Ferramenta", "Papel", "Justificativa"],
        [
            ["Python", "Ingestão e controle incremental", "Simplicidade para download, I/O e integração entre camadas."],
            ["PySpark", "Transformação Bronze → Silver", "Processa ~28 milhões de linhas de forma paralela e tolerante a falhas."],
            ["PostgreSQL", "Armazenamento Silver e Gold", "Banco relacional maduro para modelagem, materialized views e BI."],
            ["dbt", "Transformação Silver → Gold", "Transformações SQL versionadas, testáveis e com linhagem."],
            ["Airflow", "Orquestração", "Agendamento, dependências, retries e observabilidade."],
            ["Docker Compose", "Ambiente", "Reprodutibilidade e isolamento de todos os serviços."],
        ],
    )

    # ---------------- 5. Camadas ----------------
    h1(doc, "5. As Camadas do Pipeline")

    h2(doc, "5.1 Bronze — Ingestão dos Dados Brutos")
    para(
        doc,
        "Um módulo Python baixa automaticamente os arquivos Parquet da NYC TLC e os "
        "armazena no filesystem, particionados por ano e mês. A carga é incremental: uma "
        "tabela de controle registra as competências já ingeridas, evitando downloads "
        "repetidos. Os arquivos brutos são preservados de forma imutável, garantindo "
        "rastreabilidade da origem.",
    )

    h2(doc, "5.2 Silver — Tratamento e Qualidade")
    para(
        doc,
        "Um job PySpark lê os arquivos da bronze, padroniza e tipa as colunas, calcula "
        "colunas de negócio e aplica cinco regras de qualidade, gravando o resultado no "
        "PostgreSQL. As regras sinalizam anomalias e inconsistências sem descartar os "
        "dados — cada corrida recebe uma marcação de validade e, quando aplicável, o "
        "motivo da invalidez.",
    )
    add_table(
        doc,
        ["Regra", "Descrição"],
        [
            ["DURATION_GT_6H", "Duração superior a 6 horas (possível anomalia)"],
            ["DISTANCE_GT_100MI", "Distância superior a 100 milhas (possível anomalia)"],
            ["NON_POSITIVE_DURATION", "Duração menor ou igual a zero"],
            ["INVALID_PASSENGER_COUNT", "Número de passageiros nulo ou menor/igual a zero"],
            ["NEGATIVE_TOTAL_AMOUNT", "Valor total da corrida negativo"],
        ],
    )
    para(doc, "Colunas de negócio criadas:", bold=True)
    bullets(doc, [
        "pickup_date — data do embarque.",
        "pickup_year_month — competência (aaaamm) da data de embarque.",
        "trip_duration_minutes — duração da corrida em minutos.",
        "is_valid_trip — indica se a corrida passou em todas as regras.",
        "invalid_reason — motivos de invalidez (quando houver).",
        "is_valid_payment — indica se o pagamento gera receita válida.",
    ])
    para(
        doc,
        "Conceito de receita válida: o negócio considera como receita apenas pagamentos "
        "válidos (cartão de crédito e dinheiro). A solução separa dois conceitos — a "
        "qualidade da corrida (is_valid_trip) e a validade do pagamento "
        "(is_valid_payment) — combinando-os em is_valid_revenue. Isso evita misturar "
        "'problema de dado' com 'regra de faturamento'.",
    )

    h2(doc, "5.3 Gold — Modelagem Dimensional")
    para(
        doc,
        "Com o dbt, a camada silver é transformada em um modelo estrela (star schema): um "
        "fato central de corridas (fact_trips, grão de uma corrida) rodeado por dimensões "
        "que descrevem fornecedor, tipo de pagamento, tipo de tarifa e calendário. Esse "
        "formato é o ideal para análises e ferramentas de BI, permitindo agregações "
        "rápidas e joins simples.",
    )
    add_table(
        doc,
        ["Objeto", "Tipo", "Descrição"],
        [
            ["fact_trips", "Fato", "Uma linha por corrida; medidas e chaves para dimensões."],
            ["dim_vendor", "Dimensão", "Fornecedor que operou a corrida."],
            ["dim_payment_type", "Dimensão", "Tipo de pagamento e validade de receita."],
            ["dim_rate_code", "Dimensão", "Tipo de tarifa (padrão, JFK, Newark...)."],
            ["dim_date", "Dimensão", "Calendário (ano, mês, trimestre, dia da semana)."],
        ],
    )

    h2(doc, "5.4 Indicadores de Negócio")
    para(
        doc,
        "Uma materialized view (mv_indicadores_mensais) disponibiliza os indicadores já "
        "calculados por fornecedor e competência, com leitura instantânea. Os indicadores "
        "atendem diretamente à necessidade analítica do negócio:",
    )
    bullets(doc, [
        "Total de corridas por mês.",
        "Valor total das corridas válidas (faturamento válido).",
        "Ticket médio por corrida.",
        "Distância média.",
    ])

    # ---------------- 6. Orquestração ----------------
    h1(doc, "6. Orquestração e Operação")
    para(
        doc,
        "O Apache Airflow orquestra o pipeline por meio de uma DAG (taxi_pipeline) que "
        "encadeia três etapas: download (bronze), processamento silver (PySpark) e "
        "processamento gold (dbt, incluindo a atualização da materialized view). A "
        "execução é semanal e pode ser disparada manualmente para qualquer competência.",
    )
    para(doc, "Características operacionais:", bold=True)
    bullets(doc, [
        "Agendamento semanal e dependências explícitas entre as etapas.",
        "Retries automáticos em caso de falhas transitórias.",
        "Parametrização por competência (ano/mês) para reprocessamento.",
        "Idempotência de ponta a ponta: reprocessar não duplica dados.",
        "Processamento incremental por competência: a camada gold (fato e dimensões) "
        "processa apenas o mês do run, reduzindo drasticamente o tempo de execução.",
        "Observabilidade via interface web do Airflow (logs e status por tarefa).",
    ])

    # ---------------- 7. Interface de Consulta — Agente Agno / AgentOS ----------------
    h1(doc, "7. Interface de Consulta — Agente Agno / AgentOS")
    para(
        doc,
        "Para tornar os dados da camada gold acessíveis a analistas não técnicos, a solução "
        "disponibiliza um agente conversacional construído com o framework Agno (usando um "
        "modelo GPT da OpenAI) e servido pelo runtime AgentOS. O analista faz perguntas em "
        "linguagem natural (por exemplo, "
        "\"qual o ticket médio por fornecedor em 2025?\") e o agente gera e executa o SQL "
        "necessário, retornando a resposta e insights em linguagem simples — sem que o "
        "usuário precise conhecer SQL ou o modelo de dados.",
    )
    para(doc, "Princípios de projeto:", bold=True)
    bullets(doc, [
        "Somente leitura: a conexão com o banco é aberta em modo read-only e as funções de "
        "escrita ficam desabilitadas — o agente jamais altera dados ou estrutura do projeto.",
        "Escopo restrito ao schema gold (modelo dimensional), reutilizando a mesma conexão "
        "de banco já configurada no pipeline.",
        "Economia de recursos: perguntas mensais por fornecedor são roteadas para a "
        "materialized view de indicadores, evitando varreduras na tabela fato (dezenas de "
        "milhões de linhas).",
        "Isolamento: todo o código do agente vive em um pacote separado (agent/), sem tocar "
        "no pipeline existente.",
    ])
    para(doc, "Ferramentas (tools) do agente:", bold=True)
    add_table(
        doc,
        ["Ferramenta", "Função"],
        [
            ["PostgresTools (read-only)", "Listar tabelas, descrever colunas, resumir dados, "
             "avaliar custo (EXPLAIN) e executar consultas SQL de leitura no schema gold."],
            ["consultar_indicadores_mensais", "Atalho para a materialized view "
             "gold.mv_indicadores_mensais (indicadores mensais por fornecedor), evitando "
             "consultas pesadas na tabela fato."],
        ],
    )
    para(doc, "Execução e acesso à interface gráfica:", bold=True)
    bullets(doc, [
        "Instalar as dependências do agente (agent/requirements.txt) e definir a chave "
        "OPENAI_API_KEY no arquivo .env.",
        "Com o Data Warehouse no ar, iniciar o agente: python -m agent.gold_agent "
        "(runtime AgentOS na porta 7777).",
        "Abrir a interface gráfica em https://os.agno.com e conectar o runtime local "
        "(http://localhost:7777). O navegador conversa diretamente com o runtime na máquina "
        "do usuário — nenhum dado trafega para servidores externos.",
        "A partir do chat, o analista conversa com o agente e consulta o histórico de sessões.",
    ])
    para(
        doc,
        "O AgentOS é um runtime baseado em FastAPI que trata os agentes como serviços "
        "duráveis e com estado (sessões e memória persistidas), expondo dezenas de endpoints "
        "REST e um painel de controle web para conversa, monitoramento e rastreamento — o elo "
        "que faltava entre um protótipo de agente e um produto utilizável por usuários finais.",
    )

    # ---------------- 8. Qualidade e Testes ----------------
    h1(doc, "8. Qualidade e Testes")
    para(
        doc,
        "A confiabilidade é assegurada por duas frentes complementares de testes: testes "
        "de dados (dbt), que validam a integridade do que está no banco, e testes de "
        "lógica (pytest), que validam o código de ingestão e as regras de qualidade antes "
        "do processamento. Tudo é executado automaticamente por integração contínua a cada "
        "alteração de código.",
    )
    add_table(
        doc,
        ["Suíte de testes", "Resultado"],
        [
            ["Testes de lógica — configuração e ingestão (pytest)", "8 aprovados"],
            ["Testes de regras de qualidade (pytest + PySpark)", "9 aprovados"],
            ["Testes de dados (dbt)", "19 aprovados, 1 aviso, 0 erros"],
        ],
    )

    # ---------------- 9. Achados ----------------
    h1(doc, "9. Principais Achados de Negócio")
    para(
        doc,
        "Ao aplicar as regras de qualidade sobre dados reais, a solução revelou "
        "características importantes da base — informação valiosa para o negócio e para a "
        "governança de dados:",
    )
    bullets(doc, [
        "Tipo de pagamento fora do padrão: 6.457.356 corridas possuem payment_type = 0, "
        "um código que não consta no dicionário oficial da TLC (1 a 6). O pipeline sinaliza "
        "isso como aviso, sem interromper a operação.",
        "Fornecedores com dados incompletos: os fornecedores mais recentes (Myle e Helix) "
        "apresentam faturamento válido igual a zero, pois enviam registros sem número de "
        "passageiros — todas as suas corridas são marcadas como inválidas.",
        "Datas corrompidas na origem: alguns registros trazem datas de embarque "
        "improváveis (ex.: anos de 2007/2009), tratadas e isoladas para não distorcerem os "
        "indicadores.",
    ])
    para(
        doc,
        "Esses achados demonstram que o pipeline não apenas move dados, mas também atua "
        "como um mecanismo de monitoramento da qualidade da fonte.",
    )

    # ---------------- 9. Resultados ----------------
    h1(doc, "10. Resultados e Métricas")
    para(
        doc,
        "A tabela abaixo resume o volume processado e o faturamento válido por competência. "
        "O total de linhas da camada silver é idêntico ao total ingerido na bronze "
        "(27.982.347), confirmando a ausência de perda de dados.",
    )
    add_table(
        doc,
        ["Competência", "Corridas", "Válidas p/ receita", "Faturamento válido (US$)"],
        [
            ["2025-01", "3.475.234", "2.794.008", "76.847.059,87"],
            ["2025-02", "3.577.542", "2.635.474", "72.259.216,80"],
            ["2025-03", "4.145.229", "3.047.944", "87.316.038,53"],
            ["2025-04", "3.970.568", "3.024.193", "87.692.777,40"],
            ["2025-05", "4.591.844", "3.154.266", "95.868.041,09"],
            ["2025-06", "4.322.949", "2.873.822", "87.206.670,29"],
            ["2025-07", "3.898.956", "2.634.064", "79.060.023,51"],
        ],
    )
    para(
        doc,
        "Os fornecedores tradicionais concentram o volume, com ticket médio em torno de "
        "US$ 26 a 29 e distância média de aproximadamente 3 milhas — coerente com corridas "
        "urbanas em Nova York.",
    )

    # ---------------- 10. Limitações ----------------
    h1(doc, "11. Limitações e Próximos Passos")
    bullets(doc, [
        "Ambiente único: em produção, os serviços (Spark, PostgreSQL, Airflow) devem ser "
        "distribuídos em máquinas/pods separados para evitar concorrência por recursos.",
        "Atualização da materialized view: o PostgreSQL só suporta REFRESH completo; para "
        "volumes muito maiores, avaliar uma agregação incremental dos indicadores.",
        "Segurança da orquestração: em produção, substituir o acesso ao Docker por "
        "abordagens mais restritas (ex.: Kubernetes/Spark on K8s).",
        "Enriquecimento: incorporar a dimensão geográfica (zonas de táxi) para análises por "
        "origem/destino.",
    ])

    # ---------------- 11. Conclusão ----------------
    h1(doc, "12. Conclusão")
    para(
        doc,
        "A solução entrega um pipeline de dados completo, funcional e reprodutível, que "
        "cumpre todos os objetivos propostos: ingestão automatizada, tratamento com regras "
        "de qualidade, modelagem analítica, indicadores de negócio, orquestração, testes e "
        "documentação. Além de disponibilizar informação confiável para análise, o pipeline "
        "evidencia problemas reais na origem dos dados, agregando valor à governança. A "
        "arquitetura adotada é aderente aos padrões de mercado e está preparada para evoluir "
        "rumo a um ambiente produtivo.",
    )

    # ---------------- Glossário ----------------
    h1(doc, "Apêndice — Glossário")
    add_table(
        doc,
        ["Termo", "Significado"],
        [
            ["Arquitetura medalhão", "Organização dos dados em camadas Bronze, Silver e Gold."],
            ["Competência", "Mês de referência dos dados (formato aaaamm)."],
            ["Star schema", "Modelo dimensional com um fato central e dimensões."],
            ["Materialized view", "Consulta cujo resultado é armazenado fisicamente para leitura rápida."],
            ["Idempotência", "Propriedade de reexecutar um processo sem duplicar resultados."],
            ["Receita válida", "Faturamento de corridas válidas com pagamento válido."],
            ["DAG", "Fluxo de tarefas orquestrado (grafo acíclico dirigido) no Airflow."],
        ],
    )

    # Rodapé de autoria
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Documento elaborado por {AUTHOR} — {DATE_STR}.")
    r.italic = True
    r.font.size = Pt(9)

    doc.save(OUTPUT)
    print(f"Gerado: {OUTPUT}")


if __name__ == "__main__":
    build()
