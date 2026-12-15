-- Staging: repasse mensal de ICMS por criterio (Lei Robin Hood / FJP).
-- Le da tratada.repasse_icms (carga em upsert: 1 linha por municipio x mes
-- x criterio, sempre a coleta mais recente).

{{ config(materialized='view', schema='tratada') }}

select
    id                                  as repasse_id,
    envio_id,
    linha_id,
    cod_ibge,
    ano,
    mes,
    make_date(ano, mes, 1)              as ano_mes,
    criterio,
    indice,
    valor_rs,
    fonte,
    criterio in (
        {%- for c in var('criterios_area_turismo') %}
        '{{ c }}'{% if not loop.last %}, {% endif %}
        {%- endfor %}
    )                                   as area_turismo,
    criado_em

from {{ source('tratada', 'repasse_icms') }}
