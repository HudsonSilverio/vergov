-- fato_pontuacao_patrimonio: pontuacao no ICMS Patrimonio Cultural (real) - TUR04.
-- Camada Gold. Grao: municipio x exercicio. Fonte: IEPHA-MG, pontuacao definitiva.

{{ config(materialized='table') }}

select
    pontuacao_id,
    envio_id,
    linha_id,
    cod_ibge,
    municipio_fonte,
    exercicio,
    politica_cultural,
    investimentos,
    inventario,
    protecao_municipal,
    soma_tombamentos,
    soma_registros,
    educacao_difusao,
    pontuacao_total,
    'IEPHA-MG, pontuacao definitiva do ICMS Patrimonio Cultural' as fonte

from {{ ref('stg_pontuacao_patrimonio') }}
order by exercicio, cod_ibge
