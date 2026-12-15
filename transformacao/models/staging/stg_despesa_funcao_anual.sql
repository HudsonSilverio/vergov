-- Staging: despesa anual por funcao/subfuncao (SICONFI DCA Anexo I-E).
-- Le da tabela Silver (tratada.despesa_funcao_anual) ja validada pelo Pydantic.
-- Um DCA retificado chega como outro envio: aqui vale so o envio mais
-- recente de cada municipio x exercicio, para nao somar em dobro (decisao 010).

{{ config(materialized='view', schema='tratada') }}

with despesas as (
    select
        id,
        envio_id,
        exercicio,
        cod_ibge,
        instituicao,
        coluna,
        conta,
        funcao_codigo,
        subfuncao_codigo,
        valor,
        populacao,
        criado_em,
        max(envio_id) over (partition by cod_ibge, exercicio) as ultimo_envio_id
    from {{ source('tratada', 'despesa_funcao_anual') }}
)

select
    id                                  as despesa_funcao_anual_id,
    envio_id,
    exercicio,
    cod_ibge,
    instituicao,
    coluna                              as tipo_valor,
    conta                               as funcao_subfuncao,
    funcao_codigo,
    subfuncao_codigo,
    case
        when subfuncao_codigo is null then funcao_codigo
        else funcao_codigo || '.' || subfuncao_codigo
    end                                 as conta_codigo,
    valor,
    populacao,
    criado_em

from despesas
where envio_id = ultimo_envio_id
