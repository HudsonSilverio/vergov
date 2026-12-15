-- Indicador: desempenho de eventos.
-- Taxa de realizacao, publico atingido e ROI por patrocinio.

{{ config(materialized='table') }}

select
    evento_id,
    envio_id,
    cod_ibge,
    nome,
    tipo,
    exercicio,
    status,
    orcamento_previsto,
    despesa_realizada,
    patrocinio_captado,
    publico_estimado,
    publico_real,
    pct_execucao_evento,
    pct_publico_atingido,
    case
        when despesa_realizada > 0
        then round((patrocinio_captado / despesa_realizada) * 100, 2)
        else 0
    end as pct_patrocinio_sobre_despesa,
    case
        when publico_real is not null and despesa_realizada > 0
        then round(despesa_realizada / publico_real, 2)
        else null
    end as custo_por_visitante

from {{ ref('fato_eventos') }}
where status = 'realizado'
order by exercicio desc, despesa_realizada desc
