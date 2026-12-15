-- fato_contratos: contratos da secretaria.
-- Camada Gold. Grao: contrato. dias_restantes conta a partir da data de referencia.

{{ config(materialized='table') }}

select
    contrato_id,
    envio_id,
    linha_id,
    cod_ibge,
    secretaria,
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
        then (data_fim - {{ data_referencia() }})
        else null
    end as dias_restantes

from {{ ref('stg_contratos') }}
order by data_fim asc nulls last
