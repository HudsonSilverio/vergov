-- dim_municipio: dimensao de municipios de MG
-- Camada Gold (pronta) — dados de referencia para joins com fatos
-- Fonte: seed municipios_mg.csv (sera expandido com todos os municipios de MG)

{{ config(materialized='table') }}

select
    cod_ibge,
    nome,
    uf,
    populacao,
    microrregiao
from {{ ref('municipios_mg') }}
order by nome
