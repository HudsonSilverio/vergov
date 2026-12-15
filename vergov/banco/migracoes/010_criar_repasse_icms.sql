-- Migracao 010: Tabela para repasses de ICMS por criterio (Lei Robin Hood / FJP).
--
-- Grao: municipio x mes x criterio.
-- Fonte: API da Fundacao Joao Pinheiro (coletor_robin_hood.py).
-- Criterios de interesse: Turismo, Patrimonio Cultural, Esportes.

CREATE TABLE tratada.repasse_icms (
    id              BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    cod_ibge        TEXT NOT NULL,
    ano             INTEGER NOT NULL,
    mes             INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
    criterio        TEXT NOT NULL,
    indice          NUMERIC(15,9) NOT NULL DEFAULT 0,
    valor_rs        NUMERIC(18,2) NOT NULL DEFAULT 0,
    fonte           TEXT NOT NULL DEFAULT 'FJP - Lei Robin Hood',
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_repasse_icms_periodo
        UNIQUE (cod_ibge, ano, mes, criterio)
);

CREATE INDEX idx_repasse_icms_municipio_ano
    ON tratada.repasse_icms (cod_ibge, ano);

CREATE INDEX idx_repasse_icms_criterio
    ON tratada.repasse_icms (criterio);

COMMENT ON TABLE tratada.repasse_icms IS
    'Repasses mensais de ICMS por criterio da Lei Robin Hood (FJP). '
    'Criterios de interesse: Turismo, Patrimonio Cultural, Esportes.';

-- A view da secretaria fica em vergov/banco/views/ (decisao 012).
