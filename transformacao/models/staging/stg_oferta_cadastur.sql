-- Staging: prestadores do Cadastur (so PJ, so MG; sem nome, endereco ou contato).
-- Casa municipio + UF com o seed (chave_nome, decisao 018). Vale o arquivo
-- mais recente de cada atividade x trimestre.

{{ config(materialized='view', schema='tratada') }}

with base as (
    {{ com_envio(source('tratada', 'oferta_cadastur'), 't.atividade, t.data_referencia') }}
),

municipios as (
    {{ municipios_por_nome() }}
)

select
    b.id                        as oferta_id,
    b.envio_id,
    b.linha_id,
    m.cod_ibge,
    b.municipio                 as municipio_fonte,
    b.uf,
    b.data_referencia,
    b.atividade,
    b.cnpj,
    b.situacao_cadastral,
    b.situacao_atividade,
    b.tipo_estabelecimento,
    b.tipo_hospedagem,
    b.unidades_habitacionais,
    b.leitos

from base b
left join municipios m
    on m.uf = b.uf and m.chave = {{ chave_nome('b.municipio') }}
where b.envio_id = b.ultimo_envio_id
