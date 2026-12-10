-- Migracao 005: Tabelas da camada Silver (tratada).
--
-- Dados que passaram pela validacao Pydantic vao aqui.
-- Uma tabela por tipo de dado (despesa_funcao, despesa_pessoal).
-- Cada linha referencia o envio e a linha original na bruta.

-- === DESPESA POR FUNCAO (RREO Anexo 02) ===

CREATE TABLE tratada.despesa_funcao (
    id              BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id        BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    exercicio       INTEGER NOT NULL,
    periodo         INTEGER NOT NULL,          -- bimestre 1-6
    cod_ibge        TEXT NOT NULL,
    coluna          TEXT NOT NULL,
    conta           TEXT NOT NULL,
    cod_conta       TEXT,
    valor           NUMERIC(18,2) NOT NULL DEFAULT 0,
    rotulo          TEXT,
    populacao       INTEGER,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_despesa_funcao_ibge_periodo
    ON tratada.despesa_funcao (cod_ibge, exercicio, periodo);

-- === DESPESA COM PESSOAL (RGF Anexo 01) ===

CREATE TABLE tratada.despesa_pessoal (
    id              BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id        BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    exercicio       INTEGER NOT NULL,
    periodo         INTEGER NOT NULL,          -- quadrimestre 1-3
    cod_ibge        TEXT NOT NULL,
    coluna          TEXT NOT NULL,
    conta           TEXT NOT NULL,
    cod_conta       TEXT,
    valor           NUMERIC(18,2) NOT NULL DEFAULT 0,
    populacao       INTEGER,
    poder           TEXT,
    instituicao     TEXT,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_despesa_pessoal_ibge_periodo
    ON tratada.despesa_pessoal (cod_ibge, exercicio, periodo);
