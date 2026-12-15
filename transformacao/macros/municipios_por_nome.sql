{#
    Nomes de municipio para casar fontes que trazem so o nome (IEPHA, Cadastur):
    o nome oficial do IBGE (seed municipios_mg) e as grafias antigas ou
    alternativas (seed municipios_apelidos). Decisao 018.
    Colunas: cod_ibge, uf, chave (chave_nome).
#}
{% macro municipios_por_nome() %}
    select cod_ibge::text as cod_ibge, uf, {{ chave_nome('nome') }} as chave
    from {{ ref('municipios_mg') }}
    union
    select a.cod_ibge::text, m.uf, {{ chave_nome('a.nome_fonte') }}
    from {{ ref('municipios_apelidos') }} a
    join {{ ref('municipios_mg') }} m on m.cod_ibge::text = a.cod_ibge::text
{% endmacro %}
