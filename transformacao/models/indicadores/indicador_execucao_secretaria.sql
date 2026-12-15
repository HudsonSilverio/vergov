-- Indicador: execucao orcamentaria da secretaria.
-- Mostra % execucao por funcao/subfuncao com semaforo.

{{ config(materialized='table') }}

select
    orcamento_id,
    envio_id,
    cod_ibge,
    exercicio,
    funcao,
    subfuncao,
    programa,
    dotacao_atualizada,
    empenhado,
    liquidado,
    pago,
    pct_execucao,
    case
        when pct_execucao > 100 then 'ACIMA_DOTACAO'
        when pct_execucao >= {{ var('execucao_boa') }} then 'BOA_EXECUCAO'
        when pct_execucao >= {{ var('execucao_media') }} then 'EXECUCAO_MEDIA'
        when pct_execucao > 0 then 'BAIXA_EXECUCAO'
        else 'SEM_EXECUCAO'
    end as situacao_execucao

from {{ ref('fato_orcamento_secretaria') }}
where dotacao_atualizada > 0
order by exercicio, funcao, subfuncao
