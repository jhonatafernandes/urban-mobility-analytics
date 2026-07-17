-- =============================================================================
-- Tabela de referência de tipos de pagamento
-- -----------------------------------------------------------------------------
-- Criada manualmente com base no dicionário de dados da TLC.
-- Usada na camada silver para marcar receita válida e na gold como dimensão.
-- Idempotente.
-- =============================================================================

CREATE TABLE IF NOT EXISTS bronze.payment_type (
    payment_type        INTEGER PRIMARY KEY,
    payment_description  TEXT    NOT NULL,
    is_valid_payment     BOOLEAN NOT NULL
);

COMMENT ON TABLE  bronze.payment_type IS 'Referência de tipos de pagamento (dicionário TLC)';
COMMENT ON COLUMN bronze.payment_type.is_valid_payment IS 'TRUE quando o pagamento representa receita válida';

INSERT INTO bronze.payment_type (payment_type, payment_description, is_valid_payment) VALUES
    (1, 'Credit card', TRUE),
    (2, 'Cash',        TRUE),
    (3, 'No charge',   FALSE),
    (4, 'Dispute',     FALSE),
    (5, 'Unknown',     FALSE),
    (6, 'Voided trip', FALSE)
ON CONFLICT (payment_type) DO UPDATE
    SET payment_description = EXCLUDED.payment_description,
        is_valid_payment    = EXCLUDED.is_valid_payment;
