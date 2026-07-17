-- Staging da silver: seleção/organização das colunas para os marts.
-- Materializado como VIEW (não duplica os ~28M de linhas da silver).

with source as (
    select * from {{ source('silver', 'trips') }}
)

select
    -- Chaves para as dimensões
    vendor_id,
    ratecode_id,
    payment_type,
    pu_location_id,
    do_location_id,

    -- Tempos / competência
    tpep_pickup_datetime,
    tpep_dropoff_datetime,
    pickup_date,
    pickup_year_month,
    source_month,

    -- Medidas
    passenger_count,
    trip_distance,
    trip_duration_minutes,
    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    improvement_surcharge,
    total_amount,
    congestion_surcharge,
    airport_fee,

    -- Flags de qualidade
    is_valid_payment,
    is_valid_trip,
    invalid_reason

from source
