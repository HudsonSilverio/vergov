-- Indicador: Execucao orcamentaria por funcao.
-- Mostra o % de execucao (empenhado/dotacao) de cada funcao de governo.
-- Educacao (25% da receita) e Saude (15%) tem minimmos constitucionais.
-- Este modelo prepara o dado para alertas e dashboard.

{{ config(materialized='table') }}

select
    cod_ibge,
    exercicio,
    bimestre,
    funcao_subfuncao,
    cod_conta,
    dotacao_inicial,
    dotacao_atualizada,
    empenhado,
    liquidado,
    pct_execucao,
    case
        when pct_execucao > 100 then 'ACIMA_DOTACAO'
        when pct_execucao >= {{ var('execucao_boa') }} then 'BOA_EXECUCAO'
        when pct_execucao >= {{ var('execucao_media') }} then 'EXECUCAO_MEDIA'
        when pct_execucao > 0 then 'BAIXA_EXECUCAO'
        else 'SEM_EXECUCAO'
    end as situacao_execucao

from {{ ref('fato_despesa_funcao') }}
where dotacao_atualizada > 0
order by cod_ibge, exercicio, bimestre, funcao_subfuncao
