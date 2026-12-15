-- fato_despesa_pessoal: despesa com pessoal e relacao com RCL.
-- Camada Gold (pronta) — consolida dados do RGF Anexo 01.
-- Pivota o campo "tipo_valor" em colunas: total_12_meses e pct_rcl.
-- Cada linha = 1 conta RGF + 1 municipio + 1 quadrimestre.

{{ config(materialized='table') }}

with pessoal as (
    select
        envio_id,
        cod_ibge,
        exercicio,
        quadrimestre,
        conta_rgf,
        cod_conta,
        tipo_valor,
        valor,
        poder,
        instituicao
    from {{ ref('stg_despesa_pessoal') }}
),

pivotada as (
    select
        envio_id,
        cod_ibge,
        exercicio,
        quadrimestre,
        conta_rgf,
        cod_conta,
        poder,
        instituicao,
        sum(case when tipo_valor like '%ÚLTIMOS 12 MESES%' then valor else 0 end)
            as total_12_meses,
        sum(case when tipo_valor like '%sobre a RCL%' then valor else 0 end)
            as pct_rcl
    from pessoal
    group by envio_id, cod_ibge, exercicio, quadrimestre, conta_rgf, cod_conta,
             poder, instituicao
)

select
    p.envio_id,
    p.cod_ibge,
    p.exercicio,
    p.quadrimestre,
    p.conta_rgf,
    p.cod_conta,
    p.poder,
    p.instituicao,
    p.total_12_meses,
    p.pct_rcl

from pivotada p
where (p.total_12_meses + p.pct_rcl) != 0
order by p.cod_ibge, p.exercicio, p.quadrimestre, p.conta_rgf
