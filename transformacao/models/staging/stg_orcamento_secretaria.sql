-- Staging: orcamento da secretaria de cultura e turismo.
-- Le da tabela Silver (tratada.orcamento_secretaria).
-- Calcula pct_execucao e padroniza nomes para Gold.

{{ config(materialized='view', schema='tratada') }}

select
    id                      as orcamento_id,
    envio_id,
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
    case
        when dotacao_atualizada > 0
        then round((empenhado / dotacao_atualizada) * 100, 2)
        else 0
    end                     as pct_execucao,
    criado_em

from {{ source('tratada', 'orcamento_secretaria') }}
