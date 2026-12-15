-- Staging: despesa com pessoal e RCL (SICONFI RGF Anexo 01).
-- Um RGF retificado chega como outro envio: vale o mais recente de cada
-- municipio x exercicio x quadrimestre (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'despesa_pessoal'), 't.cod_ibge, t.exercicio, t.periodo') }}
)

select
    id                              as despesa_pessoal_id,
    envio_id,
    linha_id,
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

from base
where envio_id = ultimo_envio_id
