-- Alertas da area de turismo (demo, secao 8).
-- Limites em dbt_project.yml (vars alerta_*); textos de 5 partes em
-- config/alertas_turismo.yaml (o painel monta o texto com 'parametros').
-- Um alerta que usa dado do kit herda simulado = true (demo, secao 11).
--
--   queda_repasse        R1  criterio com queda > limite no acumulado do ano
--   criterio_zerado      R2  criterio zerado no ano que recebia no anterior
--   prazo_conformidade        prazo a <= 30 dias (atencao) ou <= 7 dias (critico)
--   arquivo_nao_enviado  T3  mes sem BOH ou CAT (depois do dia limite)
--   ocupacao_fora_normal T4  ocupacao > limite acima/abaixo do mesmo mes em anos anteriores
--   custo_evento         T5  custo por participante > fator x mediana
--   qualidade_dado       T8  pousada sem fins de semana preenchidos

{{ config(materialized='table') }}

{% set ref_data = data_referencia() %}

with repasse_ano as (
    select cod_ibge, criterio, ano, mes, valor_rs, indice
    from {{ ref('fato_repasse_icms') }}
    where area_turismo
),

ano_atual as (
    select cod_ibge, max(ano) as ano from repasse_ano group by cod_ibge
),

-- R1: acumulado do ano atual contra os mesmos meses do ano anterior
acumulado as (
    select
        r.cod_ibge, r.criterio, a.ano,
        sum(r.valor_rs) filter (where r.ano = a.ano)                         as valor_atual,
        sum(r.valor_rs) filter (where r.ano = a.ano - 1 and r.mes in (
            select mes from repasse_ano x
            where x.cod_ibge = r.cod_ibge and x.criterio = r.criterio and x.ano = a.ano
        ))                                                                    as valor_anterior,
        max(r.mes) filter (where r.ano = a.ano)                              as ate_mes
    from repasse_ano r
    join ano_atual a on a.cod_ibge = r.cod_ibge
    group by r.cod_ibge, r.criterio, a.ano
),

queda_repasse as (
    select
        'queda_repasse-' || cod_ibge || '-' || criterio || '-' || ano  as alerta_chave,
        cod_ibge, 'queda_repasse' as tipo, 'atencao' as nivel, false as simulado,
        make_date(ano, ate_mes, 1) as data_alerta,
        'FJP - Lei Robin Hood' as fonte,
        jsonb_build_object(
            'criterio', criterio, 'ano', ano, 'ate_mes', ate_mes,
            'valor_atual', round(valor_atual, 2), 'valor_anterior', round(valor_anterior, 2),
            'variacao', round((valor_atual - valor_anterior) / valor_anterior * 100, 1)
        ) as parametros
    from acumulado
    where valor_anterior > 0
      and (valor_atual - valor_anterior) / valor_anterior * 100 < -{{ var('alerta_queda_repasse_pct') }}
),

-- R2: criterio zerado o ano inteiro, depois de receber no ano anterior (historico)
por_ano as (
    select cod_ibge, criterio, ano, sum(valor_rs) as total, max(indice) as indice_max,
           count(distinct mes) as meses
    from repasse_ano group by cod_ibge, criterio, ano
),

-- A API da FJP so tem dados a partir de 2024 (decisao 021): o ano de comparacao
-- e o vizinho carregado (anterior, ou o seguinte se nao houver anterior).
criterio_zerado as (
    select distinct on (z.cod_ibge, z.criterio, z.ano)
        'criterio_zerado-' || z.cod_ibge || '-' || z.criterio || '-' || z.ano as alerta_chave,
        z.cod_ibge, 'criterio_zerado' as tipo, 'critico' as nivel, false as simulado,
        make_date(z.ano, 12, 1) as data_alerta,
        'FJP - Lei Robin Hood' as fonte,
        jsonb_build_object(
            'criterio', z.criterio, 'ano', z.ano, 'ano_comparado', p.ano,
            'total_comparado', round(p.total, 2), 'indice_comparado', p.indice_max,
            'historico', z.ano < (select max(ano) from por_ano x where x.cod_ibge = z.cod_ibge)
        ) as parametros
    from por_ano z
    join por_ano p
        on p.cod_ibge = z.cod_ibge and p.criterio = z.criterio
        and p.ano in (z.ano - 1, z.ano + 1)
    where z.total = 0 and z.meses = 12 and p.total > 0
    order by z.cod_ibge, z.criterio, z.ano, p.ano  -- prefere o ano anterior
),

prazo as (
    select
        'prazo-' || prazo_chave as alerta_chave,
        cod_ibge, 'prazo_conformidade' as tipo,
        case when dias_restantes <= {{ var('alerta_prazo_dias_critico') }} then 'critico'
             else 'atencao' end as nivel,
        simulado,
        data_limite as data_alerta,
        fonte,
        jsonb_build_object(
            'programa', programa, 'etapa', etapa, 'dias', dias_restantes,
            'data_limite', to_char(data_limite, 'DD/MM/YYYY'),
            'responsavel', coalesce(responsavel, 'Secretaria')
        ) as parametros
    from {{ ref('dim_prazo_conformidade') }}
    where dias_restantes between 0 and {{ var('alerta_prazo_dias_atencao') }}
),

-- T3: meses sem envio (BOH ou CAT) entre o primeiro mes com dado e o mes anterior
-- a data de referencia (depois do dia limite de envio)
meses_esperados as (
    select fonte_arquivo, cod_ibge, generate_series(primeiro, ultimo_esperado, interval '1 month')::date as ano_mes
    from (
        select 'BOH' as fonte_arquivo, cod_ibge, min(ano_mes) as primeiro from {{ ref('fato_ocupacao') }} group by cod_ibge
        union all
        select 'CAT', cod_ibge, min(ano_mes) from {{ ref('fato_atendimento_cat') }} group by cod_ibge
    ) inicio
    cross join lateral (
        select (date_trunc('month', {{ ref_data }})
                - case when extract(day from {{ ref_data }}) > {{ var('alerta_dia_limite_envio') }}
                       then interval '1 month' else interval '2 month' end)::date as ultimo_esperado
    ) fim
),

meses_com_dado as (
    select distinct 'BOH' as fonte_arquivo, cod_ibge, ano_mes from {{ ref('fato_ocupacao') }}
    union
    select distinct 'CAT', cod_ibge, ano_mes from {{ ref('fato_atendimento_cat') }}
),

nao_enviado as (
    select
        'nao_enviado-' || e.fonte_arquivo || '-' || e.cod_ibge || '-' || e.ano_mes as alerta_chave,
        e.cod_ibge, 'arquivo_nao_enviado' as tipo, 'atencao' as nivel, true as simulado,
        e.ano_mes as data_alerta,
        'Envios da secretaria' as fonte,
        jsonb_build_object(
            'tipo_arquivo', e.fonte_arquivo,
            'mes_referencia', to_char(e.ano_mes, 'MM/YYYY'),
            'dias', ({{ ref_data }} - (e.ano_mes + interval '1 month')::date
                     - {{ var('alerta_dia_limite_envio') }} + 1)
        ) as parametros
    from meses_esperados e
    left join meses_com_dado d
        on d.fonte_arquivo = e.fonte_arquivo and d.cod_ibge = e.cod_ibge and d.ano_mes = e.ano_mes
    where d.ano_mes is null
),

-- T4: ocupacao muito acima ou abaixo do mesmo mes nos anos anteriores
ocupacao as (
    select
        'ocupacao-' || cod_ibge || '-' || ano_mes as alerta_chave,
        cod_ibge, 'ocupacao_fora_normal' as tipo, 'informativo' as nivel, true as simulado,
        ano_mes as data_alerta,
        'Boletim de Ocupacao Hoteleira (kit simulado)' as fonte,
        jsonb_build_object(
            'mes', to_char(ano_mes, 'MM/YYYY'), 'valor', taxa_ocupacao,
            'media', media_mesmo_mes_anos_anteriores,
            'variacao', round((taxa_ocupacao - media_mesmo_mes_anos_anteriores)
                              / media_mesmo_mes_anos_anteriores * 100, 1),
            'direcao', case when taxa_ocupacao > media_mesmo_mes_anos_anteriores
                            then 'acima' else 'abaixo' end
        ) as parametros
    from {{ ref('indicador_ocupacao_mensal') }}
    where media_mesmo_mes_anos_anteriores > 0
      and abs(taxa_ocupacao - media_mesmo_mes_anos_anteriores)
          / media_mesmo_mes_anos_anteriores * 100 > {{ var('alerta_ocupacao_variacao_pct') }}
),

-- T5: custo por participante muito acima da mediana dos eventos
mediana_eventos as (
    select cod_ibge,
           percentile_cont(0.5) within group (order by custo_por_participante) as mediana
    from {{ ref('fato_eventos') }}
    where custo_por_participante is not null
    group by cod_ibge
),

custo_evento as (
    select
        'custo_evento-' || e.evento_id as alerta_chave,
        e.cod_ibge, 'custo_evento' as tipo, 'atencao' as nivel, true as simulado,
        e.data_inicio as data_alerta,
        'Calendario de eventos (kit simulado)' as fonte,
        jsonb_build_object(
            'evento', e.nome, 'custo_pp', e.custo_por_participante,
            'mediana_pp', round(m.mediana::numeric, 2),
            'fator', round(e.custo_por_participante / m.mediana::numeric, 1)
        ) as parametros
    from {{ ref('fato_eventos') }} e
    join mediana_eventos m on m.cod_ibge = e.cod_ibge
    where e.custo_por_participante > {{ var('alerta_custo_evento_fator_mediana') }} * m.mediana
),

-- T8: pousada sem fins de semana preenchidos (aviso de qualidade, nao bloqueia)
qualidade as (
    select
        'qualidade-fds-' || ocupacao_id as alerta_chave,
        cod_ibge, 'qualidade_dado' as tipo, 'informativo' as nivel, true as simulado,
        ano_mes as data_alerta,
        'Boletim de Ocupacao Hoteleira (kit simulado)' as fonte,
        jsonb_build_object(
            'pousada', pousada, 'mes', to_char(ano_mes, 'MM/YYYY'),
            'campo', 'uh_ocupadas_fds', 'envio_id', envio_id
        ) as parametros
    from {{ ref('fato_ocupacao') }}
    where not fds_preenchido
)

select * from queda_repasse
union all select * from criterio_zerado
union all select * from prazo
union all select * from nao_enviado
union all select * from ocupacao
union all select * from custo_evento
union all select * from qualidade
