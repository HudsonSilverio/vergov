# Handoff — estado atual do projeto

Ultima atualizacao: 2026-12-15

## O que ja esta pronto

### Fase 0 — Preparacao do Ambiente
- Python 3.13, uv, Docker, Git instalados e verificados

### Fase 1 — Fundacao
- [x] pyproject.toml com dependencias + taskipy + bcrypt + pyyaml
- [x] compose.yaml com Postgres 18 (volume em /var/lib/postgresql)
- [x] .env.example + .gitignore
- [x] Sistema de migracoes SQL numeradas (vergov/banco/migrar.py)
- [x] Migracoes 001-005: esquemas, tabelas bruta, rejeicoes, auditoria, Silver
- [x] Projeto dbt + dim_municipio + dim_tempo + dim_orgao + 6 testes dbt
- [x] Pre-commit com ruff (check + format)
- [x] 10 testes pytest passando

### Fase 2 — Pipeline de Dados
- [x] Coletor SICONFI (vergov/publicos/coletor_siconfi.py)
- [x] Regras YAML (rreo_anexo_02, rgf_anexo_01)
- [x] Leitor generico (vergov/leitor/leitor.py) — JSON, CSV e Excel
- [x] Contratos Pydantic: DespesaFuncao, DespesaPessoal
- [x] Validador (vergov/validador/validador.py) — batch insert
- [x] dbt staging + marts + indicadores + alertas (77 testes)

### Fase 3 — MVP Tiradentes (Secretaria de Cultura e Turismo)
- [x] Migracao 006: tabela operacao.usuarios (login bcrypt)
- [x] Migracao 007: schema sec_cultura_turismo (views + role isolada)
- [x] Migracao 008: 7 tabelas Silver para cultura/turismo (orcamento, eventos, patrimonio, editais, visitacao, contratos, pessoal)
- [x] Migracao 009: views novas no schema isolado + recriacao das views originais
- [x] Modulo de autenticacao (vergov/acesso/autenticacao.py)
- [x] Modulo de consultas (vergov/consultas/consultas.py) — porta unica de leitura com 3s timeout + consultas ISO 37120
- [x] 7 contratos Pydantic novos (OrcamentoSecretaria, Evento, Patrimonio, EditalFomento, Visitacao, ContratoSecretaria, Pessoal)
- [x] 7 regras YAML em regras/manual/tiradentes/
- [x] Validador atualizado com 9 tipos de contrato
- [x] 17 modelos dbt novos (staging + marts + indicadores + alertas da secretaria)
- [x] Painel Streamlit com branding VerGov (tema escuro, logo, cores oficiais)
- [x] Sidebar: Dashboard (abas Orcamento/Eventos/Patrimonio/Fiscal), Alertas, Certificacao ISO, Upload
- [x] Pagina de Upload de arquivos (CSV/Excel → pipeline completo)
- [x] Pagina de Certificacao ISO 37120 (indicadores mapeados, fontes, semaforo)
- [x] Leitor aceita upload via bytes (ler_bytes) para preview no painel
- [x] Upload reprocessa envios que falharam/tiveram 0 validos, roda dbt automaticamente (via venv/uv) e recria views sec_cultura_turismo
- [x] Dashboard completo com abas Orcamento, Eventos, Patrimonio, Visitacao, Contratos, Editais, Pessoal e Dados Fiscais
- [x] Graficos profissionais com Plotly (gauge, donut, barra horizontal, linha, scatter, funil, histograma)
- [x] Modulo vergov/painel/graficos.py com tema escuro VerGov reutilizavel
- [x] Historico de envios com opcao de exclusao (cascata Silver -> rejeicoes -> linhas -> envio)
- [x] Assistente IA: esqueleto completo (vergov/assistente/assistente.py) com pipeline 2 chamadas
- [x] Chat da IA na sidebar (placeholder, verifica se pydantic-ai esta instalado)
- [x] Contratos __init__.py exporta todos os 9 modelos
- [x] Bugfixes: badge fiscal, pd.isna com listas, visitacao mes/ano mode=before, alertas_fiscais ordenacao
- [x] Cache @st.cache_data(ttl=300) em todas as consultas de leitura do painel (dashboard, alertas, certificacao ISO, app.py). Upload/historico sem cache para refletir mudancas imediatas.

### Deploy de teste (2026-12-12)
- [x] Streamlit Community Cloud + Postgres no Neon (requirements.txt, st.secrets). Fora do plano original (a Fatia 4 preve Oracle); serve para mostrar a demo.
- [x] Redesign visual: mobile responsivo, componentes HTML (`vergov/painel/componentes.py`, `estilo.py`), KPIs, graficos com titulo-conclusao

### Demo Tiradentes (docs/demo-turismo-tiradentes.md, etapas D0-D5)
- [x] **D1** Coletor Robin Hood/FJP (`vergov/publicos/coletor_robin_hood.py`) + regra `regras/publico/fjp_robin_hood/valores_mes.yaml` + migracao 010 (`tratada.repasse_icms` + view) + aba Dinheiro (ICMS). Obs.: nao ha modelo dbt `fato_repasse_icms`; o painel le a view direto da tratada.
- [~] **D2** Parcial: SICONFI coletado para Tiradentes (2023-2024); `config/alertas_turismo.yaml`; alertas R1/R2; abas Visao Geral, Prazos e Oferta e Empregos (placeholder). Fontes conferidas em 15/12 (decisoes 006-009).
  - [x] **SICONFI DCA Anexo I-E** (15/12): `ColetorSiconfi.coletar_dca`, regra `regras/publico/siconfi/dca_anexo_i_e.yaml`, contrato `DespesaFuncaoAnual`, migracao 012 (`tratada.despesa_funcao_anual`), dbt `stg_despesa_funcao_anual` + `fato_despesa_funcao_anual` + teste empenhado >= liquidado >= pago, `tests/test_siconfi_dca.py` (28 testes, sem banco). Decisoes 010 e 011. **Rodado contra o banco em 15/12** (Docker Desktop reinstalado, banco novo): envios 1-4 = DCA 2024 e 2025 de Tiradentes (3168804) e SJDR (3162500); 1.059 registros, 29 linhas de total geral ignoradas pela regra, 1.030 validas, 0 rejeitadas; `fato_despesa_funcao_anual` com 232 linhas; teste empenhado >= liquidado >= pago passou.
  - [ ] View `sec_cultura_turismo` para o DCA anual (ainda nao existe; criar quando o painel usar o dado)
  - [ ] Conferir com a area: SJDR funcao 13 (Cultura) empenhou R$ 6,99 mi em 2024 e R$ 18,10 mi em 2025 (2,6x)
  - [ ] Cadastur → IEPHA → CAGED (CAGED precisa de `py7zr`, aprovado para quando chegar la)
  - [ ] `fato_repasse_icms` no dbt (faltou na D1)
- [ ] **D3** Gerador do kit `SIM_TIR_TUR_*` + testes T1-T8 (so ha contratos e tabelas de CAT e BOH, migracao 011)
- [~] **D4** 12 abas no dashboard; faltam pagina padrao de indicador, comparacao regional, boletim PDF, selo "simulado"
- [ ] **D5** Assistente IA (`assistente.py` ainda so esqueleto, 7 metodos com NotImplementedError)

## Numeros atuais (15/12, banco novo com so o DCA carregado)
- pytest: 146 passaram, 19 falharam. Nenhuma falha e do DCA (os 28 testes novos passaram):
  - 13 (`test_consultas.py`, `test_contratos.py::TestTabelasSilver`): o banco novo so tem o DCA; faltam RREO/RGF de SJDR e o kit SIM da secretaria
  - 3 (`test_excluir_envio.py`): o teste insere `regra_id` em `tratada.rejeicoes`, coluna que nenhuma migracao cria (o validador nao usa). Bug no teste.
  - 3 (`test_graficos.py::TestLayoutTemaEscuro`): o grafico usa fundo transparente `rgba(0,0,0,0)` e o teste espera `#0E1218`. Teste desatualizado desde o redesign.
- dbt build: 204/204 passando (29 modelos + 3 seeds + testes)
- 12 migracoes SQL
- 13 regras YAML
- 13 contratos Pydantic

## Dividas conhecidas
- `vergov/ingestao/` e `vergov/processador/` vazios: o upload chama o pipeline direto do painel, sem fila (Regra 1).
- Views `sec_*` invalidam apos `dbt build` (decisao 005); recriacao ainda manual/no upload.
- **Banco do zero nao sobe com um comando so:** as migracoes 007 e 009 criam views sobre tabelas `pronta.*` que so o dbt cria (dependencia circular). Em 15/12 foi preciso alternar migrar → dbt seed/run parcial → migrar (ver "Como rodar do zero"). Falta decidir a correcao (ex.: tirar as views `sec_*` das migracoes numeradas e criar num passo pos-dbt).
- `dados_teste/uploads/` tem 7 arquivos sem prefixo `SIM_`: conferir se sao sinteticos (Regra 10).
- `docs/layout-plataforma-streamlit.md` citado no roteiro da demo nao existe.
- Decisoes do Robin Hood (API, valores de referencia) estao so no doc da demo, nao em `decisoes.md`.
- Coletor do Robin Hood grava direto em `tratada.repasse_icms` sem passar pelo leitor/validador (Regra 1); a regra YAML dele nao e usada (decisao 011).

## Proximo passo
1. Decidir a correcao da dependencia circular migracoes x dbt e corrigir os 6 testes quebrados (excluir_envio e graficos); recarregar RREO/RGF de SJDR e o kit SIM para os outros 13.
2. D2 seguinte: Cadastur (coletor CKAN + casamento nome/UF → IBGE em regra YAML).
3. Depois: IEPHA, CAGED, D3 (kit + T1-T8), D5 (IA; falta escolher o modelo).

## Como rodar do zero
```bash
docker compose up -d db
uv sync --all-extras
# Banco vazio: enquanto a dependencia circular existir (ver Dividas), alternar:
uv run python -m vergov.banco.migrar      # aplica 001-006 e para na 007
cd transformacao && DBT_PROFILES_DIR=. uv run dbt seed
DBT_PROFILES_DIR=. uv run dbt run --select +fato_despesa_funcao +fato_despesa_pessoal +indicador_pessoal_rcl +indicador_execucao_funcao +alertas_fiscais +dim_municipio
cd .. && uv run python -m vergov.banco.migrar   # aplica 007-008 e para na 009
cd transformacao && DBT_PROFILES_DIR=. uv run dbt run --select +fato_orcamento_secretaria +fato_eventos +dim_patrimonio +fato_editais +fato_visitacao +fato_contratos +fato_pessoal +alertas_secretaria
cd .. && uv run python -m vergov.banco.migrar   # aplica 009-012
# Dados: coleta -> leitor -> validador
uv run python -m vergov.leitor.leitor
uv run python -m vergov.validador.validador
cd transformacao && DBT_PROFILES_DIR=. uv run dbt build
# dbt build derruba as views sec_*: reaplicar a 009 (psql) antes de usar o painel
cd .. && uv run --extra dev pytest -v
uv run streamlit run vergov/painel/app.py
```

## Login de teste
- Email: cultura@tiradentes.gov.br
- Senha: teste123
