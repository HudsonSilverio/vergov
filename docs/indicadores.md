# Indicadores legais — VerGov v1

Cada indicador vira um modelo dbt documentado com o mesmo nome.

## educacao_25
- **Nome:** Minimo constitucional em Educacao
- **Formula:** despesa_educacao / receita_impostos_transferencias
- **Limite:** >= 25% (Art. 212 da Constituicao)
- **Fonte:** RREO Anexo 08 (SICONFI)
- **Semaforo:** verde >= 26%, amarelo 25-26%, vermelho < 25%
- **Periodicidade:** bimestral

## saude_15
- **Nome:** Minimo constitucional em Saude
- **Formula:** despesa_saude / receita_impostos_transferencias
- **Limite:** >= 15% (LC 141/2012)
- **Fonte:** RREO Anexo 12 (SICONFI)
- **Semaforo:** verde >= 16%, amarelo 15-16%, vermelho < 15%
- **Periodicidade:** bimestral

## pessoal_rcl
- **Nome:** Despesa com pessoal sobre RCL
- **Formula:** despesa_pessoal / receita_corrente_liquida
- **Limite:** <= 54% (limite prudencial LRF, Art. 22)
- **Fonte:** RGF Anexo 01 (SICONFI)
- **Semaforo:** verde <= 48%, amarelo 48-54%, vermelho > 54%
- **Periodicidade:** quadrimestral

---

# Indicadores da area de turismo (demo de Tiradentes)

Catalogo no codigo: `vergov/consultas/indicadores_turismo.py` (pagina padrao de
indicador, Visao Geral e boletim usam o mesmo). Tipo: **real** (fonte publica),
**simulado** (kit `SIM_`, selo "Dado simulado") ou **calculado** (formula visivel).
Indicador que usa dado simulado herda o rotulo "simulado".

| Codigo | Indicador | Formula | Tipo | Modelo dbt |
|---|---|---|---|---|
| TUR01 | ICMS da area no ano | Turismo + Patrimonio Cultural + Esportes (var `criterios_area_turismo`) | real | `fato_repasse_icms` |
| TUR02 | Participacao da area no ICMS | TUR01 / soma de todos os criterios da FJP | real | view `v_icms_total_mensal` |
| TUR03 | Variacao do repasse | acumulado do ano / mesmo periodo do ano anterior | real | aba Dinheiro e alerta R1 |
| TUR04 | Pontuacao no ICMS Patrimonio Cultural | total do IEPHA, comparado aos vizinhos | real | `fato_pontuacao_patrimonio` |
| TUR05 | Gasto municipal da area | funcoes 13 e 27 + subfuncao 23.695 (empenhado, DCA) | real | `indicador_gasto_area_turismo` |
| TUR06 | ICMS por real gasto | TUR01 / TUR05 — comparacao, nao causa | calculado | aba Dinheiro |
| TUR07 | Ocupacao das pousadas | UH-dia ocupadas / UH-dia disponiveis (geral, uteis, fds) | simulado | `indicador_ocupacao_mensal` |
| TUR08 | Diaria media e RevPAR | receita / diarias; receita / UH-dia disponiveis | simulado | `indicador_ocupacao_mensal` |
| TUR09 | Hospedes estimados | hospedes da amostra x (UHs no Cadastur / UHs da amostra) | calculado | `indicador_ocupacao_mensal` |
| TUR10 | Atendimentos no CAT | soma por tipo de publico e origem | simulado | `fato_atendimento_cat` |
| TUR11 | Visitacao aos atrativos | soma por atrativo e mes | simulado | `fato_visitacao` |
| TUR12 | Custo por participante de evento | despesa da prefeitura / publico | simulado | `fato_eventos` |
| TUR13 | Empregos formais no turismo | admissoes - desligamentos (CNAE das ACT, seed `cnae_turismo`) | real | `fato_emprego_turismo` |
| TUR14 | Oferta cadastrada | prestadores PJ no Cadastur por atividade | real | `fato_oferta_cadastur` |
| TUR15 | Editais culturais | valor pago / valor total; prazos | simulado | `fato_editais` |

**Definicoes do BOH (decisao 019):** dias uteis = segunda a quinta; fim de semana =
sexta a domingo. `uh_ocupadas_uteis` e `uh_ocupadas_fds` sao medias de UHs ocupadas
por dia. Fim de semana vazio: a ocupacao do mes usa so os dias uteis daquela pousada.

**ISO 37120:2018 (decisao 023):** pagina "Certificacao ISO", modelo `indicador_iso_cultura_turismo`.

| ISO | Indicador | Calculo | Tipo | Situacao |
|---|---|---|---|---|
| 17.2 | % do orcamento em cultura e esporte | empenhado funcoes 13 e 27 / empenhado total x 100 (DCA) | real | com dado |
| 17.3 | Eventos culturais por 100 mil hab. | eventos festival, feira, religioso / populacao x 100 mil | simulado | com dado |
| 5.7 | Estadias de visitantes por 100 mil hab. | hospedes estimados (TUR09) / populacao x 100 mil | calculado | com dado |
| 17.1 | Instituicoes culturais e esportivas por 100 mil hab. | museus / populacao x 100 mil | simulado | parcial |
| 14.1 | m2 de recreacao coberta por hab. | sem dado | - | a completar |
| 14.2 | m2 de recreacao ao ar livre por hab. | sem dado | - | a completar |