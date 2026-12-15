-- Valores de referencia da Lei Robin Hood para Tiradentes (demo, secao 4.1),
-- conferidos no portal da FJP em 14/12/2026. Falha se, com o periodo
-- completo carregado, a soma por criterio nao bater ao centavo.
-- Periodo incompleto (coleta parcial) nao e testado.

with referencia (ano, mes_ini, mes_fim, criterio, esperado) as (
    values
        (2024, 1, 12, 'Turismo', 0.00),
        (2024, 1, 12, 'Patrimônio Cultural', 443255.93),
        (2024, 1, 12, 'Esportes', 398721.83),
        (2025, 1, 12, 'Turismo', 164594.93),
        (2025, 1, 12, 'Patrimônio Cultural', 527998.90),
        (2025, 1, 12, 'Esportes', 253063.34),
        (2026, 1, 10, 'Turismo', 136196.69),
        (2026, 1, 10, 'Patrimônio Cultural', 456015.30),
        (2026, 1, 10, 'Esportes', 82039.76),
        (2026, 10, 10, 'Turismo', 13633.27),
        (2026, 10, 10, 'Patrimônio Cultural', 45657.41),
        (2026, 10, 10, 'Esportes', 8142.48)
),

carregado as (
    select
        r.ano, r.mes_ini, r.mes_fim, r.criterio, r.esperado,
        count(distinct f.mes)        as meses,
        coalesce(sum(f.valor_rs), 0) as obtido
    from referencia r
    left join {{ ref('fato_repasse_icms') }} f
        on f.cod_ibge = '3168804'
        and f.ano = r.ano
        and f.mes between r.mes_ini and r.mes_fim
        and f.criterio = r.criterio
    group by r.ano, r.mes_ini, r.mes_fim, r.criterio, r.esperado
)

select *
from carregado
where meses = (mes_fim - mes_ini + 1)
    and round(obtido, 2) <> esperado
