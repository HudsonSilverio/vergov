-- dim_tempo: dimensao temporal para joins com fatos
-- Camada Gold (pronta)
-- Bimestre e quadrimestre sao importantes porque:
--   RREO (execucao orcamentaria) e publicado a cada BIMESTRE
--   RGF (gestao fiscal / pessoal) e publicado a cada QUADRIMESTRE

{{ config(materialized='table') }}

select
    ano_mes,
    ano,
    mes,
    bimestre,
    quadrimestre
from {{ ref('tempo') }}
order by ano_mes
