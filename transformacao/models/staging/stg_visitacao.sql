-- Staging: visitacao mensal em pontos turisticos.
-- Um arquivo corrigido substitui os meses que ele traz (decisao 013).

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'visitacao'), 'cod_ibge_envio, t.ano, t.mes') }}
)

select
    id                      as visitacao_id,
    envio_id,
    linha_id,
    cod_ibge_envio          as cod_ibge,
    secretaria,
    ponto_id_externo,
    nome,
    lower(tipo)             as tipo,
    mes,
    ano,
    visitantes,
    receita_ingresso,
    horario_funcionamento,
    necessita_manutencao,
    criado_em

from base
where envio_id = ultimo_envio_id
