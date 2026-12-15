-- Migracao 013: pipeline unico de envios (decisoes 012, 013 e 014).
--
-- 1. Envio guarda onde esta o arquivo original e ganha o status 'lido'
--    (leitor terminou, falta validar). Antes o leitor marcava 'aprovado'
--    e o validador nunca mudava o status: rodar o validador duas vezes
--    duplicava as linhas na tratada.
-- 2. Reenvio identico (mesmo hash) fica registrado em bruta.envios_repetidos,
--    sem apagar nem reprocessar nada.
-- 3. BOH ganha ano e mes (a ocupacao e mensal; o periodo vem do nome do arquivo).
-- 4. Rejeicao guarda a regra usada (rastreabilidade, regra 3).
-- 5. Cada secretaria sabe o seu municipio e o seu papel de banco (regra 5),
--    em vez de cod_ibge escrito nas views.
-- 6. Views antigas que liam a tratada direto sao renomeadas para *_legado
--    (nao e DROP); as novas ficam em vergov/banco/views/.

-- === 1. Envios ===
-- Status possiveis (coluna bruta.envios.status):
--   recebido            -> registrado, aguardando o leitor
--   processando         -> leitor em execucao
--   lido                -> leitor terminou; aguardando validacao
--   aprovado            -> validado e carregado sem rejeicoes
--   aprovado_com_avisos -> carregado, com rejeicoes ou conciliacao que nao bateu
--   com_problema        -> erro na leitura, validacao ou nenhuma linha valida
ALTER TABLE bruta.envios ADD COLUMN IF NOT EXISTS caminho_arquivo TEXT;

-- O coletor antigo do Robin Hood gravava 'processado', fora da lista.
UPDATE bruta.envios SET status = 'aprovado' WHERE status = 'processado';

CREATE INDEX IF NOT EXISTS idx_envios_secretaria ON bruta.envios (secretaria, cod_ibge);

-- === 2. Reenvios identicos ===
CREATE TABLE IF NOT EXISTS bruta.envios_repetidos (
    repetido_id         BIGSERIAL PRIMARY KEY,
    envio_original_id   INTEGER NOT NULL REFERENCES bruta.envios (envio_id),
    nome_arquivo        TEXT NOT NULL,
    secretaria          TEXT,
    enviado_por         TEXT,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- === 3. BOH mensal ===
ALTER TABLE tratada.ocupacao_hoteleira ADD COLUMN IF NOT EXISTS ano INTEGER;
ALTER TABLE tratada.ocupacao_hoteleira ADD COLUMN IF NOT EXISTS mes INTEGER;

-- === 3b. Campos que a demo de Tiradentes pede (secao 5) ===
-- Evento: origem do recurso (proprio, ICMS, PNAB, incentivo) e prestacao de contas.
ALTER TABLE tratada.evento ADD COLUMN IF NOT EXISTS origem_recurso TEXT;
ALTER TABLE tratada.evento ADD COLUMN IF NOT EXISTS situacao_prestacao_contas TEXT;
-- Edital: quanto ja foi pago e o prazo da prestacao de contas.
ALTER TABLE tratada.edital_fomento ADD COLUMN IF NOT EXISTS valor_pago NUMERIC(18,2);
ALTER TABLE tratada.edital_fomento ADD COLUMN IF NOT EXISTS prazo_prestacao_contas DATE;

-- === 4. Rejeicao com regra; origem da linha no repasse de ICMS ===
ALTER TABLE tratada.rejeicoes ADD COLUMN IF NOT EXISTS regra_id TEXT;
ALTER TABLE tratada.repasse_icms
    ADD COLUMN IF NOT EXISTS linha_id BIGINT REFERENCES bruta.linhas_extraidas (linha_id);

-- === 5. Secretarias ===
CREATE TABLE IF NOT EXISTS operacao.secretarias (
    secretaria      TEXT PRIMARY KEY,           -- ex: 'cultura_turismo'
    cod_ibge        TEXT NOT NULL,              -- municipio da secretaria
    nome_exibicao   TEXT NOT NULL,
    papel_banco     TEXT NOT NULL               -- papel usado pelas consultas
);

INSERT INTO operacao.secretarias (secretaria, cod_ibge, nome_exibicao, papel_banco)
VALUES (
    'cultura_turismo',
    '3168804',
    'Turismo, Cultura, Esporte e Lazer',
    'sec_cultura_turismo_ro'
)
ON CONFLICT (secretaria) DO NOTHING;

-- O usuario da aplicacao precisa poder assumir o papel da secretaria
-- (SET ROLE em vergov/consultas). Num superusuario isso nao muda nada.
GRANT sec_cultura_turismo_ro TO CURRENT_USER;

-- Catalogo ISO 37120 e referencia publica: a secretaria pode ler.
GRANT USAGE ON SCHEMA catalogo_iso TO sec_cultura_turismo_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA catalogo_iso TO sec_cultura_turismo_ro;

-- === 6. Views antigas que liam a tratada direto ===
ALTER VIEW IF EXISTS sec_cultura_turismo.v_repasse_icms
    RENAME TO v_repasse_icms_legado;
ALTER VIEW IF EXISTS sec_cultura_turismo.v_atendimento_cat
    RENAME TO v_atendimento_cat_legado;
ALTER VIEW IF EXISTS sec_cultura_turismo.v_ocupacao_hoteleira
    RENAME TO v_ocupacao_hoteleira_legado;

-- As legadas nao filtram municipio: a secretaria deixa de ve-las.
DO $$
DECLARE
    nome TEXT;
BEGIN
    FOREACH nome IN ARRAY ARRAY[
        'v_repasse_icms_legado', 'v_atendimento_cat_legado', 'v_ocupacao_hoteleira_legado'
    ] LOOP
        IF EXISTS (
            SELECT 1 FROM pg_views
            WHERE schemaname = 'sec_cultura_turismo' AND viewname = nome
        ) THEN
            EXECUTE format(
                'REVOKE ALL ON sec_cultura_turismo.%I FROM sec_cultura_turismo_ro', nome
            );
        END IF;
    END LOOP;
END
$$;
