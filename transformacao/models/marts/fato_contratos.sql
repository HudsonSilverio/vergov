-- fato_contratos: contratos da secretaria com fornecedores.
-- Camada Gold — contratos com calculo de dias restantes.

{{ config(materialized='table') }}

select
    contrato_id,
    contrato_id_externo,
    fornecedor,
    cnpj,
    objeto,
    tipo,
    valor,
    data_inicio,
    data_fim,
    evento_relacionado,
    situacao,
    case
        when situacao = 'vigente' and data_fim is not null
        then (data_fim - current_date)
        else null
    end as dias_restantes

from {{ ref('stg_contratos') }}
order by data_fim asc nulls last
