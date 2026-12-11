-- dim_patrimonio: bens do patrimonio historico tombado.
-- Camada Gold — dimensao com estado de conservacao e alertas.

{{ config(materialized='table') }}

select
    patrimonio_id,
    bem_id_externo,
    nome,
    tipo,
    endereco,
    tombamento,
    ano_tombamento,
    estado_conservacao,
    ultima_vistoria,
    intervencao_necessaria,
    custo_estimado_restauro,
    responsavel,
    case
        when estado_conservacao = 'ruinas' then 'critico'
        when estado_conservacao = 'precario' then 'alto'
        when estado_conservacao = 'regular' then 'medio'
        else 'baixo'
    end as prioridade_restauro

from {{ ref('stg_patrimonio') }}
order by
    case estado_conservacao
        when 'ruinas' then 1
        when 'precario' then 2
        when 'regular' then 3
        when 'bom' then 4
    end
