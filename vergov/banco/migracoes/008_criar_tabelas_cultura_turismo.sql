-- Migracao 008: Tabelas Silver para dados da Secretaria de Cultura e Turismo.
--
-- 7 tabelas novas em tratada, uma para cada tipo de dado que a secretaria
-- pode enviar via CSV/Excel. Seguem o mesmo padrao de tratada.despesa_funcao:
-- cada linha referencia o envio e a linha original na bruta.

-- === ORCAMENTO DA SECRETARIA ===

CREATE TABLE tratada.orcamento_secretaria (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    exercicio           INTEGER NOT NULL,
    funcao              TEXT NOT NULL,
    subfuncao           TEXT NOT NULL,
    programa            TEXT NOT NULL,
    acao                TEXT NOT NULL,
    dotacao_inicial     NUMERIC(18,2) NOT NULL DEFAULT 0,
    credito_adicional   NUMERIC(18,2) NOT NULL DEFAULT 0,
    dotacao_atualizada  NUMERIC(18,2) NOT NULL DEFAULT 0,
    empenhado           NUMERIC(18,2) NOT NULL DEFAULT 0,
    liquidado           NUMERIC(18,2) NOT NULL DEFAULT 0,
    pago                NUMERIC(18,2) NOT NULL DEFAULT 0,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_orcamento_secretaria_exercicio
    ON tratada.orcamento_secretaria (exercicio);

-- === EVENTOS ===

CREATE TABLE tratada.evento (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    evento_id_externo   TEXT,
    nome                TEXT NOT NULL,
    tipo                TEXT NOT NULL,
    data_inicio         DATE,
    data_fim            DATE,
    orcamento_previsto  NUMERIC(18,2) DEFAULT 0,
    despesa_realizada   NUMERIC(18,2) DEFAULT 0,
    publico_estimado    INTEGER,
    publico_real        INTEGER,
    patrocinio_captado  NUMERIC(18,2) DEFAULT 0,
    local               TEXT,
    status              TEXT NOT NULL DEFAULT 'planejado',
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_evento_tipo ON tratada.evento (tipo);
CREATE INDEX idx_evento_status ON tratada.evento (status);

-- === PATRIMONIO HISTORICO ===

CREATE TABLE tratada.patrimonio (
    id                      BIGSERIAL PRIMARY KEY,
    envio_id                INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id                BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    bem_id_externo          TEXT,
    nome                    TEXT NOT NULL,
    tipo                    TEXT NOT NULL,
    endereco                TEXT,
    tombamento              TEXT NOT NULL,
    ano_tombamento          INTEGER,
    estado_conservacao      TEXT NOT NULL,
    ultima_vistoria         DATE,
    intervencao_necessaria  BOOLEAN DEFAULT false,
    custo_estimado_restauro NUMERIC(18,2) DEFAULT 0,
    responsavel             TEXT,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_patrimonio_estado ON tratada.patrimonio (estado_conservacao);

-- === EDITAIS DE FOMENTO CULTURAL ===

CREATE TABLE tratada.edital_fomento (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    edital_id_externo   TEXT,
    nome_edital         TEXT NOT NULL,
    lei_base            TEXT NOT NULL,
    valor_total         NUMERIC(18,2) DEFAULT 0,
    vagas               INTEGER DEFAULT 0,
    data_abertura       DATE,
    data_encerramento   DATE,
    inscritos           INTEGER DEFAULT 0,
    aprovados           INTEGER DEFAULT 0,
    valor_por_projeto   NUMERIC(18,2) DEFAULT 0,
    status              TEXT NOT NULL DEFAULT 'aberto',
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_edital_status ON tratada.edital_fomento (status);

-- === VISITACAO EM PONTOS TURISTICOS ===

CREATE TABLE tratada.visitacao (
    id                      BIGSERIAL PRIMARY KEY,
    envio_id                INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id                BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    ponto_id_externo        TEXT,
    nome                    TEXT NOT NULL,
    tipo                    TEXT NOT NULL,
    mes                     INTEGER NOT NULL,
    ano                     INTEGER NOT NULL,
    visitantes              INTEGER DEFAULT 0,
    receita_ingresso        NUMERIC(18,2) DEFAULT 0,
    horario_funcionamento   TEXT,
    necessita_manutencao    BOOLEAN DEFAULT false,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_visitacao_periodo ON tratada.visitacao (ano, mes);

-- === CONTRATOS DA SECRETARIA ===

CREATE TABLE tratada.contrato (
    id                  BIGSERIAL PRIMARY KEY,
    envio_id            INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id            BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    contrato_id_externo TEXT,
    fornecedor          TEXT NOT NULL,
    cnpj                TEXT,
    objeto              TEXT NOT NULL,
    tipo                TEXT NOT NULL,
    valor               NUMERIC(18,2) DEFAULT 0,
    data_inicio         DATE,
    data_fim            DATE,
    evento_relacionado  TEXT,
    situacao            TEXT NOT NULL DEFAULT 'vigente',
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_contrato_situacao ON tratada.contrato (situacao);

-- === PESSOAL DA SECRETARIA ===

CREATE TABLE tratada.pessoal (
    id              BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    linha_id        BIGINT REFERENCES bruta.linhas_extraidas (linha_id),
    matricula       TEXT NOT NULL,
    cargo           TEXT NOT NULL,
    vinculo         TEXT NOT NULL,
    lotacao         TEXT NOT NULL,
    salario_bruto   NUMERIC(18,2) DEFAULT 0,
    data_admissao   DATE,
    ativo           BOOLEAN DEFAULT true,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_pessoal_lotacao ON tratada.pessoal (lotacao);
CREATE INDEX idx_pessoal_vinculo ON tratada.pessoal (vinculo);
