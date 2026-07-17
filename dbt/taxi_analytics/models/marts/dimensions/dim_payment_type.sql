-- Dimensão de tipos de pagamento (vinda da referência manual da bronze).

select
    payment_type,
    payment_description,
    is_valid_payment
from {{ source('bronze', 'payment_type') }}
