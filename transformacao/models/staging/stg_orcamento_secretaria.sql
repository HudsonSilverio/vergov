-- Staging: orcamento da secretaria de cultura e turismo.
-- Le da tratada.orcamento_secretaria. Um arquivo corrigido do mesmo exercicio
-- substitui o anterior: vale o envio mais recente (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'orcamento_secretaria'), 'cod_ibge_envio, exercicio') }}
)

select
    id                      as orcamento_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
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
    case
        when dotacao_atualizada > 0
        then round((empenhado / dotacao_atualizada) * 100, 2)
        else 0
    end                     as pct_execucao,
    criado_em

from base
where envio_id = ultimo_envio_id
