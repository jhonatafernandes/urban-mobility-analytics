-- Dimensão de código de tarifa (RatecodeID).
-- Combina os ratecode_id presentes nos dados com o dicionário (seed).
-- Incremental por competência (delete+insert por ratecode_id).

{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='ratecode_id') }}

with rate_codes as (
    select distinct ratecode_id
    from {{ ref('stg_trips') }}
    where ratecode_id is not null
    {% if is_incremental() and var('competencia', none) is not none %}
      and source_month = {{ var('competencia') }}
    {% endif %}
)

select
    r.ratecode_id,
    coalesce(l.rate_code_description, 'Desconhecido (' || r.ratecode_id || ')') as rate_code_description
from rate_codes r
left join {{ ref('rate_code_lookup') }} l
    on l.ratecode_id = r.ratecode_id
