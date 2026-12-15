-- Staging: prazos de conformidade mantidos a mao (cada data com a fonte).
-- A planilha inteira e a versao vigente: vale o envio mais recente do municipio.

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'prazo_conformidade')) }}
)

select
    id                  as prazo_id,
    envio_id,
    linha_id,
    cod_ibge_envio      as cod_ibge,
    programa,
    etapa,
    data_limite,
    responsavel,
    fonte,
    situacao_fonte,
    observacao

from base
where envio_id = ultimo_envio_id
