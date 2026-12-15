-- Staging: patrimonio historico tombado.
-- A lista de bens e uma fotografia: o envio mais recente substitui a lista
-- inteira do municipio (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'patrimonio')) }}
)

select
    id                              as patrimonio_id,
    envio_id,
    linha_id,
    cod_ibge_envio                  as cod_ibge,
    secretaria,
    bem_id_externo,
    nome,
    lower(tipo)                     as tipo,
    endereco,
    lower(tombamento)               as tombamento,
    ano_tombamento,
    lower(estado_conservacao)       as estado_conservacao,
    ultima_vistoria,
    intervencao_necessaria,
    custo_estimado_restauro,
    responsavel,
    criado_em

from base
where envio_id = ultimo_envio_id
