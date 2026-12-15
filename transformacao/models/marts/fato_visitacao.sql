-- fato_visitacao: visitantes por atrativo e mes (simulado no kit) - TUR11.
-- Camada Gold. Grao: atrativo x mes.

{{ config(materialized='table') }}

select
    visitacao_id,
    envio_id,
    linha_id,
    cod_ibge,
    secretaria,
    ponto_id_externo,
    nome,
    tipo,
    mes,
    ano,
    make_date(ano, mes, 1) as ano_mes,
    visitantes,
    receita_ingresso,
    horario_funcionamento,
    necessita_manutencao

from {{ ref('stg_visitacao') }}
order by ano desc, mes desc, visitantes desc
