-- Regra do PRD (secao 7): empenhado >= liquidado >= pago.
-- Retorna as linhas que quebram a regra; o teste passa se nao houver nenhuma.
-- Tolerancia de 1 centavo para arredondamento da fonte.

select
    despesa_anual_chave,
    empenhado,
    liquidado,
    pago
from {{ ref('fato_despesa_funcao_anual') }}
where liquidado > empenhado + 0.01
   or pago > liquidado + 0.01
