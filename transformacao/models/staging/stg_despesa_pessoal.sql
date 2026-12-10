-- Staging: despesa com pessoal e RCL (RGF Anexo 01).
-- Le da tabela Silver (tratada.despesa_pessoal) ja validada pelo Pydantic.
-- Padroniza nomes e tipos para a camada Gold.

{{ config(materialized='view', schema='tratada') }}

select
    id                              as despesa_pessoal_id,
    envio_id,
    exercicio,
    periodo                         as quadrimestre,
    cod_ibge,
    coluna                          as tipo_valor,
    conta                           as conta_rgf,
    cod_conta,
    valor,
    populacao,
    poder,
    instituicao,
    criado_em

from {{ source('tratada', 'despesa_pessoal') }}
