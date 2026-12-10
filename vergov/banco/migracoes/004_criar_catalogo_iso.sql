-- Migracao 004: Catalogo ISO 37120 e mapeamento com fontes de dados.
--
-- A ISO 37120 define indicadores para cidades sustentaveis.
-- Cada secretaria alimenta um subconjunto desses indicadores.
-- O catalogo mapeia:
--   indicador ISO → qual secretaria → qual dado é necessario → de onde vem
--
-- Isso permite mostrar ao gestor:
--   "Com os dados que voce ja tem, voce alimenta estes indicadores da ISO"

CREATE SCHEMA IF NOT EXISTS catalogo_iso;

-- Tabela principal: indicadores da ISO 37120
CREATE TABLE catalogo_iso.indicadores (
    indicador_id    TEXT PRIMARY KEY,          -- ex: 'edu_16_1'
    numero_iso      TEXT NOT NULL,             -- ex: '16.1'
    tema            TEXT NOT NULL,             -- ex: 'Educacao'
    nome            TEXT NOT NULL,             -- ex: 'Porcentagem da populacao em idade escolar matriculada'
    descricao       TEXT,
    formula         TEXT,                      -- ex: 'matriculas / populacao_idade_escolar'
    unidade         TEXT NOT NULL DEFAULT '%', -- ex: '%', 'per capita', 'R$'
    tipo            TEXT NOT NULL DEFAULT 'essencial',  -- 'essencial', 'apoio', 'perfil'
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Mapeamento: quais secretarias alimentam cada indicador
CREATE TABLE catalogo_iso.indicador_secretaria (
    indicador_id    TEXT NOT NULL REFERENCES catalogo_iso.indicadores (indicador_id),
    secretaria      TEXT NOT NULL,             -- ex: 'fazenda', 'saude', 'educacao'
    papel           TEXT NOT NULL DEFAULT 'principal',  -- 'principal' ou 'apoio'
    PRIMARY KEY (indicador_id, secretaria)
);

-- Mapeamento: quais fontes de dados alimentam cada indicador
CREATE TABLE catalogo_iso.indicador_fonte (
    indicador_id    TEXT NOT NULL REFERENCES catalogo_iso.indicadores (indicador_id),
    fonte_tipo      TEXT NOT NULL,             -- 'siconfi', 'arquivo_secretaria', 'tce_mg', 'manual'
    fonte_detalhe   TEXT NOT NULL,             -- ex: 'rreo_anexo_08', 'planilha_matriculas'
    campo           TEXT NOT NULL,              -- ex: 'valor_empenhado', 'total_matriculas'
    obrigatorio     BOOLEAN NOT NULL DEFAULT true,
    PRIMARY KEY (indicador_id, fonte_tipo, fonte_detalhe, campo)
);

-- Status: quais indicadores ja estao sendo alimentados por cada prefeitura
CREATE TABLE catalogo_iso.indicador_status (
    cod_ibge        TEXT NOT NULL,
    indicador_id    TEXT NOT NULL REFERENCES catalogo_iso.indicadores (indicador_id),
    exercicio       INTEGER NOT NULL,
    -- status de alimentacao
    status          TEXT NOT NULL DEFAULT 'sem_dado',
    -- 'completo'     = todos os dados necessarios existem
    -- 'parcial'      = tem dado publico mas falta arquivo da secretaria
    -- 'sem_dado'     = nenhum dado disponivel
    valor_calculado NUMERIC,
    fontes_usadas   TEXT[],                   -- ex: {'siconfi_rreo', 'planilha_fazenda'}
    atualizado_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (cod_ibge, indicador_id, exercicio)
);

-- Seed inicial: indicadores da ISO 37120 mais relevantes para prefeituras de MG
-- (temas: Economia, Educacao, Financas, Governanca, Saude, Seguranca)
-- Sera expandido com INSERT em migracao futura ou via seed dbt

INSERT INTO catalogo_iso.indicadores (indicador_id, numero_iso, tema, nome, formula, unidade, tipo) VALUES
-- Economia
('eco_5_1', '5.1', 'Economia', 'Taxa de desemprego da cidade', 'desempregados / pea', '%', 'essencial'),
('eco_5_3', '5.3', 'Economia', 'Porcentagem da populacao abaixo da linha de pobreza', 'pop_pobreza / populacao', '%', 'essencial'),
-- Educacao
('edu_6_1', '6.1', 'Educacao', 'Porcentagem da populacao feminina em idade escolar matriculada', 'matriculas_fem / pop_fem_escolar', '%', 'essencial'),
('edu_6_2', '6.2', 'Educacao', 'Porcentagem de estudantes com ensino primario completo', 'concluintes_prim / matriculas_prim', '%', 'essencial'),
('edu_6_3', '6.3', 'Educacao', 'Porcentagem de estudantes com ensino secundario completo', 'concluintes_sec / matriculas_sec', '%', 'essencial'),
('edu_6_4', '6.4', 'Educacao', 'Relacao estudante/professor no ensino primario', 'matriculas_prim / professores_prim', 'ratio', 'essencial'),
-- Financas
('fin_7_1', '7.1', 'Financas', 'Taxa de autossuficiencia financeira', 'receita_propria / receita_total', '%', 'essencial'),
('fin_7_2', '7.2', 'Financas', 'Divida em proporcao a receita', 'divida / receita_total', '%', 'essencial'),
('fin_7_3', '7.3', 'Financas', 'Despesa de capital em proporcao a despesa total', 'despesa_capital / despesa_total', '%', 'apoio'),
('fin_7_4', '7.4', 'Financas', 'Receita propria per capita', 'receita_propria / populacao', 'R$/hab', 'apoio'),
-- Governanca
('gov_8_1', '8.1', 'Governanca', 'Porcentagem de participacao dos eleitores nas ultimas eleicoes', 'votantes / eleitores', '%', 'essencial'),
('gov_8_2', '8.2', 'Governanca', 'Porcentagem de mulheres no governo municipal', 'mulheres_governo / total_governo', '%', 'essencial'),
-- Saude
('sau_12_1', '12.1', 'Saude', 'Expectativa media de vida', null, 'anos', 'essencial'),
('sau_12_2', '12.2', 'Saude', 'Numero de leitos hospitalares per capita', 'leitos / populacao * 100000', 'per 100k', 'essencial'),
('sau_12_3', '12.3', 'Saude', 'Numero de medicos per capita', 'medicos / populacao * 100000', 'per 100k', 'apoio'),
('sau_12_5', '12.5', 'Saude', 'Taxa de mortalidade infantil', 'obitos_infantis / nascidos_vivos * 1000', 'per 1000', 'essencial'),
-- Seguranca
('seg_14_1', '14.1', 'Seguranca', 'Numero de policiais per capita', 'policiais / populacao * 100000', 'per 100k', 'essencial'),
('seg_14_2', '14.2', 'Seguranca', 'Numero de homicidios per capita', 'homicidios / populacao * 100000', 'per 100k', 'essencial');

-- Mapeamento inicial: quais secretarias alimentam quais indicadores
INSERT INTO catalogo_iso.indicador_secretaria (indicador_id, secretaria, papel) VALUES
-- Fazenda alimenta todos os de Financas
('fin_7_1', 'fazenda', 'principal'),
('fin_7_2', 'fazenda', 'principal'),
('fin_7_3', 'fazenda', 'principal'),
('fin_7_4', 'fazenda', 'principal'),
-- Educacao
('edu_6_1', 'educacao', 'principal'),
('edu_6_2', 'educacao', 'principal'),
('edu_6_3', 'educacao', 'principal'),
('edu_6_4', 'educacao', 'principal'),
-- Saude
('sau_12_1', 'saude', 'principal'),
('sau_12_2', 'saude', 'principal'),
('sau_12_3', 'saude', 'principal'),
('sau_12_5', 'saude', 'principal'),
-- Seguranca
('seg_14_1', 'seguranca', 'principal'),
('seg_14_2', 'seguranca', 'principal'),
-- Governanca
('gov_8_1', 'gabinete', 'principal'),
('gov_8_2', 'gabinete', 'principal');

-- Mapeamento inicial: fontes de dados para indicadores da Fazenda
INSERT INTO catalogo_iso.indicador_fonte (indicador_id, fonte_tipo, fonte_detalhe, campo, obrigatorio) VALUES
('fin_7_1', 'siconfi', 'rreo_anexo_03', 'receita_propria', true),
('fin_7_1', 'siconfi', 'rreo_anexo_03', 'receita_total', true),
('fin_7_2', 'siconfi', 'rgf_anexo_02', 'divida_consolidada', true),
('fin_7_2', 'siconfi', 'rreo_anexo_03', 'receita_total', true),
('fin_7_3', 'siconfi', 'rreo_anexo_02', 'despesa_capital', true),
('fin_7_3', 'siconfi', 'rreo_anexo_02', 'despesa_total', true),
('fin_7_4', 'siconfi', 'rreo_anexo_03', 'receita_propria', true);
