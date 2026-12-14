-- Migracao 011: Tabelas para dados de turismo de Tiradentes.
--
-- Duas tabelas novas: atendimento do CAT e ocupacao hoteleira (BOH).
-- Dados enviados pela secretaria via CSV/Excel.

-- === ATENDIMENTO CAT (Centro de Atendimento ao Turista) ===

CREATE TABLE IF NOT EXISTS tratada.atendimento_cat (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    data                DATE NOT NULL,
    ponto_atendimento   TEXT NOT NULL,
    tipo_publico        TEXT NOT NULL,
    uf_pais_origem      TEXT,
    quantidade          INTEGER NOT NULL DEFAULT 0,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_atendimento_cat_data
    ON tratada.atendimento_cat (data);
CREATE INDEX IF NOT EXISTS idx_atendimento_cat_ponto
    ON tratada.atendimento_cat (ponto_atendimento);

-- === OCUPACAO HOTELEIRA (BOH) ===

CREATE TABLE IF NOT EXISTS tratada.ocupacao_hoteleira (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    pousada             TEXT NOT NULL,
    uh_disponiveis      INTEGER NOT NULL DEFAULT 0,
    uh_ocupadas_uteis   INTEGER NOT NULL DEFAULT 0,
    uh_ocupadas_fds     INTEGER DEFAULT 0,
    diarias_vendidas    INTEGER DEFAULT 0,
    hospedes            INTEGER DEFAULT 0,
    receita_hospedagem  NUMERIC(18,2) DEFAULT 0,
    uf_origem_principal TEXT,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ocupacao_hoteleira_pousada
    ON tratada.ocupacao_hoteleira (pousada);

-- === VIEWS para secretaria de Cultura e Turismo ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_atendimento_cat AS
SELECT * FROM tratada.atendimento_cat;

CREATE OR REPLACE VIEW sec_cultura_turismo.v_ocupacao_hoteleira AS
SELECT * FROM tratada.ocupacao_hoteleira;

-- Permissoes
GRANT SELECT ON sec_cultura_turismo.v_atendimento_cat TO sec_cultura_turismo_ro;
GRANT SELECT ON sec_cultura_turismo.v_ocupacao_hoteleira TO sec_cultura_turismo_ro;
