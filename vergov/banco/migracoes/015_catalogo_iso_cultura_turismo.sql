-- Migracao 015: indicadores ISO 37120:2018 da secretaria de turismo e cultura (decisao 023).
--
-- Norma vigente em 2026: ISO 37120:2018 (2a edicao; no Brasil, ABNT NBR ISO 37120:2021).
-- Numeracao e tipo (essencial/apoio) conferidos nas previas publicas da norma;
-- o metodo detalhado de cada indicador esta no texto da norma.
--
-- So acrescenta. Os indicadores das outras secretarias (migracao 004) nao mudam,
-- mesmo com a numeracao antiga (divida registrada no handoff).
-- O valor de cada indicador vem do dbt (pronta.indicador_iso_cultura_turismo).

INSERT INTO catalogo_iso.indicadores
    (indicador_id, numero_iso, tema, nome, descricao, formula, unidade, tipo)
VALUES
('cul_17_1', '17.1', 'Esporte e cultura',
 'Instituicoes culturais e instalacoes esportivas por 100 mil habitantes',
 'Museus, bibliotecas, teatros, centros culturais, ginasios, quadras e campos publicos.',
 '(instituicoes culturais + instalacoes esportivas) / populacao x 100 mil',
 'por 100 mil hab.', 'essencial'),
('cul_17_2', '17.2', 'Esporte e cultura',
 'Porcentagem do orcamento municipal destinada a instalacoes culturais e esportivas',
 'Aproximado pela despesa empenhada nas funcoes 13 (Cultura) e 27 (Desporto e Lazer).',
 'empenhado funcoes 13 e 27 / empenhado total x 100',
 '%', 'apoio'),
('cul_17_3', '17.3', 'Esporte e cultura',
 'Eventos culturais por ano por 100 mil habitantes',
 'Exposicoes, festivais, concertos e outros eventos culturais.',
 'eventos culturais no ano / populacao x 100 mil',
 'por 100 mil hab.', 'apoio'),
('rec_14_1', '14.1', 'Recreacao',
 'Metros quadrados de espaco publico de recreacao coberto por habitante',
 'Ginasios, centros comunitarios e outros espacos cobertos de uso publico.',
 'm2 de recreacao coberta / populacao',
 'm2 por hab.', 'apoio'),
('rec_14_2', '14.2', 'Recreacao',
 'Metros quadrados de espaco publico de recreacao ao ar livre por habitante',
 'Pracas, parques, quadras e campos abertos de uso publico.',
 'm2 de recreacao ao ar livre / populacao',
 'm2 por hab.', 'apoio'),
('eco_5_7', '5.7', 'Economia',
 'Estadias de visitantes (com pernoite) por ano por 100 mil habitantes',
 'Estimado pelos hospedes das pousadas (BOH), expandido pelas UHs do Cadastur.',
 'hospedes estimados no ano / populacao x 100 mil',
 'por 100 mil hab.', 'apoio')
ON CONFLICT (indicador_id) DO NOTHING;

INSERT INTO catalogo_iso.indicador_secretaria (indicador_id, secretaria, papel)
VALUES
('cul_17_1', 'cultura_turismo', 'principal'),
('cul_17_2', 'cultura_turismo', 'principal'),
('cul_17_3', 'cultura_turismo', 'principal'),
('rec_14_1', 'cultura_turismo', 'principal'),
('rec_14_2', 'cultura_turismo', 'principal'),
('eco_5_7', 'cultura_turismo', 'principal')
ON CONFLICT DO NOTHING;

INSERT INTO catalogo_iso.indicador_fonte
    (indicador_id, fonte_tipo, fonte_detalhe, campo, obrigatorio)
VALUES
('cul_17_1', 'arquivo_secretaria', 'lista de atrativos (museus)', 'nome', true),
('cul_17_1', 'manual', 'cadastro de instalacoes esportivas', 'nome', true),
('cul_17_2', 'siconfi', 'DCA Anexo I-E', 'empenhado', true),
('cul_17_3', 'arquivo_secretaria', 'planilha de eventos', 'tipo', true),
('rec_14_1', 'manual', 'levantamento de espacos cobertos', 'area_m2', true),
('rec_14_2', 'manual', 'levantamento de espacos ao ar livre', 'area_m2', true),
('eco_5_7', 'arquivo_secretaria', 'BOH das pousadas', 'hospedes', true),
('eco_5_7', 'cadastur', 'meios de hospedagem', 'unidades_habitacionais', true)
ON CONFLICT DO NOTHING;
