-- fato_ocupacao: ocupacao das pousadas (SIMULADO no kit) - base do TUR07 e TUR08.
-- Camada Gold. Grao: pousada x mes.
-- Dias uteis = segunda a quinta; fim de semana = sexta a domingo (decisao 019).
-- Ocupacao do mes = (UHs uteis x dias uteis + UHs fds x dias fds) / (UHs x dias do mes).
-- Fim de semana vazio (T8): a ocupacao geral usa so os dias uteis e a linha
-- fica marcada com fds_preenchido = false (aviso de qualidade, sem bloquear).

{{ config(materialized='table') }}

with dias as (
    select
        o.ocupacao_id,
        count(*) filter (where extract(isodow from d) between 1 and 4) as dias_uteis,
        count(*) filter (where extract(isodow from d) >= 5)            as dias_fds
    from {{ ref('stg_ocupacao_hoteleira') }} o
    cross join lateral generate_series(
        o.ano_mes, o.ano_mes + interval '1 month' - interval '1 day', interval '1 day'
    ) d
    group by o.ocupacao_id
)

select
    o.ocupacao_id,
    o.envio_id,
    o.linha_id,
    o.cod_ibge,
    o.ano,
    o.mes,
    o.ano_mes,
    o.pousada,
    o.uh_disponiveis,
    o.uh_ocupadas_uteis,
    o.uh_ocupadas_fds,
    d.dias_uteis,
    d.dias_fds,
    o.uh_ocupadas_fds is not null                                       as fds_preenchido,
    o.diarias_vendidas,
    o.hospedes,
    o.receita_hospedagem,
    o.uf_origem_principal,
    -- UH-dia ocupadas e disponiveis no mes (base das taxas agregadas)
    o.uh_ocupadas_uteis * d.dias_uteis
        + coalesce(o.uh_ocupadas_fds, 0) * d.dias_fds                  as uh_dia_ocupadas,
    o.uh_disponiveis * (d.dias_uteis
        + case when o.uh_ocupadas_fds is null then 0 else d.dias_fds end) as uh_dia_disponiveis,
    round(o.uh_ocupadas_uteis::numeric / o.uh_disponiveis * 100, 1)     as taxa_ocupacao_uteis,
    round(o.uh_ocupadas_fds::numeric / o.uh_disponiveis * 100, 1)       as taxa_ocupacao_fds,
    true                                                                as simulado

from {{ ref('stg_ocupacao_hoteleira') }} o
join dias d on d.ocupacao_id = o.ocupacao_id
order by o.ano_mes, o.pousada
