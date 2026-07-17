-- Invariante: corridas válidas têm duração positiva (a regra NON_POSITIVE_DURATION
-- invalida duração <= 0). O teste passa quando retorna 0 linhas.

select *
from {{ ref('stg_trips') }}
where is_valid_trip = true
  and trip_duration_minutes <= 0
