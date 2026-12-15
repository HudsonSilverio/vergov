{#
    Data de "hoje" usada em prazos e alertas.

    Normalmente e current_date. Os testes fixam a data para o resultado nao
    depender do dia em que rodam:
        dbt build --vars '{data_referencia: "2026-12-15"}'
#}
{% macro data_referencia() %}
    {%- set data = var('data_referencia', none) -%}
    {%- if data -%}
        '{{ data }}'::date
    {%- else -%}
        current_date
    {%- endif -%}
{% endmacro %}
