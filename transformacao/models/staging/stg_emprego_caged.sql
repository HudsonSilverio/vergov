-- Staging: movimentacoes do Novo CAGED dos municipios da demo.
-- O CAGED usa codigo IBGE de 6 digitos: casa com o seed pelos 6 primeiros.
-- Classifica a atividade pelo seed cnae_turismo (classe CNAE de 4 digitos).
-- Vale o recorte mais recente de cada mes x municipio.

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'emprego_caged'), 't.competencia, t.cod_ibge6') }}
),

municipios as (
    select cod_ibge::text as cod_ibge, left(cod_ibge::text, 6) as cod_ibge6
    from {{ ref('municipios_mg') }}
),

cnae as (
    select lpad(classe_cnae::text, 4, '0') as classe_cnae, grupo
    from {{ ref('cnae_turismo') }}
)

select
    b.id                            as movimentacao_id,
    b.envio_id,
    b.linha_id,
    m.cod_ibge,
    b.competencia,
    b.subclasse_cnae,
    left(b.subclasse_cnae, 4)       as classe_cnae,
    c.grupo                         as grupo_turismo,
    c.grupo is not null             as atividade_turismo,
    b.saldo,
    b.quantidade

from base b
join municipios m on m.cod_ibge6 = b.cod_ibge6
left join cnae c on c.classe_cnae = left(b.subclasse_cnae, 4)
where b.envio_id = b.ultimo_envio_id
