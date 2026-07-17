-- Dimensão de calendário, derivada das datas de embarque presentes nos dados.
-- Incremental por competência: com a var `competencia`, só as datas do mês são
-- reprocessadas (delete+insert por date_day), acumulando as demais.

{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='date_day') }}

with dates as (
    select distinct pickup_date as date_day
    from {{ ref('stg_trips') }}
    where pickup_date is not null
    {% if is_incremental() and var('competencia', none) is not none %}
      and source_month = {{ var('competencia') }}
    {% endif %}
)

select
    date_day,
    to_char(date_day, 'YYYYMMDD')::int as date_key,
    extract(year    from date_day)::int as year,
    extract(month   from date_day)::int as month,
    extract(day     from date_day)::int as day,
    extract(quarter from date_day)::int as quarter,
    extract(isodow  from date_day)::int as day_of_week,   -- 1=segunda ... 7=domingo
    to_char(date_day, 'YYYYMM')::int    as year_month
from dates
