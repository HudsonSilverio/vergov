-- fato_pessoal: servidores da secretaria.
-- Camada Gold — pessoal com tempo de servico.

{{ config(materialized='table') }}

select
    pessoal_id,
    matricula,
    cargo,
    vinculo,
    lotacao,
    salario_bruto,
    data_admissao,
    ativo,
    case
        when data_admissao is not null
        then extract(year from age(current_date, data_admissao))::integer
        else null
    end as anos_servico

from {{ ref('stg_pessoal') }}
order by lotacao, cargo
