-- Views da Secretaria de Turismo, Cultura, Esporte e Lazer (schema sec_cultura_turismo).
--
-- Recriadas depois de cada dbt build por vergov.banco.views (decisao 012).
-- Schema, papel e permissoes ficam na migracao 007/013.
--
-- Isolamento (regra 5): o painel le so daqui, com SET ROLE sec_cultura_turismo_ro.
-- O municipio da secretaria vem de operacao.secretarias (nada de cod_ibge no codigo).
-- Dado publico de outros municipios so aparece nas views de comparacao (v_comparativo_*),
-- porque e publico e a demo compara Tiradentes com os vizinhos (decisao 015).

-- === Dado fiscal publico (SICONFI) do municipio ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_despesa_funcao AS
SELECT
    cod_ibge, exercicio, bimestre, funcao_subfuncao,
    dotacao_inicial, dotacao_atualizada, empenhado, liquidado, pct_execucao,
    envio_id
FROM pronta.fato_despesa_funcao
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_despesa_pessoal AS
SELECT
    cod_ibge, exercicio, quadrimestre, conta_rgf, cod_conta,
    poder, instituicao, total_12_meses, pct_rcl,
    envio_id
FROM pronta.fato_despesa_pessoal
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_indicador_pessoal_rcl AS
SELECT
    cod_ibge, exercicio, quadrimestre, indicador,
    despesa_pessoal_12m, percentual_rcl, limite_maximo, situacao
FROM pronta.indicador_pessoal_rcl
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_execucao_funcao AS
SELECT
    cod_ibge, exercicio, bimestre, funcao_subfuncao,
    dotacao_atualizada, empenhado, pct_execucao, situacao_execucao
FROM pronta.indicador_execucao_funcao
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_alertas AS
SELECT
    cod_ibge, exercicio, periodo, tipo_periodo,
    indicador, valor_atual, valor_referencia,
    situacao, gravidade, mensagem
FROM pronta.alertas_fiscais
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_municipio AS
SELECT cod_ibge, nome, uf, populacao, microrregiao
FROM pronta.dim_municipio
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- === Dados enviados pela secretaria ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_orcamento_secretaria AS
SELECT
    orcamento_id, exercicio, funcao, subfuncao, programa, acao,
    dotacao_inicial, credito_adicional, dotacao_atualizada,
    empenhado, liquidado, pago, pct_execucao,
    envio_id, cod_ibge
FROM pronta.fato_orcamento_secretaria
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_eventos AS
SELECT
    evento_id, evento_id_externo, nome, tipo,
    data_inicio, data_fim, exercicio,
    orcamento_previsto, despesa_realizada,
    publico_estimado, publico_real,
    patrocinio_captado, local, status,
    pct_execucao_evento, pct_publico_atingido,
    origem_recurso, situacao_prestacao_contas, custo_por_participante,
    envio_id, cod_ibge
FROM pronta.fato_eventos
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_patrimonio AS
SELECT
    patrimonio_id, bem_id_externo, nome, tipo, endereco,
    tombamento, ano_tombamento, estado_conservacao,
    ultima_vistoria, intervencao_necessaria,
    custo_estimado_restauro, responsavel, prioridade_restauro,
    envio_id, cod_ibge
FROM pronta.dim_patrimonio
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_editais AS
SELECT
    edital_id, edital_id_externo, nome_edital, lei_base,
    valor_total, vagas, data_abertura, data_encerramento,
    exercicio, inscritos, aprovados,
    valor_por_projeto, status, taxa_aprovacao,
    valor_pago, pct_pago, prazo_prestacao_contas, dias_para_prestacao_contas,
    envio_id, cod_ibge
FROM pronta.fato_editais
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_visitacao AS
SELECT
    visitacao_id, ponto_id_externo, nome, tipo,
    mes, ano, visitantes, receita_ingresso,
    horario_funcionamento, necessita_manutencao,
    ano_mes, envio_id, cod_ibge
FROM pronta.fato_visitacao
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_contratos AS
SELECT
    contrato_id, contrato_id_externo, fornecedor, cnpj,
    objeto, tipo, valor, data_inicio, data_fim,
    evento_relacionado, situacao, dias_restantes,
    envio_id, cod_ibge
FROM pronta.fato_contratos
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_pessoal AS
SELECT
    pessoal_id, matricula, cargo, vinculo, lotacao,
    salario_bruto, data_admissao, ativo, anos_servico,
    envio_id, cod_ibge
FROM pronta.fato_pessoal
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_alertas_secretaria AS
SELECT
    tipo_alerta, gravidade, mensagem,
    valor_referencia, data_referencia, cod_ibge
FROM pronta.alertas_secretaria
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- === ICMS da Lei Robin Hood (real) ===

-- So os criterios da area (Turismo, Patrimonio Cultural, Esportes).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_repasse_icms AS
SELECT
    repasse_id, cod_ibge, ano, mes, criterio, indice, valor_rs, fonte,
    ano_mes, envio_id
FROM pronta.fato_repasse_icms
WHERE area_turismo
  AND cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- ICMS total do municipio por mes (todos os criterios): base do TUR02.
CREATE OR REPLACE VIEW sec_cultura_turismo.v_icms_total_mensal AS
SELECT
    cod_ibge, ano, mes, ano_mes,
    sum(valor_rs)                                   AS icms_total_rs,
    sum(valor_rs) FILTER (WHERE area_turismo)       AS icms_area_rs
FROM pronta.fato_repasse_icms
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo')
GROUP BY cod_ibge, ano, mes, ano_mes;

-- Comparacao regional (dado publico de todos os municipios coletados).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_comparativo_icms AS
SELECT
    f.cod_ibge, m.nome AS municipio, f.ano, f.mes, f.ano_mes,
    f.criterio, f.indice, f.valor_rs, f.fonte
FROM pronta.fato_repasse_icms f
LEFT JOIN pronta.dim_municipio m ON m.cod_ibge = f.cod_ibge
WHERE f.area_turismo;

-- === Fontes publicas da demo (D2) ===

-- TUR04: pontuacao do ICMS Patrimonio Cultural (publica: todos os municipios).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_comparativo_patrimonio AS
SELECT f.cod_ibge, m.nome AS municipio, f.exercicio, f.politica_cultural, f.investimentos,
       f.inventario, f.soma_tombamentos, f.soma_registros, f.educacao_difusao,
       f.pontuacao_total, f.fonte
FROM pronta.fato_pontuacao_patrimonio f
LEFT JOIN pronta.dim_municipio m ON m.cod_ibge = f.cod_ibge;

-- TUR05: gasto da area no SICONFI (publico: todos os municipios coletados).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_comparativo_gasto_area AS
SELECT g.cod_ibge, m.nome AS municipio, m.populacao, g.exercicio,
       g.cultura_empenhado, g.desporto_lazer_empenhado, g.turismo_empenhado,
       g.total_empenhado, g.total_pago, g.fonte
FROM pronta.indicador_gasto_area_turismo g
LEFT JOIN pronta.dim_municipio m ON m.cod_ibge = g.cod_ibge;

-- TUR14: oferta cadastrada no Cadastur (publica: so contagens).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_comparativo_oferta AS
SELECT o.cod_ibge, m.nome AS municipio, o.data_referencia, o.atividade, o.quantidade,
       o.quantidade_regular, o.unidades_habitacionais, o.leitos, o.fonte
FROM pronta.fato_oferta_cadastur o
LEFT JOIN pronta.dim_municipio m ON m.cod_ibge = o.cod_ibge;

-- TUR13: empregos formais no turismo (publico, municipios coletados).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_comparativo_emprego AS
SELECT e.cod_ibge, m.nome AS municipio, e.ano_mes, e.grupo, e.admissoes,
       e.desligamentos, e.saldo, e.fonte
FROM pronta.fato_emprego_turismo e
LEFT JOIN pronta.dim_municipio m ON m.cod_ibge = e.cod_ibge;

-- Prazos de conformidade da secretaria (estaduais + editais).
CREATE OR REPLACE VIEW sec_cultura_turismo.v_prazos AS
SELECT prazo_chave, programa, etapa, data_limite, dias_restantes, responsavel, fonte,
       situacao_fonte, observacao, simulado
FROM pronta.dim_prazo_conformidade
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- === Rotina da secretaria (kit simulado, D3) ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_ocupacao AS
SELECT ocupacao_id, ano, mes, ano_mes, pousada, uh_disponiveis, uh_ocupadas_uteis,
       uh_ocupadas_fds, dias_uteis, dias_fds, fds_preenchido, diarias_vendidas, hospedes,
       receita_hospedagem, uf_origem_principal, taxa_ocupacao_uteis, taxa_ocupacao_fds,
       simulado, envio_id
FROM pronta.fato_ocupacao
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_indicador_ocupacao AS
SELECT ano, mes, ano_mes, pousadas_amostra, uhs_amostra, taxa_ocupacao, taxa_ocupacao_uteis,
       taxa_ocupacao_fds, diarias, hospedes_amostra, receita, diaria_media, revpar,
       uhs_cadastur, hospedes_estimados, formula_hospedes_estimados,
       media_mesmo_mes_anos_anteriores, pousadas_sem_fds, simulado
FROM pronta.indicador_ocupacao_mensal
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

CREATE OR REPLACE VIEW sec_cultura_turismo.v_atendimento_cat AS
SELECT data, ano_mes, ponto_atendimento, tipo_publico, uf_pais_origem, quantidade,
       simulado, envio_id
FROM pronta.fato_atendimento_cat
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- === Alertas da area de turismo (5 partes montadas no painel) ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_alertas_turismo AS
SELECT alerta_chave, tipo, nivel, simulado, data_alerta, fonte, parametros
FROM pronta.alertas_turismo
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- === Envios da secretaria (historico do upload) ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_envios AS
SELECT
    e.envio_id,
    e.nome_arquivo,
    e.status,
    e.mensagem_erro,
    e.regra_id,
    e.tamanho_bytes,
    e.criado_em,
    e.atualizado_em,
    COALESCE(le.total_linhas, 0)    AS total_linhas,
    COALESCE(rej.total_rejeicoes, 0) AS total_rejeicoes,
    COALESCE(rep.total_repetidos, 0) AS total_repetidos
FROM bruta.envios e
LEFT JOIN (
    SELECT envio_id, COUNT(*) AS total_linhas
    FROM bruta.linhas_extraidas GROUP BY envio_id
) le ON le.envio_id = e.envio_id
LEFT JOIN (
    SELECT envio_id, COUNT(DISTINCT linha_id) AS total_rejeicoes
    FROM tratada.rejeicoes GROUP BY envio_id
) rej ON rej.envio_id = e.envio_id
LEFT JOIN (
    SELECT envio_original_id, COUNT(*) AS total_repetidos
    FROM bruta.envios_repetidos GROUP BY envio_original_id
) rep ON rep.envio_original_id = e.envio_id
WHERE e.secretaria = 'cultura_turismo';

CREATE OR REPLACE VIEW sec_cultura_turismo.v_rejeicoes AS
SELECT r.envio_id, r.linha_id, l.numero_linha, l.aba_ou_pagina, r.campo,
       r.valor_original, r.motivo, r.criado_em
FROM tratada.rejeicoes r
JOIN bruta.envios e ON e.envio_id = r.envio_id
LEFT JOIN bruta.linhas_extraidas l ON l.linha_id = r.linha_id
WHERE e.secretaria = 'cultura_turismo';

-- === ISO 37120:2018 (decisao 023) ===

CREATE OR REPLACE VIEW sec_cultura_turismo.v_indicador_iso AS
SELECT
    indicador_id, numero_iso, ano, valor, numerador, denominador, unidade,
    tipo_dado, simulado, situacao, ano_completo, fonte, formula, cod_ibge
FROM pronta.indicador_iso_cultura_turismo
WHERE cod_ibge = (SELECT cod_ibge FROM operacao.secretarias WHERE secretaria = 'cultura_turismo');

-- === Permissoes (views recriadas perdem os GRANTs) ===
-- So as views atuais; as *_legado (migracao 013) ficam sem acesso.
GRANT USAGE ON SCHEMA sec_cultura_turismo TO sec_cultura_turismo_ro;
DO $$
DECLARE
    nome TEXT;
BEGIN
    FOR nome IN
        SELECT viewname FROM pg_views
        WHERE schemaname = 'sec_cultura_turismo' AND viewname NOT LIKE '%\_legado'
    LOOP
        EXECUTE format('GRANT SELECT ON sec_cultura_turismo.%I TO sec_cultura_turismo_ro', nome);
        EXECUTE format('REVOKE ALL ON sec_cultura_turismo.%I FROM PUBLIC', nome);
    END LOOP;
END
$$;
