-- Macro que corrige o nome do esquema no dbt.
-- Sem isso, o dbt concatena o schema do profile + o schema do modelo,
-- gerando "pronta_pronta" em vez de "pronta".
-- Com essa macro, o schema definido no dbt_project.yml é usado diretamente.

{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
