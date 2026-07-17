-- Invariante: uma corrida marcada como válida NÃO pode ter motivo de invalidez.
-- O teste passa quando esta consulta retorna 0 linhas.

select *
from {{ ref('stg_trips') }}
where is_valid_trip = true
  and invalid_reason is not null
