-- Alertas fiscais automaticos.
-- Gera um registro para cada situacao que precisa de atencao.
-- O painel e a IA consultam esta tabela para avisar o gestor.

{{ config(materialized='table') }}

-- Alerta 1: Pessoal/RCL acima do limite de alerta
with alertas_pessoal as (
    select
        cod_ibge,
        exercicio,
        quadrimestre as periodo,
        'quadrimestre' as tipo_periodo,
        indicador,
        percentual_rcl as valor_atual,
        limite_maximo as valor_referencia,
        situacao,
        case situacao
            when 'ACIMA_LIMITE' then 'critico'
            when 'PRUDENCIAL' then 'alto'
            when 'ALERTA' then 'medio'
            else null
        end as gravidade,
        'Despesa com pessoal em ' || percentual_rcl || '% da RCL (limite: '
            || limite_maximo || '%)' as mensagem
    from {{ ref('indicador_pessoal_rcl') }}
    where situacao != 'DENTRO_LIMITE'
),

-- Alerta 2: Execucao orcamentaria baixa em funcoes com dotacao relevante
alertas_execucao as (
    select
        cod_ibge,
        exercicio,
        bimestre as periodo,
        'bimestre' as tipo_periodo,
        'execucao_' || lower(replace(funcao_subfuncao, ' ', '_')) as indicador,
        pct_execucao as valor_atual,
        {{ var('execucao_media') }}::numeric as valor_referencia,
        situacao_execucao as situacao,
        'medio' as gravidade,
        funcao_subfuncao || ': execucao de apenas ' || pct_execucao
            || '% (dotacao: R$ ' || dotacao_atualizada || ')' as mensagem
    from {{ ref('indicador_execucao_funcao') }}
    where situacao_execucao in ('BAIXA_EXECUCAO', 'SEM_EXECUCAO')
        and dotacao_atualizada > {{ var('dotacao_minima_alerta') }}
)

select * from (
    select * from alertas_pessoal
    union all
    select * from alertas_execucao
) alertas
order by
    case gravidade
        when 'critico' then 1
        when 'alto' then 2
        when 'medio' then 3
        else 4
    end,
    cod_ibge, exercicio, periodo
