-- fato_oferta_cadastur: oferta turistica cadastrada no Cadastur (real) - TUR14.
-- Camada Gold. Grao: municipio x trimestre (data de referencia) x atividade.
-- So contagens (LGPD): nenhum CNPJ ou nome sai desta tabela.
-- UHs e leitos alimentam o TUR09 (hospedes estimados).

{{ config(materialized='table') }}

select
    cod_ibge,
    data_referencia,
    atividade,
    count(distinct cnpj)                                    as quantidade,
    count(distinct cnpj) filter (
        where situacao_cadastral ilike 'regular'
    )                                                       as quantidade_regular,
    coalesce(sum(unidades_habitacionais), 0)                as unidades_habitacionais,
    coalesce(sum(leitos), 0)                                as leitos,
    max(envio_id)                                           as envio_id,
    'Cadastur / Ministerio do Turismo (dados.turismo.gov.br)' as fonte

from {{ ref('stg_oferta_cadastur') }}
where cod_ibge is not null
group by cod_ibge, data_referencia, atividade
order by cod_ibge, data_referencia, atividade
