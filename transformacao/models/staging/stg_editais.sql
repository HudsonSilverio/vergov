-- Staging: editais de fomento cultural.
-- Le da tabela Silver (tratada.edital_fomento).
-- Padroniza status e lei base.

{{ config(materialized='view', schema='tratada') }}

select
    id                      as edital_id,
    envio_id,
    edital_id_externo,
    nome_edital,
    lower(replace(lei_base, ' ', '_'))  as lei_base,
    valor_total,
    vagas,
    data_abertura,
    data_encerramento,
    extract(year from data_abertura)::integer as exercicio,
    inscritos,
    aprovados,
    valor_por_projeto,
    lower(replace(status, ' ', '_'))    as status,
    criado_em

from {{ source('tratada', 'edital_fomento') }}
