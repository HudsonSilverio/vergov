-- Migracao 002: Cria a tabela bruta.envios — porta de entrada de todo dado.
--
-- Todo arquivo que entra no sistema (publico ou da secretaria) vira um envio.
-- Cada envio tem um hash SHA-256 do arquivo original, pra evitar duplicatas.
-- O campo status controla a fila de processamento (FOR UPDATE SKIP LOCKED).
--
-- Status possiveis:
--   recebido       → arquivo chegou, aguardando processamento
--   processando    → leitor esta extraindo os dados
--   aprovado       → tudo certo, dados carregados
--   aprovado_com_avisos → carregado mas com rejeicoes abaixo do limite
--   com_problema   → erro na leitura, validacao ou conciliacao
--   repetido       → hash ja existia, envio ignorado

CREATE TABLE bruta.envios (
    envio_id        SERIAL PRIMARY KEY,
    -- identificacao
    origem          TEXT NOT NULL,              -- 'publica', 'secretaria', 'manual'
    fonte           TEXT NOT NULL,              -- ex: 'siconfi_rreo', 'fazenda_empenhos'
    secretaria      TEXT,                       -- NULL para dados publicos
    cod_ibge        TEXT,                       -- municipio (ex: '3162500')
    -- arquivo
    nome_arquivo    TEXT NOT NULL,
    hash_sha256     TEXT NOT NULL,
    tamanho_bytes   BIGINT,
    -- regra de leitura usada
    regra_id        TEXT,                       -- ex: 'siconfi_rreo_anexo_02'
    regra_versao    INTEGER,
    -- controle
    status          TEXT NOT NULL DEFAULT 'recebido',
    mensagem_erro   TEXT,
    -- quem e quando
    enviado_por     TEXT,                       -- usuario ou 'coletor_siconfi'
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indice unico no hash: mesmo arquivo nao entra duas vezes
CREATE UNIQUE INDEX idx_envios_hash ON bruta.envios (hash_sha256);

-- Indice pra fila de processamento: busca rapida por status
CREATE INDEX idx_envios_status ON bruta.envios (status) WHERE status = 'recebido';

-- Tabela de linhas extraidas do arquivo original (ligada ao envio)
CREATE TABLE bruta.linhas_extraidas (
    linha_id        BIGSERIAL PRIMARY KEY,
    envio_id        INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    -- origem exata no arquivo
    aba_ou_pagina   TEXT,                       -- nome da aba ou numero da pagina
    numero_linha    INTEGER,                    -- linha no arquivo original
    -- dado bruto
    dados           JSONB NOT NULL,             -- campos como vieram do arquivo
    -- rastreabilidade
    regra_id        TEXT,
    regra_versao    INTEGER,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_linhas_envio ON bruta.linhas_extraidas (envio_id);
