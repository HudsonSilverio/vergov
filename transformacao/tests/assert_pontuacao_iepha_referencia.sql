-- Pontuacao definitiva do IEPHA (exercicio 2027) conferida em 15/12/2026
-- (demo, secoes 4 e 12-D2): Tiradentes 32,00 e Sao Joao del Rei 34,70.
-- So testa se o exercicio 2027 estiver carregado.

with referencia (cod_ibge, esperado) as (
    values ('3168804', 32.00), ('3162500', 34.70)
)

select r.cod_ibge, r.esperado, f.pontuacao_total
from referencia r
left join {{ ref('fato_pontuacao_patrimonio') }} f
    on f.cod_ibge = r.cod_ibge and f.exercicio = 2027
where exists (select 1 from {{ ref('fato_pontuacao_patrimonio') }} where exercicio = 2027)
    and (f.pontuacao_total is null or f.pontuacao_total <> r.esperado)
