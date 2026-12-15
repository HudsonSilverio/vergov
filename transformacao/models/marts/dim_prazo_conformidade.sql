-- dim_prazo_conformidade: linha do tempo de prazos da secretaria (demo, secao 6).
-- Junta os prazos estaduais (planilha manual, com fonte de cada data) e os
-- prazos de prestacao de contas dos editais (planilha de editais, simulada no kit).
-- Grao: prazo. dias_restantes conta a partir da data de referencia.

{{ config(materialized='table') }}

with manuais as (
    select
        'manual-' || prazo_id           as prazo_chave,
        cod_ibge,
        programa,
        etapa,
        data_limite,
        responsavel,
        fonte,
        situacao_fonte,
        observacao,
        false                           as simulado,
        envio_id
    from {{ ref('stg_prazo_conformidade') }}
),

editais as (
    select
        'edital-' || edital_id          as prazo_chave,
        cod_ibge,
        'Prestacao de contas de edital' as programa,
        nome_edital                     as etapa,
        prazo_prestacao_contas          as data_limite,
        'Secretaria de Turismo, Cultura, Esporte e Lazer' as responsavel,
        'Planilha de editais da secretaria' as fonte,
        'confirmada'                    as situacao_fonte,
        null::text                      as observacao,
        true                            as simulado,
        envio_id
    from {{ ref('fato_editais') }}
    where prazo_prestacao_contas is not null
)

select
    *,
    case when data_limite is not null
        then data_limite - {{ data_referencia() }}
    end as dias_restantes
from (
    select * from manuais
    union all
    select * from editais
) prazos
order by data_limite nulls last
