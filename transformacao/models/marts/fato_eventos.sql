-- fato_eventos: calendario de eventos culturais e turisticos (simulado no kit).
-- Camada Gold. Grao: evento x edicao.
-- Custo por participante (TUR12) = despesa da prefeitura / publico.

{{ config(materialized='table') }}

select
    evento_id,
    envio_id,
    linha_id,
    cod_ibge,
    secretaria,
    evento_id_externo,
    nome,
    tipo,
    data_inicio,
    data_fim,
    exercicio,
    orcamento_previsto,
    despesa_realizada,
    publico_estimado,
    publico_real,
    patrocinio_captado,
    local,
    status,
    origem_recurso,
    situacao_prestacao_contas,
    pct_execucao_evento,
    case
        when publico_estimado > 0 and publico_real is not null
        then round((publico_real::numeric / publico_estimado) * 100, 2)
        else null
    end as pct_publico_atingido,
    case
        when coalesce(publico_real, publico_estimado) > 0
        then round(despesa_realizada / coalesce(publico_real, publico_estimado), 2)
        else null
    end as custo_por_participante

from {{ ref('stg_eventos') }}
order by data_inicio desc nulls last
