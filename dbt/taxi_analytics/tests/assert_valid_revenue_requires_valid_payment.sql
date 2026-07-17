-- Invariante de negócio: receita válida exige pagamento válido.
-- Nenhuma corrida pode ter is_valid_revenue = true com is_valid_payment = false.
-- O teste passa quando retorna 0 linhas.

select *
from {{ ref('fact_trips') }}
where is_valid_revenue = true
  and is_valid_payment = false
