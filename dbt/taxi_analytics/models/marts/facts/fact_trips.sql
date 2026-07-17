-- Fato de corridas (grão = 1 corrida de táxi).
-- Contém as chaves para as dimensões, as medidas e as flags de qualidade.
-- Mantém TODAS as corridas (válidas e inválidas); a flag is_valid_revenue
-- indica o que conta como faturamento (corrida válida E pagamento válido).
--
-- Materialização INCREMENTAL por competência (source_month):
--   - delete+insert substitui apenas a competência do run (idempotente);
--   - com a var `competencia` (yyyymm), processa só aquele mês (rápido);
--   - sem a var (incremental), reprocessa tudo; --full-refresh reconstrói do zero.

{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='source_month',
    on_schema_change='sync_all_columns',
    indexes=[
      {'columns': ['source_month'], 'type': 'btree'},
      {'columns': ['pickup_year_month'], 'type': 'btree'}
    ]
) }}

select
    -- Chave surrogate do fato (hash das colunas naturais da corrida)
    md5(concat_ws('|',
        vendor_id, tpep_pickup_datetime, tpep_dropoff_datetime,
        pu_location_id, do_location_id, total_amount, trip_distance
    )) as trip_key,

    -- Chaves para dimensões
    vendor_id,
    payment_type,
    ratecode_id,
    to_char(pickup_date, 'YYYYMMDD')::int as date_key,
    pu_location_id,
    do_location_id,

    -- Competência / provenância
    pickup_date,
    pickup_year_month,
    source_month,

    -- Medidas
    passenger_count,
    trip_distance,
    trip_duration_minutes,
    fare_amount,
    tip_amount,
    tolls_amount,
    total_amount,

    -- Flags de qualidade / faturamento
    is_valid_trip,
    is_valid_payment,
    (is_valid_trip and is_valid_payment) as is_valid_revenue

from {{ ref('stg_trips') }}
{% if is_incremental() and var('competencia', none) is not none %}
where source_month = {{ var('competencia') }}
{% endif %}
