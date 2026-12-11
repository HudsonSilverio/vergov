-- Migracao 007: Schema isolado para Secretaria de Cultura e Turismo de Tiradentes.
--
-- Regra 5 do CLAUDE.md: "Isolamento garantido pelo banco: um usuario de banco
-- por secretaria, acesso so as views sec_<secretaria>."
--
-- Cria views filtradas que mostram apenas dados de Tiradentes (cod_ibge = '3168804').
-- Cria role com SELECT apenas nessas views.

CREATE SCHEMA IF NOT EXISTS sec_cultura_turismo;

-- View: despesa por funcao (RREO)
CREATE OR REPLACE VIEW sec_cultura_turismo.v_despesa_funcao AS
SELECT
    cod_ibge, exercicio, bimestre, funcao_subfuncao,
    dotacao_inicial, dotacao_atualizada, empenhado, liquidado, pct_execucao
FROM pronta.fato_despesa_funcao
WHERE cod_ibge = '3168804';

-- View: despesa com pessoal (RGF)
CREATE OR REPLACE VIEW sec_cultura_turismo.v_despesa_pessoal AS
SELECT
    cod_ibge, exercicio, quadrimestre, conta_rgf, cod_conta,
    poder, instituicao, total_12_meses, pct_rcl
FROM pronta.fato_despesa_pessoal
WHERE cod_ibge = '3168804';

-- View: indicador pessoal/RCL
CREATE OR REPLACE VIEW sec_cultura_turismo.v_indicador_pessoal_rcl AS
SELECT
    cod_ibge, exercicio, quadrimestre, indicador,
    despesa_pessoal_12m, percentual_rcl, limite_maximo, situacao
FROM pronta.indicador_pessoal_rcl
WHERE cod_ibge = '3168804';

-- View: execucao por funcao
CREATE OR REPLACE VIEW sec_cultura_turismo.v_execucao_funcao AS
SELECT
    cod_ibge, exercicio, bimestre, funcao_subfuncao,
    dotacao_atualizada, empenhado, pct_execucao, situacao_execucao
FROM pronta.indicador_execucao_funcao
WHERE cod_ibge = '3168804';

-- View: alertas fiscais
CREATE OR REPLACE VIEW sec_cultura_turismo.v_alertas AS
SELECT
    cod_ibge, exercicio, periodo, tipo_periodo,
    indicador, valor_atual, valor_referencia,
    situacao, gravidade, mensagem
FROM pronta.alertas_fiscais
WHERE cod_ibge = '3168804';

-- View: municipio (dimensao)
CREATE OR REPLACE VIEW sec_cultura_turismo.v_municipio AS
SELECT cod_ibge, nome, uf, populacao, microrregiao
FROM pronta.dim_municipio
WHERE cod_ibge = '3168804';

-- Role de leitura para a secretaria
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sec_cultura_turismo_ro') THEN
        CREATE ROLE sec_cultura_turismo_ro NOLOGIN;
    END IF;
END
$$;

-- Permissoes: SELECT apenas no schema da secretaria
GRANT USAGE ON SCHEMA sec_cultura_turismo TO sec_cultura_turismo_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA sec_cultura_turismo TO sec_cultura_turismo_ro;

-- Revoga acesso a outros schemas (garantia extra)
REVOKE ALL ON SCHEMA bruta FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA tratada FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA pronta FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA operacao FROM sec_cultura_turismo_ro;
REVOKE ALL ON SCHEMA auditoria FROM sec_cultura_turismo_ro;
