{#
    Chave para casar nomes de municipio vindos de fontes diferentes
    (IEPHA, Cadastur) com dim_municipio (decisao 018):
    sem acento, minusculo, so letras e numeros separados por um espaco.

      'São João del-Rei'  -> 'sao joao del rei'
      'SAO JOAO DEL REI'  -> 'sao joao del rei'
      "Pingo-d'Água"      -> 'pingo d agua'
#}
{% macro chave_nome(expressao) %}
    trim(regexp_replace(
        lower(translate(
            {{ expressao }},
            'áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ',
            'aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC'
        )),
        '[^a-z0-9]+', ' ', 'g'
    ))
{% endmacro %}
