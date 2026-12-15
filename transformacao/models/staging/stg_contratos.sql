-- Staging: contratos da secretaria.
-- A lista de contratos e uma fotografia: o envio mais recente substitui
-- a lista inteira do municipio (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'contrato')) }}
)

select
    id                      as contrato_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
    contrato_id_externo,
    fornecedor,
    cnpj,
    objeto,
    lower(tipo)             as tipo,
    valor,
    data_inicio,
    data_fim,
    evento_relacionado,
    lower(situacao)         as situacao,
    criado_em

from base
where envio_id = ultimo_envio_id
