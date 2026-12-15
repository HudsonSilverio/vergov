-- Migracao 012: Despesa anual por funcao/subfuncao (SICONFI DCA Anexo I-E).
--
-- Grao: municipio x exercicio x funcao/subfuncao x coluna (empenhada, liquidada...).
-- Fonte: API do SICONFI, endpoint /dca (coletor siconfi.py, coletar_dca).
-- Tabela separada de tratada.despesa_funcao porque o DCA e anual (sem bimestre)
-- e o cod_conta da API vem sempre "TotalDespesas": o codigo da funcao
-- e extraido do texto da conta pelo contrato Pydantic (decisao 010).

CREATE TABLE IF NOT EXISTS tratada.despesa_funcao_anual (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    exercicio           INTEGER NOT NULL,
    cod_ibge            TEXT NOT NULL,
    instituicao         TEXT,
    coluna              TEXT NOT NULL,
    conta               TEXT NOT NULL,
    funcao_codigo       TEXT NOT NULL,
    subfuncao_codigo    TEXT,
    valor               NUMERIC(18,2) NOT NULL DEFAULT 0,
    populacao           INTEGER,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_despesa_funcao_anual_ibge_exercicio
    ON tratada.despesa_funcao_anual (cod_ibge, exercicio);

CREATE INDEX IF NOT EXISTS idx_despesa_funcao_anual_funcao
    ON tratada.despesa_funcao_anual (funcao_codigo, subfuncao_codigo);

COMMENT ON TABLE tratada.despesa_funcao_anual IS
    'Despesa anual por funcao/subfuncao do SICONFI DCA Anexo I-E (empenhada, '
    'liquidada, paga e restos a pagar). Uma linha por conta x coluna.';
