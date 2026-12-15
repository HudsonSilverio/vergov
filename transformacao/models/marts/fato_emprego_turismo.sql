-- fato_emprego_turismo: empregos formais no turismo (real) - TUR13.
-- Camada Gold. Grao: municipio x mes x grupo de atividade (ACT, seed cnae_turismo).
-- Fonte: Novo CAGED / MTE (microdados de movimentacao).

{{ config(materialized='table') }}

select
    cod_ibge,
    competencia                                     as ano_mes,
    grupo_turismo                                   as grupo,
    sum(quantidade) filter (where saldo > 0)        as admissoes,
    sum(quantidade) filter (where saldo < 0)        as desligamentos,
    sum(saldo * quantidade)                         as saldo,
    max(envio_id)                                   as envio_id,
    'Novo CAGED / MTE (microdados)'                 as fonte

from {{ ref('stg_emprego_caged') }}
where atividade_turismo
group by cod_ibge, competencia, grupo_turismo
order by cod_ibge, competencia, grupo_turismo
