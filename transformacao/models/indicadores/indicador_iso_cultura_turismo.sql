-- Indicadores ISO 37120:2018 que a secretaria de turismo e cultura alimenta (decisao 023).
-- Grao: municipio x indicador x ano. Indicador sem dado (14.1, 14.2) nao gera linha:
-- o painel mostra esses como "a completar".
--
--   17.2 % do orcamento em cultura e esporte = empenhado nas funcoes 13 e 27 /
--        empenhado em todas as funcoes (SICONFI DCA Anexo I-E). REAL. Aproximacao:
--        a norma fala em "instalacoes"; a despesa por funcao e o dado publico mais proximo.
--   17.3 eventos culturais por 100 mil hab = eventos dos tipos culturais / populacao x 100 mil.
--        SIMULADO (kit).
--   5.7  estadias de visitantes por 100 mil hab = hospedes estimados no ano (TUR09) /
--        populacao x 100 mil. CALCULADO sobre o BOH simulado.
--   17.1 instituicoes culturais por 100 mil hab = atrativos dos tipos culturais / populacao
--        x 100 mil. PARCIAL: faltam as instalacoes esportivas. SIMULADO (kit).
-- Funcoes e tipos ficam nas vars iso_* do dbt_project.yml.

{% set funcoes = var('iso_orcamento_cultura_esporte') %}
{% set tipos_evento = var('iso_tipos_evento_cultural') %}
{% set tipos_instituicao = var('iso_tipos_instituicao_cultural') %}
{% set ref_data = data_referencia() %}

with populacao as (
    select cod_ibge, populacao
    from {{ ref('dim_municipio') }}
    where populacao > 0
),

orcamento as (
    select
        cod_ibge,
        exercicio                                                        as ano,
        sum(empenhado) filter (where conta_codigo in (
            {%- for f in funcoes %}'{{ f }}'{% if not loop.last %}, {% endif %}{% endfor -%}
        ))                                                               as numerador,
        sum(empenhado)                                                   as denominador
    from {{ ref('fato_despesa_funcao_anual') }}
    where nivel = 'funcao'
    group by cod_ibge, exercicio
),

eventos as (
    select cod_ibge, exercicio as ano, count(*) as numerador
    from {{ ref('fato_eventos') }}
    where tipo in (
        {%- for t in tipos_evento %}'{{ t }}'{% if not loop.last %}, {% endif %}{% endfor -%}
    )
    group by cod_ibge, exercicio
),

estadias as (
    select
        cod_ibge,
        ano,
        sum(hospedes_estimados)        as numerador,
        count(distinct mes)            as meses
    from {{ ref('indicador_ocupacao_mensal') }}
    where hospedes_estimados is not null
    group by cod_ibge, ano
),

instituicoes as (
    select cod_ibge, ano, count(distinct nome) as numerador  -- o kit repete o museu com codigos diferentes
    from {{ ref('fato_visitacao') }}
    where tipo in (
        {%- for t in tipos_instituicao %}'{{ t }}'{% if not loop.last %}, {% endif %}{% endfor -%}
    )
    group by cod_ibge, ano
),

linhas as (
    select
        o.cod_ibge, 'cul_17_2' as indicador_id, '17.2' as numero_iso, o.ano,
        round(o.numerador / nullif(o.denominador, 0) * 100, 2)          as valor,
        o.numerador, o.denominador, '%' as unidade,
        'real' as tipo_dado, false as simulado, 'completo' as situacao,
        true as ano_completo,
        'SICONFI DCA Anexo I-E' as fonte,
        'empenhado nas funcoes 13 (Cultura) e 27 (Desporto e Lazer) / empenhado em todas as funcoes x 100'
            as formula
    from orcamento o
    where o.numerador is not null

    union all

    select
        e.cod_ibge, 'cul_17_3', '17.3', e.ano,
        round(e.numerador::numeric / p.populacao * 100000, 1),
        e.numerador, p.populacao, 'por 100 mil hab.',
        'simulado', true, 'completo',
        e.ano < extract(year from {{ ref_data }}),
        'Planilha de eventos da secretaria (kit simulado) e populacao IBGE',
        'eventos culturais no ano ({{ tipos_evento | join(", ") }}) / populacao x 100 mil'
    from eventos e
    join populacao p on p.cod_ibge = e.cod_ibge

    union all

    select
        s.cod_ibge, 'eco_5_7', '5.7', s.ano,
        round(s.numerador::numeric / p.populacao * 100000, 0),
        s.numerador, p.populacao, 'por 100 mil hab.',
        'calculado', true, 'completo',
        s.meses = 12,
        'BOH das pousadas (kit simulado), Cadastur e populacao IBGE',
        'hospedes estimados no ano (TUR09) / populacao x 100 mil'
    from estadias s
    join populacao p on p.cod_ibge = s.cod_ibge

    union all

    select
        i.cod_ibge, 'cul_17_1', '17.1', i.ano,
        round(i.numerador::numeric / p.populacao * 100000, 1),
        i.numerador, p.populacao, 'por 100 mil hab.',
        'simulado', true, 'parcial',
        i.ano < extract(year from {{ ref_data }}),
        'Lista de atrativos da secretaria (kit simulado) e populacao IBGE',
        'instituicoes culturais ({{ tipos_instituicao | join(", ") }}) / populacao x 100 mil; faltam instalacoes esportivas'
    from instituicoes i
    join populacao p on p.cod_ibge = i.cod_ibge
)

select
    cod_ibge || '|' || indicador_id || '|' || ano                       as indicador_iso_chave,
    *
from linhas
order by cod_ibge, indicador_id, ano
