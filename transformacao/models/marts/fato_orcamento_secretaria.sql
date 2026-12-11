-- fato_orcamento_secretaria: orcamento da secretaria de cultura e turismo.
-- Camada Gold — consolida orcamento por funcao/subfuncao/programa/acao.

{{ config(materialized='table') }}

select
    orcamento_id,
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
order by exercicio, funcao, subfuncao
