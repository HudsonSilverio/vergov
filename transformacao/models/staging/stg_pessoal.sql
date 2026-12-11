-- Staging: pessoal da secretaria.
-- Le da tabela Silver (tratada.pessoal).
-- Padroniza vinculos e lotacoes.

{{ config(materialized='view', schema='tratada') }}

select
    id                      as pessoal_id,
    envio_id,
    matricula,
    cargo,
    lower(vinculo)          as vinculo,
    lower(lotacao)          as lotacao,
    salario_bruto,
    data_admissao,
    ativo,
    criado_em

from {{ source('tratada', 'pessoal') }}
