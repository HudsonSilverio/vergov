{#
    Junta o envio a uma tabela da tratada (regra 3: origem em cada linha).

    Devolve todas as colunas da tabela mais:
      cod_ibge_envio  municipio do envio (ou da secretaria, para envios antigos)
      secretaria      secretaria dona do envio (null para dado publico)
      ultimo_envio_id envio mais recente da mesma particao (decisao 013:
                      um arquivo corrigido substitui o periodo sem apagar nada)

    Uso:
      with base as (
          {{ com_envio(source('tratada', 'visitacao'), 'cod_ibge_envio, ano, mes') }}
      )
      select ... from base where envio_id = ultimo_envio_id
#}
{% macro com_envio(relacao, particao='cod_ibge_envio') %}
    select
        t.*,
        coalesce(e.cod_ibge, s.cod_ibge)  as cod_ibge_envio,
        e.secretaria,
        max(t.envio_id) over (
            partition by {{ particao | replace('cod_ibge_envio', 'coalesce(e.cod_ibge, s.cod_ibge)') }}
        )                                  as ultimo_envio_id
    from {{ relacao }} t
    join {{ source('bruta', 'envios') }} e on e.envio_id = t.envio_id
    left join {{ source('operacao', 'secretarias') }} s on s.secretaria = e.secretaria
{% endmacro %}
