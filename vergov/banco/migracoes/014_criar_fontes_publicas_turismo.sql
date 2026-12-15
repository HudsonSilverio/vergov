-- Migracao 014: fontes publicas da demo de Tiradentes (D2) e prazos (D4).
--
-- Todas recebem dado pelo processador (regra 1) e guardam envio e linha (regra 3).
--   tratada.pontuacao_patrimonio  IEPHA-MG, ICMS Patrimonio Cultural (PDF)
--   tratada.oferta_cadastur       Cadastur/MTur, prestadores cadastrados (so PJ, so MG)
--   tratada.emprego_caged         Novo CAGED/MTE, movimentacoes no turismo
--   tratada.prazo_conformidade    prazos de ICMS Turismo, IEPHA e editais, com fonte

-- === Ajuste no ICMS (decisao 016) ===
-- Criterio sem indice proprio (partes de Meio Ambiente) fica com indice vazio:
-- zero significaria "o municipio nao recebe", o que e falso.
ALTER TABLE tratada.repasse_icms ALTER COLUMN indice DROP NOT NULL;
ALTER TABLE tratada.repasse_icms ALTER COLUMN indice DROP DEFAULT;

-- === IEPHA: pontuacao por municipio e exercicio ===
CREATE TABLE IF NOT EXISTS tratada.pontuacao_patrimonio (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    exercicio           INTEGER NOT NULL,
    municipio           TEXT NOT NULL,          -- nome como esta no PDF
    politica_cultural   NUMERIC(6,2),           -- Quadro I-A (max 4)
    investimentos       NUMERIC(6,2),           -- Quadro I-B (max 3)
    inventario          NUMERIC(6,2),           -- Quadro II-A (max 2)
    protecao_municipal  NUMERIC(6,2),
    soma_tombamentos    NUMERIC(6,2),
    soma_registros      NUMERIC(6,2),
    educacao_difusao    NUMERIC(6,2),           -- Quadro III (max 2)
    pontuacao_total     NUMERIC(6,2) NOT NULL,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_pontuacao_patrimonio_exercicio
    ON tratada.pontuacao_patrimonio (exercicio);

-- === Cadastur: um prestador (pessoa juridica) por linha ===
-- Sem nome fantasia, endereco, telefone ou e-mail (LGPD, decisao 007).
CREATE TABLE IF NOT EXISTS tratada.oferta_cadastur (
    id                      BIGSERIAL PRIMARY KEY,
    envio_id                INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id                BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    data_referencia         DATE NOT NULL,      -- fim do trimestre do arquivo
    atividade               TEXT NOT NULL,
    cnpj                    TEXT NOT NULL,
    uf                      TEXT NOT NULL,
    municipio               TEXT NOT NULL,      -- nome como esta no arquivo
    situacao_cadastral      TEXT,
    situacao_atividade      TEXT,
    tipo_estabelecimento    TEXT,
    tipo_hospedagem         TEXT,
    unidades_habitacionais  INTEGER,
    leitos                  INTEGER,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_oferta_cadastur_municipio
    ON tratada.oferta_cadastur (uf, municipio);

-- === Novo CAGED: uma movimentacao (ou grupo) por linha ===
CREATE TABLE IF NOT EXISTS tratada.emprego_caged (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    competencia         DATE NOT NULL,          -- primeiro dia do mes
    cod_ibge6           TEXT NOT NULL,          -- CAGED usa 6 digitos
    subclasse_cnae      TEXT NOT NULL,
    saldo               INTEGER NOT NULL,       -- +1 admissao, -1 desligamento
    quantidade          INTEGER NOT NULL DEFAULT 1,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_emprego_caged_municipio
    ON tratada.emprego_caged (cod_ibge6, competencia);

-- === Prazos de conformidade (cada data com a sua fonte) ===
CREATE TABLE IF NOT EXISTS tratada.prazo_conformidade (
    id              BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id        BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    programa        TEXT NOT NULL,          -- ex.: ICMS Patrimonio Cultural
    etapa           TEXT NOT NULL,          -- ex.: entrega da documentacao
    data_limite     DATE,                   -- vazio = data a confirmar
    responsavel     TEXT,
    fonte           TEXT NOT NULL,          -- link ou documento de onde veio a data
    situacao_fonte  TEXT NOT NULL DEFAULT 'confirmada',  -- confirmada | a_confirmar
    observacao      TEXT,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);
