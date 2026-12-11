-- Migracao 009: Views novas para dados de cultura e turismo.
--
-- Adiciona views no schema sec_cultura_turismo para os novos tipos de dado:
-- orcamento, eventos, patrimonio, editais, visitacao, contratos, pessoal e alertas.
-- Tambem recria as views originais (007) que sao invalidadas pelo dbt build.

-- Recriar views originais (invalidadas pelo dbt build — decisao 005)
CREATE OR REPLACE VIEW sec_cultura_turismo.v_despesa_funcao AS
SELECT
    cod_ibge, exercicio, bimestre, funcao_subfuncao,
    dotacao_inicial, dotacao_atualizada, empenhado, liquidado, pct_execucao
FROM pronta.fato_despesa_funcao
WHERE cod_ibge = '3168804';

CREATE OR REPLACE VIEW sec_cultura_turismo.v_despesa_pessoal AS
SELECT
    cod_ibge, exercicio, quadrimestre, conta_rgf, cod_conta,
    poder, instituicao, total_12_meses, pct_rcl
FROM pronta.fato_despesa_pessoal
WHERE cod_ibge = '3168804';

CREATE OR REPLACE VIEW sec_cultura_turismo.v_indicador_pessoal_rcl AS
SELECT
    cod_ibge, exercicio, quadrimestre, indicador,
    despesa_pessoal_12m, percentual_rcl, limite_maximo, situacao
FROM pronta.indicador_pessoal_rcl
WHERE cod_ibge = '3168804';

CREATE OR REPLACE VIEW sec_cultura_turismo.v_execucao_funcao AS
SELECT
    cod_ibge, exercicio, bimestre, funcao_subfuncao,
    dotacao_atualizada, empenhado, pct_execucao, situacao_execucao
FROM pronta.indicador_execucao_funcao
WHERE cod_ibge = '3168804';

CREATE OR REPLACE VIEW sec_cultura_turismo.v_alertas AS
SELECT
    cod_ibge, exercicio, periodo, tipo_periodo,
    indicador, valor_atual, valor_referencia,
    situacao, gravidade, mensagem
FROM pronta.alertas_fiscais
WHERE cod_ibge = '3168804';

CREATE OR REPLACE VIEW sec_cultura_turismo.v_municipio AS
SELECT cod_ibge, nome, uf, populacao, microrregiao
FROM pronta.dim_municipio
WHERE cod_ibge = '3168804';

-- === VIEWS NOVAS: dados da secretaria de cultura e turismo ===

-- Orcamento da secretaria
CREATE OR REPLACE VIEW sec_cultura_turismo.v_orcamento_secretaria AS
SELECT
    orcamento_id, exercicio, funcao, subfuncao, programa, acao,
    dotacao_inicial, credito_adicional, dotacao_atualizada,
    empenhado, liquidado, pago, pct_execucao
FROM pronta.fato_orcamento_secretaria;

-- Eventos
CREATE OR REPLACE VIEW sec_cultura_turismo.v_eventos AS
SELECT
    evento_id, evento_id_externo, nome, tipo,
    data_inicio, data_fim, exercicio,
    orcamento_previsto, despesa_realizada,
    publico_estimado, publico_real,
    patrocinio_captado, local, status,
    pct_execucao_evento, pct_publico_atingido
FROM pronta.fato_eventos;

-- Patrimonio
CREATE OR REPLACE VIEW sec_cultura_turismo.v_patrimonio AS
SELECT
    patrimonio_id, bem_id_externo, nome, tipo, endereco,
    tombamento, ano_tombamento, estado_conservacao,
    ultima_vistoria, intervencao_necessaria,
    custo_estimado_restauro, responsavel, prioridade_restauro
FROM pronta.dim_patrimonio;

-- Editais de fomento
CREATE OR REPLACE VIEW sec_cultura_turismo.v_editais AS
SELECT
    edital_id, edital_id_externo, nome_edital, lei_base,
    valor_total, vagas, data_abertura, data_encerramento,
    exercicio, inscritos, aprovados,
    valor_por_projeto, status, taxa_aprovacao
FROM pronta.fato_editais;

-- Visitacao
CREATE OR REPLACE VIEW sec_cultura_turismo.v_visitacao AS
SELECT
    visitacao_id, ponto_id_externo, nome, tipo,
    mes, ano, visitantes, receita_ingresso,
    horario_funcionamento, necessita_manutencao
FROM pronta.fato_visitacao;

-- Contratos
CREATE OR REPLACE VIEW sec_cultura_turismo.v_contratos AS
SELECT
    contrato_id, contrato_id_externo, fornecedor, cnpj,
    objeto, tipo, valor, data_inicio, data_fim,
    evento_relacionado, situacao, dias_restantes
FROM pronta.fato_contratos;

-- Pessoal
CREATE OR REPLACE VIEW sec_cultura_turismo.v_pessoal AS
SELECT
    pessoal_id, matricula, cargo, vinculo, lotacao,
    salario_bruto, data_admissao, ativo, anos_servico
FROM pronta.fato_pessoal;

-- Alertas da secretaria
CREATE OR REPLACE VIEW sec_cultura_turismo.v_alertas_secretaria AS
SELECT
    tipo_alerta, gravidade, mensagem,
    valor_referencia, data_referencia
FROM pronta.alertas_secretaria;

-- Atualizar permissoes da role (inclui views novas)
GRANT SELECT ON ALL TABLES IN SCHEMA sec_cultura_turismo TO sec_cultura_turismo_ro;
