-- =============================================================================
-- Tabela de controle de ingestão (suporta carga incremental)
-- -----------------------------------------------------------------------------
-- O módulo de ingestão consulta esta tabela para pular meses já
-- baixados com sucesso e registra o resultado de cada execução.
-- Idempotente.
-- =============================================================================

CREATE TABLE IF NOT EXISTS bronze.ingestion_control (
    dataset      TEXT        NOT NULL,          -- ex.: 'yellow_tripdata'
    year         INTEGER     NOT NULL,
    month        INTEGER     NOT NULL CHECK (month BETWEEN 1 AND 12),
    status       TEXT        NOT NULL DEFAULT 'PENDING',  -- PENDING | SUCCESS | FAILED
    row_count    BIGINT,                         -- nº de linhas do parquet baixado
    file_path    TEXT,                           -- caminho relativo do arquivo na bronze
    source_url   TEXT,                           -- URL de origem na TLC
    message      TEXT,                           -- detalhe/erro da última execução
    ingested_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (dataset, year, month)
);

COMMENT ON TABLE bronze.ingestion_control IS 'Controle de ingestão por competência (dataset/ano/mês) para carga incremental';
