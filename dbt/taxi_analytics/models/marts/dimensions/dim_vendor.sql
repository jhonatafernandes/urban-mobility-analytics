-- Dimensão de fornecedores (VendorID).
-- Combina os vendor_id realmente presentes nos dados com o dicionário (seed).
-- Incremental por competência (delete+insert por vendor_id).

{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='vendor_id') }}

with vendors as (
    select distinct vendor_id
    from {{ ref('stg_trips') }}
    where vendor_id is not null
    {% if is_incremental() and var('competencia', none) is not none %}
      and source_month = {{ var('competencia') }}
    {% endif %}
)

select
    v.vendor_id,
    coalesce(l.vendor_name, 'Desconhecido (' || v.vendor_id || ')') as vendor_name
from vendors v
left join {{ ref('vendor_lookup') }} l
    on l.vendor_id = v.vendor_id
