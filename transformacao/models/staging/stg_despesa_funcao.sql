-- Staging: despesa por funcao/subfuncao (RREO Anexo 02).
-- Le da tabela Silver (tratada.despesa_funcao) ja validada pelo Pydantic.
-- Padroniza nomes e tipos para a camada Gold.

{{ config(materialized='view', schema='tratada') }}

select
    id                              as despesa_funcao_id,
    envio_id,
    exercicio,
    periodo                         as bimestre,
    cod_ibge,
    coluna                          as tipo_valor,
    conta                           as funcao_subfuncao,
    cod_conta,
    valor,
    rotulo,
    populacao,
    criado_em

from {{ source('tratada', 'despesa_funcao') }}
