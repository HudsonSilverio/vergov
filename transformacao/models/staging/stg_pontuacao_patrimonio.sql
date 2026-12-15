-- Staging: pontuacao do ICMS Patrimonio Cultural (IEPHA-MG).
-- O PDF traz o nome do municipio: casa com o seed de municipios pela
-- chave_nome (decisao 018). Vale o PDF mais recente de cada exercicio.

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'pontuacao_patrimonio'), 't.exercicio') }}
),

municipios as (
    {{ municipios_por_nome() }}
)

select
    b.id                    as pontuacao_id,
    b.envio_id,
    b.linha_id,
    m.cod_ibge,
    b.municipio             as municipio_fonte,
    b.exercicio,
    b.politica_cultural,
    b.investimentos,
    b.inventario,
    b.protecao_municipal,
    b.soma_tombamentos,
    b.soma_registros,
    b.educacao_difusao,
    b.pontuacao_total,
    b.criado_em

from base b
left join municipios m on m.chave = {{ chave_nome('b.municipio') }}
where b.envio_id = b.ultimo_envio_id
