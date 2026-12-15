-- Staging: despesa por funcao/subfuncao (SICONFI RREO Anexo 02).
-- Um RREO retificado chega como outro envio: vale o mais recente de cada
-- municipio x exercicio x bimestre (decisoes 010 e 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'despesa_funcao'), 't.cod_ibge, t.exercicio, t.periodo') }}
)

select
    id                              as despesa_funcao_id,
    envio_id,
    linha_id,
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

from base
where envio_id = ultimo_envio_id
