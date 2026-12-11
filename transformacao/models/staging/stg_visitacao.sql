-- Staging: visitacao em pontos turisticos.
-- Le da tabela Silver (tratada.visitacao).
-- Padroniza tipos de ponto.

{{ config(materialized='view', schema='tratada') }}

select
    id                      as visitacao_id,
    envio_id,
    ponto_id_externo,
    nome,
    lower(tipo)             as tipo,
    mes,
    ano,
    visitantes,
    receita_ingresso,
    horario_funcionamento,
    necessita_manutencao,
    criado_em

from {{ source('tratada', 'visitacao') }}
