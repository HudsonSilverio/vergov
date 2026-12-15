-- fato_despesa_funcao: despesa orcamentaria por funcao/subfuncao.
-- Camada Gold (pronta) — consolida dados do RREO Anexo 02.
-- Pivota o campo "tipo_valor" em colunas separadas (dotacao, empenhado, liquidado).
-- Cada linha = 1 funcao/subfuncao + 1 municipio + 1 bimestre.

{{ config(materialized='table') }}

with despesas as (
    select
        envio_id,
        cod_ibge,
        exercicio,
        bimestre,
        funcao_subfuncao,
        cod_conta,
        tipo_valor,
        valor
    from {{ ref('stg_despesa_funcao') }}
),

pivotada as (
    select
        envio_id,
        cod_ibge,
        exercicio,
        bimestre,
        funcao_subfuncao,
        cod_conta,
        sum(case when tipo_valor like 'DOTAÇÃO INICIAL%' then valor else 0 end)
            as dotacao_inicial,
        sum(case when tipo_valor like 'DOTAÇÃO ATUALIZADA%' then valor else 0 end)
            as dotacao_atualizada,
        sum(case when tipo_valor like 'DESPESAS EMPENHADAS%' then valor else 0 end)
            as empenhado,
        sum(case when tipo_valor like 'DESPESAS LIQUIDADAS%' then valor else 0 end)
            as liquidado
    from despesas
    group by envio_id, cod_ibge, exercicio, bimestre, funcao_subfuncao, cod_conta
)

select
    p.envio_id,
    p.cod_ibge,
    p.exercicio,
    p.bimestre,
    p.funcao_subfuncao,
    p.cod_conta,
    p.dotacao_inicial,
    p.dotacao_atualizada,
    p.empenhado,
    p.liquidado,
    case
        when p.dotacao_atualizada > 0
        then round((p.empenhado / p.dotacao_atualizada) * 100, 2)
        else 0
    end as pct_execucao

from pivotada p
where (p.dotacao_inicial + p.dotacao_atualizada + p.empenhado + p.liquidado) != 0
order by p.cod_ibge, p.exercicio, p.bimestre, p.funcao_subfuncao
