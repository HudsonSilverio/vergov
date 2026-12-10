-- dim_orgao: dimensao de orgaos (secretarias) da prefeitura
-- Camada Gold (pronta)
-- Cada prefeitura tera seu seed de orgaos.
-- O campo funcao_principal permite filtrar por area (Educacao, Saude, etc.)

{{ config(materialized='table') }}

select
    orgao_id,
    cod_ibge,
    nome,
    sigla,
    funcao_principal
from {{ ref('orgaos_sjdr') }}
order by orgao_id
