-- Indicador Legal: Despesa com Pessoal / RCL.
-- LRF Art. 19/20: Limite maximo = 54% da RCL para Executivo municipal.
-- Limite prudencial = 51,3% (95% do maximo).
-- Limite de alerta = 48,6% (90% do maximo).
--
-- A API do SICONFI ja traz o pct_rcl calculado na conta DespesaComPessoalTotal.
-- Usamos esse valor diretamente.

{{ config(materialized='table') }}

with pessoal as (
    select
        cod_ibge,
        exercicio,
        quadrimestre,
        cod_conta,
        total_12_meses,
        pct_rcl
    from {{ ref('fato_despesa_pessoal') }}
    where cod_conta in (
        'DespesaComPessoalTotal',
        'DespesaComPessoalLiquida',
        'LimiteMaximoDespesaComPessoalTotal',
        'LimitePrudencialDespesaComPessoalTotal',
        'LimiteDeAlertaDespesaComPessoalTotal'
    )
),

resumo as (
    select
        cod_ibge,
        exercicio,
        quadrimestre,
        max(case when cod_conta = 'DespesaComPessoalLiquida'
            then total_12_meses else 0 end) as despesa_pessoal_12m,
        max(case when cod_conta = 'DespesaComPessoalTotal'
            then pct_rcl else 0 end) as percentual_rcl,
        max(case when cod_conta = 'LimiteMaximoDespesaComPessoalTotal'
            then pct_rcl else 0 end) as limite_maximo,
        max(case when cod_conta = 'LimitePrudencialDespesaComPessoalTotal'
            then pct_rcl else 0 end) as limite_prudencial,
        max(case when cod_conta = 'LimiteDeAlertaDespesaComPessoalTotal'
            then pct_rcl else 0 end) as limite_alerta
    from pessoal
    group by cod_ibge, exercicio, quadrimestre
)

select
    cod_ibge,
    exercicio,
    quadrimestre,
    'pessoal_rcl' as indicador,
    despesa_pessoal_12m,
    percentual_rcl,
    limite_maximo,
    limite_prudencial,
    limite_alerta,
    case
        when percentual_rcl > limite_maximo then 'ACIMA_LIMITE'
        when percentual_rcl > limite_prudencial then 'PRUDENCIAL'
        when percentual_rcl > limite_alerta then 'ALERTA'
        else 'DENTRO_LIMITE'
    end as situacao

from resumo
where percentual_rcl > 0
order by cod_ibge, exercicio, quadrimestre
