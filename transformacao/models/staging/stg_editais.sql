-- Staging: editais de fomento cultural.
-- A planilha de editais e uma fotografia: o envio mais recente substitui
-- a lista inteira do municipio (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'edital_fomento')) }}
)

select
    id                      as edital_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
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
    valor_pago,
    prazo_prestacao_contas,
    lower(replace(status, ' ', '_'))    as status,
    criado_em

from base
where envio_id = ultimo_envio_id
