-- Alertas da secretaria de cultura e turismo (contratos, patrimonio, editais,
-- manutencao). Um registro para cada situacao que precisa de atencao.
-- Limites em dbt_project.yml (vars contrato_dias_*), nunca no SQL.

{{ config(materialized='table') }}

-- Alerta 1: Contrato vencendo
with alertas_contratos as (
    select
        cod_ibge,
        'contrato_vencendo' as tipo_alerta,
        case
            when dias_restantes <= {{ var('contrato_dias_critico') }} then 'critico'
            when dias_restantes <= {{ var('contrato_dias_alto') }} then 'alto'
            else 'medio'
        end as gravidade,
        'Contrato com ' || fornecedor || ' vence em ' || dias_restantes
            || ' dias (' || objeto || ')' as mensagem,
        valor as valor_referencia,
        data_fim as data_referencia
    from {{ ref('fato_contratos') }}
    where situacao = 'vigente'
        and dias_restantes is not null
        and dias_restantes between 0 and {{ var('contrato_dias_aviso') }}
),

-- Alerta 2: Bem do patrimonio em estado precario ou ruinas
alertas_patrimonio as (
    select
        cod_ibge,
        'patrimonio_precario' as tipo_alerta,
        case
            when estado_conservacao = 'ruinas' then 'critico'
            else 'alto'
        end as gravidade,
        nome || ' em estado ' || estado_conservacao
            || case when intervencao_necessaria then ' — intervencao necessaria' else '' end
            as mensagem,
        custo_estimado_restauro as valor_referencia,
        ultima_vistoria as data_referencia
    from {{ ref('dim_patrimonio') }}
    where estado_conservacao in ('precario', 'ruinas')
),

-- Alerta 3: Edital com prestacao de contas pendente
alertas_editais as (
    select
        cod_ibge,
        'edital_pendente' as tipo_alerta,
        'medio' as gravidade,
        'Edital "' || nome_edital || '" (' || lei_base || ') em prestacao de contas'
            as mensagem,
        valor_total as valor_referencia,
        data_encerramento as data_referencia
    from {{ ref('fato_editais') }}
    where status = 'prestacao_contas'
),

-- Alerta 4: Ponto turistico necessitando manutencao
alertas_manutencao as (
    select distinct
        cod_ibge,
        'manutencao_ponto' as tipo_alerta,
        'medio' as gravidade,
        nome || ' (' || tipo || ') necessita manutencao' as mensagem,
        0::numeric as valor_referencia,
        null::date as data_referencia
    from {{ ref('fato_visitacao') }}
    where necessita_manutencao = true
)

select *
from (
    select * from alertas_contratos
    union all
    select * from alertas_patrimonio
    union all
    select * from alertas_editais
    union all
    select * from alertas_manutencao
) todos
order by
    case gravidade
        when 'critico' then 1
        when 'alto' then 2
        when 'medio' then 3
    end
