-- Indicador TUR05: gasto municipal da area (real).
-- Funcoes 13 (Cultura) e 27 (Desporto e Lazer) e subfuncao 23.695 (Turismo),
-- do SICONFI DCA Anexo I-E. Codigos em dbt_project.yml (var gasto_area_turismo).
-- Grao: municipio x exercicio.

{{ config(materialized='table') }}

{% set contas = var('gasto_area_turismo') %}

select
    cod_ibge,
    exercicio,
    {% for nome, conta in contas.items() %}
    sum(empenhado) filter (where conta_codigo = '{{ conta }}')  as {{ nome }}_empenhado,
    sum(pago) filter (where conta_codigo = '{{ conta }}')       as {{ nome }}_pago,
    {% endfor %}
    sum(empenhado) filter (where conta_codigo in (
        {%- for conta in contas.values() %}'{{ conta }}'{% if not loop.last %}, {% endif %}{% endfor -%}
    ))                                                           as total_empenhado,
    sum(pago) filter (where conta_codigo in (
        {%- for conta in contas.values() %}'{{ conta }}'{% if not loop.last %}, {% endif %}{% endfor -%}
    ))                                                           as total_pago,
    max(envio_id)                                                as envio_id,
    'SICONFI DCA Anexo I-E'                                      as fonte

from {{ ref('fato_despesa_funcao_anual') }}
group by cod_ibge, exercicio
order by cod_ibge, exercicio
