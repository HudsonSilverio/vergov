-- fato_despesa_funcao_anual: despesa do ano por funcao/subfuncao.
-- Camada Gold (pronta) — consolida o SICONFI DCA Anexo I-E.
-- Pivota o "tipo_valor" em colunas (empenhado, liquidado, pago, restos a pagar).
-- Cada linha = 1 municipio + 1 exercicio + 1 funcao ou subfuncao.
-- Linhas de funcao (nivel = 'funcao') somam o total do municipio;
-- linhas de subfuncao detalham a funcao. Nao some os dois niveis juntos.

{{ config(materialized='table') }}

with despesas as (
    select *
    from {{ ref('stg_despesa_funcao_anual') }}
),

pivotada as (
    select
        cod_ibge,
        exercicio,
        conta_codigo,
        funcao_codigo,
        subfuncao_codigo,
        max(funcao_subfuncao)   as funcao_subfuncao,
        max(instituicao)        as instituicao,
        max(envio_id)           as envio_id,
        sum(case when tipo_valor = 'Despesas Empenhadas' then valor else 0 end)
            as empenhado,
        sum(case when tipo_valor = 'Despesas Liquidadas' then valor else 0 end)
            as liquidado,
        sum(case when tipo_valor = 'Despesas Pagas' then valor else 0 end)
            as pago,
        sum(case when tipo_valor = 'Inscrição de Restos a Pagar Não Processados'
            then valor else 0 end)
            as restos_pagar_nao_processados,
        sum(case when tipo_valor = 'Inscrição de Restos a Pagar Processados'
            then valor else 0 end)
            as restos_pagar_processados
    from despesas
    group by cod_ibge, exercicio, conta_codigo, funcao_codigo, subfuncao_codigo
)

select
    cod_ibge || '-' || exercicio || '-' || conta_codigo    as despesa_anual_chave,
    cod_ibge,
    exercicio,
    conta_codigo,
    funcao_codigo,
    subfuncao_codigo,
    case when subfuncao_codigo is null then 'funcao' else 'subfuncao' end
        as nivel,
    funcao_subfuncao,
    instituicao,
    empenhado,
    liquidado,
    pago,
    restos_pagar_nao_processados,
    restos_pagar_processados,
    envio_id,
    'SICONFI DCA Anexo I-E'     as fonte

from pivotada
order by cod_ibge, exercicio, conta_codigo
