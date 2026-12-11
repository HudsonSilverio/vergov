-- fato_visitacao: visitacao mensal em pontos turisticos.
-- Camada Gold — dados mensais com receita.

{{ config(materialized='table') }}

select
    visitacao_id,
    ponto_id_externo,
    nome,
    tipo,
    mes,
    ano,
    visitantes,
    receita_ingresso,
    horario_funcionamento,
    necessita_manutencao

from {{ ref('stg_visitacao') }}
order by ano desc, mes desc, visitantes desc
