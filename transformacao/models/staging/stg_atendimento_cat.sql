-- Staging: atendimentos diarios do CAT (Centro de Atendimento ao Turista).
-- O arquivo e anual: um arquivo corrigido substitui os dias que ele traz.

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'atendimento_cat'), 'cod_ibge_envio, t.data') }}
)

select
    id                      as atendimento_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
    data,
    date_trunc('month', data)::date as ano_mes,
    ponto_atendimento,
    lower(tipo_publico)     as tipo_publico,
    uf_pais_origem,
    quantidade

from base
where envio_id = ultimo_envio_id
