-- Staging: eventos culturais e turisticos.
-- Le da tabela Silver (tratada.evento).
-- Padroniza tipos e calcula indicadores derivados.

{{ config(materialized='view', schema='tratada') }}

select
    id                      as evento_id,
    envio_id,
    evento_id_externo,
    nome,
    lower(tipo)             as tipo,
    data_inicio,
    data_fim,
    extract(year from data_inicio)::integer as exercicio,
    orcamento_previsto,
    despesa_realizada,
    publico_estimado,
    publico_real,
    patrocinio_captado,
    local,
    lower(status)           as status,
    case
        when orcamento_previsto > 0
        then round((despesa_realizada / orcamento_previsto) * 100, 2)
        else 0
    end                     as pct_execucao_evento,
    criado_em

from {{ source('tratada', 'evento') }}
