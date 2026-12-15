-- fato_pessoal: servidores da secretaria (sem nome nem CPF: so matricula).
-- Camada Gold. Grao: servidor.

{{ config(materialized='table') }}

select
    pessoal_id,
    envio_id,
    linha_id,
    cod_ibge,
    secretaria,
    matricula,
    cargo,
    vinculo,
    lotacao,
    salario_bruto,
    data_admissao,
    ativo,
    case
        when data_admissao is not null
        then extract(year from age({{ data_referencia() }}, data_admissao))::integer
        else null
    end as anos_servico

from {{ ref('stg_pessoal') }}
order by lotacao, cargo
