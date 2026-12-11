-- Staging: contratos da secretaria.
-- Le da tabela Silver (tratada.contrato).
-- Padroniza tipos e situacoes.

{{ config(materialized='view', schema='tratada') }}

select
    id                      as contrato_id,
    envio_id,
    contrato_id_externo,
    fornecedor,
    cnpj,
    objeto,
    lower(tipo)             as tipo,
    valor,
    data_inicio,
    data_fim,
    evento_relacionado,
    lower(situacao)         as situacao,
    criado_em

from {{ source('tratada', 'contrato') }}
