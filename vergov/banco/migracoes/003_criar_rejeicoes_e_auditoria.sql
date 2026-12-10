-- Migracao 003: Tabela de rejeicoes (Silver) e esquema de auditoria.
--
-- Rejeicoes: quando o contrato Pydantic valida as linhas extraidas,
-- as que falham vao pra tratada.rejeicoes com o motivo exato.
-- O servidor da prefeitura ve esses erros no painel ("linha 42: valor negativo").
--
-- Auditoria: registro permanente de tudo que acontece no sistema.
-- So INSERT, nunca apaga (regra 8 do CLAUDE.md).

-- === REJEICOES (camada Silver) ===

CREATE TABLE tratada.rejeicoes (
    rejeicao_id     BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id        BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    -- onde esta o erro
    campo           TEXT NOT NULL,              -- ex: 'valor_empenhado'
    -- o que esta errado
    valor_original  TEXT,                       -- o que veio no arquivo
    motivo          TEXT NOT NULL,              -- ex: 'valor negativo', 'campo vazio'
    -- contexto
    gravidade       TEXT NOT NULL DEFAULT 'erro',  -- 'erro' ou 'aviso'
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_rejeicoes_envio ON tratada.rejeicoes (envio_id);

-- === AUDITORIA ===
-- Tabela dentro do mesmo banco por enquanto (o PRD menciona banco separado,
-- mas para a Fatia 0 fica no mesmo banco, no esquema proprio).
-- Decisao registrada em docs/decisoes.md.

CREATE SCHEMA IF NOT EXISTS auditoria;

-- Registro de perguntas feitas a IA
CREATE TABLE auditoria.perguntas (
    pergunta_id     BIGSERIAL PRIMARY KEY,
    secretaria      TEXT,
    usuario         TEXT,
    pergunta        TEXT NOT NULL,
    funcao_escolhida TEXT,                     -- qual funcao de consultas/ a IA escolheu
    resposta        TEXT,
    verificacao_ok  BOOLEAN,                   -- a verificacao de numeros passou?
    modelo_usado    TEXT,                       -- ex: 'ollama/llama3'
    chamadas_modelo INTEGER,                    -- deve ser <= 2
    duracao_ms      INTEGER,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Registro de acessos (inclusive negados)
CREATE TABLE auditoria.acessos (
    acesso_id       BIGSERIAL PRIMARY KEY,
    usuario         TEXT,
    secretaria      TEXT,
    acao            TEXT NOT NULL,              -- ex: 'login', 'consulta', 'envio_arquivo'
    recurso         TEXT,                       -- ex: 'sec_fazenda.vw_indicadores'
    permitido       BOOLEAN NOT NULL,
    motivo_recusa   TEXT,                       -- ex: 'secretaria diferente'
    ip              TEXT,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Registro de consultas executadas
CREATE TABLE auditoria.consultas (
    consulta_id     BIGSERIAL PRIMARY KEY,
    usuario         TEXT,
    secretaria      TEXT,
    funcao          TEXT NOT NULL,              -- ex: 'indicador_legal'
    parametros      JSONB,                      -- ex: {"indicador": "educacao_25", "exercicio": 2024}
    duracao_ms      INTEGER,
    linhas_retorno  INTEGER,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);
