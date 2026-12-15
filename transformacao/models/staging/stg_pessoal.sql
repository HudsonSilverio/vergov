-- Staging: pessoal da secretaria.
-- A lista de servidores e uma fotografia: o envio mais recente substitui
-- a lista inteira do municipio (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'pessoal')) }}
)

select
    id                      as pessoal_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
    matricula,
    cargo,
    lower(vinculo)          as vinculo,
    lower(lotacao)          as lotacao,
    salario_bruto,
    data_admissao,
    ativo,
    criado_em

from base
where envio_id = ultimo_envio_id
