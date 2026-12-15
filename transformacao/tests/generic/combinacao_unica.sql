{#
    Teste generico: a combinacao das colunas nao se repete (grao do modelo).
    Uso no .yml:
        tests:
          - combinacao_unica:
              arguments:
                columns: [cod_ibge, ano, mes, criterio]
#}
{% test combinacao_unica(model, columns) %}
select {{ columns | join(', ') }}, count(*) as repeticoes
from {{ model }}
group by {{ columns | join(', ') }}
having count(*) > 1
{% endtest %}
