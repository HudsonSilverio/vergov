-- fato_editais: editais de fomento cultural (simulado no kit).
-- Camada Gold. Grao: edital. Inclui o prazo da prestacao de contas (TUR15).

{{ config(materialized='table') }}

select
    edital_id,
    envio_id,
    linha_id,
    cod_ibge,
    secretaria,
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
    valor_pago,
    prazo_prestacao_contas,
    status,
    case
        when inscritos > 0
        then round((aprovados::numeric / inscritos) * 100, 2)
        else 0
    end as taxa_aprovacao,
    case
        when valor_total > 0 and valor_pago is not null
        then round((valor_pago / valor_total) * 100, 2)
        else null
    end as pct_pago,
    case
        when prazo_prestacao_contas is not null
        then (prazo_prestacao_contas - {{ data_referencia() }})
        else null
    end as dias_para_prestacao_contas

from {{ ref('stg_editais') }}
order by data_abertura desc nulls last
