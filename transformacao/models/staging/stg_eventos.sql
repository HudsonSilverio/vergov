-- Staging: eventos culturais e turisticos.
-- Le da tratada.evento. A planilha de eventos e anual: um arquivo corrigido
-- do mesmo ano substitui o anterior (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(
        source('tratada', 'evento'),
        'cod_ibge_envio, extract(year from t.data_inicio)'
    ) }}
)

select
    id                      as evento_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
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
    origem_recurso,
    situacao_prestacao_contas,
    case
        when orcamento_previsto > 0
        then round((despesa_realizada / orcamento_previsto) * 100, 2)
        else 0
    end                     as pct_execucao_evento,
    criado_em

from base
where envio_id = ultimo_envio_id
