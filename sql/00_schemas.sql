-- =============================================================================
-- Estrutura do banco separada pelas camadas da arquitetura medalhão
-- -----------------------------------------------------------------------------
-- bronze : controle de ingestão + tabelas de referência manuais
-- silver : dados consolidados e tratados (gerados pelo PySpark)
-- gold   : modelagem analítica (fatos/dimensões + materialized view) via dbt
-- Idempotente: pode rodar quantas vezes precisar.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

COMMENT ON SCHEMA bronze IS 'Camada bronze: referências manuais e controle de ingestão (arquivos crus ficam no filesystem)';
COMMENT ON SCHEMA silver IS 'Camada silver: dados tratados e com regras de qualidade aplicadas';
COMMENT ON SCHEMA gold   IS 'Camada gold: fatos, dimensões e indicadores para análise';
