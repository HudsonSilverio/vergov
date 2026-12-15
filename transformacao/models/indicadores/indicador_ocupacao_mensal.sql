-- Indicadores TUR07, TUR08 e TUR09 por mes (SIMULADO: herda o rotulo do BOH).
--   TUR07 ocupacao = UH-dia ocupadas / UH-dia disponiveis (geral, uteis, fds)
--   TUR08 diaria media = receita / diarias; RevPAR = receita / UH-dia disponiveis
--   TUR09 hospedes estimados = hospedes da amostra x (UHs do municipio no
--         Cadastur / UHs da amostra). Formula e premissas visiveis (demo, secao 3).
-- Tambem traz a media do mesmo mes nos anos anteriores (alerta de ocupacao).

{{ config(materialized='table') }}

with mensal as (
    select
        cod_ibge,
        ano,
        mes,
        ano_mes,
        count(*)                                        as pousadas_amostra,
        sum(uh_disponiveis)                             as uhs_amostra,
        sum(uh_dia_ocupadas)                            as uh_dia_ocupadas,
        sum(uh_dia_disponiveis)                         as uh_dia_disponiveis,
        sum(uh_ocupadas_uteis * dias_uteis)             as uh_dia_ocupadas_uteis,
        sum(uh_disponiveis * dias_uteis)                as uh_dia_disponiveis_uteis,
        sum(uh_ocupadas_fds * dias_fds) filter (where fds_preenchido) as uh_dia_ocupadas_fds,
        sum(uh_disponiveis * dias_fds) filter (where fds_preenchido)  as uh_dia_disponiveis_fds,
        sum(diarias_vendidas)                           as diarias,
        sum(hospedes)                                   as hospedes_amostra,
        sum(receita_hospedagem)                         as receita,
        count(*) filter (where not fds_preenchido)      as pousadas_sem_fds
    from {{ ref('fato_ocupacao') }}
    group by cod_ibge, ano, mes, ano_mes
),

-- UHs de meios de hospedagem no Cadastur: trimestre mais recente ate o mes
uhs_municipio as (
    select
        m.cod_ibge,
        m.ano_mes,
        (
            select o.unidades_habitacionais
            from {{ ref('fato_oferta_cadastur') }} o
            where o.cod_ibge = m.cod_ibge
              and o.atividade ilike 'meio%hospedagem%'
            order by (o.data_referencia <= (m.ano_mes + interval '1 month')::date) desc,
                     o.data_referencia desc
            limit 1
        ) as uhs_cadastur
    from mensal m
),

calculado as (
    select
        m.*,
        round(m.uh_dia_ocupadas::numeric / nullif(m.uh_dia_disponiveis, 0) * 100, 1)
            as taxa_ocupacao,
        round(m.uh_dia_ocupadas_uteis::numeric / nullif(m.uh_dia_disponiveis_uteis, 0) * 100, 1)
            as taxa_ocupacao_uteis,
        round(m.uh_dia_ocupadas_fds::numeric / nullif(m.uh_dia_disponiveis_fds, 0) * 100, 1)
            as taxa_ocupacao_fds,
        round(m.receita / nullif(m.diarias, 0), 2)                  as diaria_media,
        round(m.receita / nullif(m.uh_dia_disponiveis, 0), 2)       as revpar,
        u.uhs_cadastur,
        case when u.uhs_cadastur is not null and m.uhs_amostra > 0
            then round(m.hospedes_amostra * u.uhs_cadastur::numeric / m.uhs_amostra)
        end                                                         as hospedes_estimados
    from mensal m
    left join uhs_municipio u on u.cod_ibge = m.cod_ibge and u.ano_mes = m.ano_mes
)

select
    c.*,
    (
        select round(avg(a.taxa_ocupacao), 1)
        from calculado a
        where a.cod_ibge = c.cod_ibge and a.mes = c.mes and a.ano < c.ano
    )                                                               as media_mesmo_mes_anos_anteriores,
    'hospedes da amostra x (UHs de meios de hospedagem no Cadastur / UHs da amostra)'
                                                                    as formula_hospedes_estimados,
    true                                                            as simulado
from calculado c
order by c.cod_ibge, c.ano_mes
