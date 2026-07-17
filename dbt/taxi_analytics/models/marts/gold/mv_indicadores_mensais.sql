-- Materialized View de indicadores mensais.
-- Grão: vendor_id x competência (yyyymm). Consome o fato já com a flag
-- is_valid_revenue pré-calculada.
--
-- Indicadores:
--   total_corridas       : total de corridas por mês
--   valor_total_valido   : valor total das corridas válidas
--   ticket_medio         : ticket médio por corrida (válida)
--   distancia_media      : distância média (corridas válidas)
--
-- Filtro: competências de 2025 (descarta datas corrompidas da fonte, ex.: 2007/2009).

{{ config(materialized='materialized_view') }}

select
    f.vendor_id,
    v.vendor_name,
    f.pickup_year_month                                          as year_month,

    count(*)                                                     as total_corridas,
    count(*) filter (where f.is_valid_revenue)                   as total_corridas_validas,

    round(coalesce(sum(f.total_amount) filter (where f.is_valid_revenue), 0)::numeric, 2)
                                                                 as valor_total_valido,

    round(
        (sum(f.total_amount) filter (where f.is_valid_revenue)
         / nullif(count(*) filter (where f.is_valid_revenue), 0))::numeric, 2)
                                                                 as ticket_medio,

    round(avg(f.trip_distance) filter (where f.is_valid_trip)::numeric, 2)
                                                                 as distancia_media

from {{ ref('fact_trips') }} f
left join {{ ref('dim_vendor') }} v
    on v.vendor_id = f.vendor_id
where f.pickup_year_month between 202501 and 202512
group by f.vendor_id, v.vendor_name, f.pickup_year_month
