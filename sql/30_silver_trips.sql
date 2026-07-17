-- =============================================================================
-- Estrutura da camada silver (populada pelo job PySpark)
-- -----------------------------------------------------------------------------
-- Schema estável e documentado para a silver. O job grava via JDBC (append)
-- e garante idempotência apagando a competência (source_month) antes de inserir.
-- Colunas originais em snake_case + colunas de negócio.
-- Idempotente.
-- =============================================================================

CREATE TABLE IF NOT EXISTS silver.trips (
    -- Provenância / controle
    source_month            INTEGER          NOT NULL,   -- competência do arquivo (yyyymm)

    -- Colunas originais (renomeadas para snake_case)
    vendor_id               INTEGER,
    tpep_pickup_datetime    TIMESTAMP,
    tpep_dropoff_datetime   TIMESTAMP,
    passenger_count         INTEGER,
    trip_distance           DOUBLE PRECISION,
    ratecode_id             INTEGER,
    store_and_fwd_flag      TEXT,
    pu_location_id          INTEGER,
    do_location_id          INTEGER,
    payment_type            INTEGER,
    fare_amount             DOUBLE PRECISION,
    extra                   DOUBLE PRECISION,
    mta_tax                 DOUBLE PRECISION,
    tip_amount              DOUBLE PRECISION,
    tolls_amount            DOUBLE PRECISION,
    improvement_surcharge   DOUBLE PRECISION,
    total_amount            DOUBLE PRECISION,
    congestion_surcharge    DOUBLE PRECISION,
    airport_fee             DOUBLE PRECISION,

    -- Colunas de negócio (exigidas no item 5)
    pickup_date             DATE,
    pickup_year_month       INTEGER,             -- yyyymm a partir da data de embarque
    trip_duration_minutes   DOUBLE PRECISION,
    is_valid_payment        BOOLEAN,             -- pagamento gera receita válida?
    is_valid_trip           BOOLEAN,             -- passou em todas as regras de qualidade?
    invalid_reason          TEXT,                -- motivos separados por vírgula (NULL se válida)

    loaded_at               TIMESTAMPTZ      NOT NULL DEFAULT now()
);

COMMENT ON TABLE silver.trips IS 'Corridas tratadas com regras de qualidade e colunas de negócio (bronze -> silver via PySpark)';

-- Índices úteis para idempotência (delete por competência) e consultas da gold
CREATE INDEX IF NOT EXISTS ix_silver_trips_source_month     ON silver.trips (source_month);
CREATE INDEX IF NOT EXISTS ix_silver_trips_pickup_year_month ON silver.trips (pickup_year_month);
