-- dim_municipio: dimensao de municipios de MG.
-- Camada Gold (pronta) - dados de referencia para joins com fatos.
-- Fonte: seed municipios_mg.csv. cod_ibge sempre texto de 7 digitos.

{{ config(materialized='table') }}

select
    cod_ibge::text  as cod_ibge,
    nome,
    uf,
    populacao,
    microrregiao
from {{ ref('municipios_mg') }}
order by nome
