-- fato_editais: editais de fomento cultural.
-- Camada Gold — editais com taxa de aprovacao.

{{ config(materialized='table') }}

select
    edital_id,
    edital_id_externo,
    nome_edital,
    lei_base,
    valor_total,
    vagas,
    data_abertura,
    data_encerramento,
    exercicio,
    inscritos,
    aprovados,
    valor_por_projeto,
    status,
    case
        when inscritos > 0
        then round((aprovados::numeric / inscritos) * 100, 2)
        else 0
    end as taxa_aprovacao

from {{ ref('stg_editais') }}
order by data_abertura desc nulls last
