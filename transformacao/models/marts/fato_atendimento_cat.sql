-- fato_atendimento_cat: atendimentos no CAT (SIMULADO no kit) - TUR10.
-- Camada Gold. Grao: dia x ponto x tipo de publico x origem.

{{ config(materialized='table') }}

select
    cod_ibge,
    data,
    ano_mes,
    ponto_atendimento,
    tipo_publico,
    uf_pais_origem,
    sum(quantidade)     as quantidade,
    max(envio_id)       as envio_id,
    true                as simulado

from {{ ref('stg_atendimento_cat') }}
group by cod_ibge, data, ano_mes, ponto_atendimento, tipo_publico, uf_pais_origem
order by data
