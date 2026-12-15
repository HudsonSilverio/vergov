-- Staging: Boletim de Ocupacao Hoteleira (BOH), uma linha por pousada x mes.
-- Um BOH corrigido do mesmo mes substitui o anterior (T2, decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'ocupacao_hoteleira'), 'cod_ibge_envio, t.ano, t.mes') }}
)

select
    id                      as ocupacao_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
    ano,
    mes,
    make_date(ano, mes, 1)  as ano_mes,
    pousada,
    uh_disponiveis,
    uh_ocupadas_uteis,
    uh_ocupadas_fds,
    diarias_vendidas,
    hospedes,
    receita_hospedagem,
    uf_origem_principal

from base
where envio_id = ultimo_envio_id
    and ano is not null
