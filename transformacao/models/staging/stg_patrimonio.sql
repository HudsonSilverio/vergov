-- Staging: patrimonio historico tombado.
-- Le da tabela Silver (tratada.patrimonio).
-- Padroniza tipos e estados de conservacao.

{{ config(materialized='view', schema='tratada') }}

select
    id                              as patrimonio_id,
    envio_id,
    bem_id_externo,
    nome,
    lower(tipo)                     as tipo,
    endereco,
    lower(tombamento)               as tombamento,
    ano_tombamento,
    lower(estado_conservacao)       as estado_conservacao,
    ultima_vistoria,
    intervencao_necessaria,
    custo_estimado_restauro,
    responsavel,
    criado_em

from {{ source('tratada', 'patrimonio') }}
