-- fato_orcamento_secretaria: orcamento da secretaria por acao.
-- Camada Gold. Grao: municipio x exercicio x funcao/subfuncao/programa/acao.

{{ config(materialized='table') }}

select
    orcamento_id,
    envio_id,
    linha_id,
    cod_ibge,
    secretaria,
    exercicio,
    funcao,
    subfuncao,
    programa,
    acao,
    dotacao_inicial,
    credito_adicional,
    dotacao_atualizada,
    empenhado,
    liquidado,
    pago,
    pct_execucao

from {{ ref('stg_orcamento_secretaria') }}
order by cod_ibge, exercicio, funcao, subfuncao
