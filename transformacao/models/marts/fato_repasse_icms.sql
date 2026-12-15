-- fato_repasse_icms: ICMS repassado ao municipio por criterio e mes (real).
-- Camada Gold. Grao: municipio x mes x criterio. Fonte: FJP, Lei Robin Hood.
-- area_turismo marca Turismo, Patrimonio Cultural e Esportes (TUR01).

{{ config(materialized='table') }}

select
    repasse_id,
    envio_id,
    linha_id,
    cod_ibge,
    ano,
    mes,
    ano_mes,
    criterio,
    indice,
    valor_rs,
    fonte,
    area_turismo

from {{ ref('stg_repasse_icms') }}
order by cod_ibge, ano_mes, criterio
