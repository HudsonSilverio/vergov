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

### Correcao da base (15/12, decisoes 012-014)
- [x] Banco do zero num comando: `uv run task preparar` (migracoes -> dbt build -> views). Views `sec_*` sairam das migracoes e ficam em `vergov/banco/views/` (recriadas depois de cada dbt build). Conferido num banco novo (`vergov_zero`).
- [x] Pipeline unico (regra 1): `vergov/ingestao` (hash + original em `armazenamento/`, fora do git) -> `vergov/processador` (leitor -> validador -> conciliacao, fila com `FOR UPDATE SKIP LOCKED`) -> dbt + views. Upload e coletores usam o mesmo codigo.
- [x] Bug: validador duplicava as linhas ao rodar de novo (novo status `lido`). Bug: envio ficava parado em `lido` se o validador caisse.
- [x] Arquivo corrigido substitui o periodo sem apagar nada (staging usa o envio mais recente, macro `com_envio`); reenvio identico vai para `bruta.envios_repetidos` (T2).
- [x] Regra 3: marts com `envio_id`/`linha_id`; dados da secretaria com municipio (`bruta.envios.cod_ibge` + `operacao.secretarias`).
- [x] Regra 5 e 8: consultas com `SET ROLE sec_cultura_turismo_ro` e registro em `auditoria.consultas`.
- [x] Leitor: cabecalho na linha N, aba, JSON aninhado, campos do nome do arquivo, filtro de linhas, so colunas mapeadas (LGPD), PDF com texto. Documentado em `regras/LEIA-ME.md`.
- [x] Conversores: "1.234" = 1234, "R$ 1.234,56", datas em 10 formatos (T7).
- [x] Kit antigo anonimizado (decisao 017); pre-commit instalado; `uv.lock` no git; 6 testes quebrados corrigidos.

### Demo Tiradentes (docs/demo-turismo-tiradentes.md, etapas D0-D5)
- [x] **D0** base corrigida (acima).
- [x] **D1** Robin Hood pelo pipeline (regra v2, todos os 18 criterios, decisao 016), `fato_repasse_icms`, teste dbt com os valores de referencia da secao 4.1, Tiradentes + 6 vizinhos, 2023-2026.
- [x] **D2** IEPHA (PDF, 853 municipios; Tiradentes 32,00 e SJDR 34,70 conferem), Cadastur (14 conjuntos PJ, so MG, sem contato), SICONFI DCA (TUR05, funcoes 13/27 + 23.695) para os 7 municipios, Novo CAGED (12 meses, recorte por municipio, ACT no seed `cnae_turismo`). Seed com os 853 municipios de MG (Censo 2022). Decisoes 018 e 020.
- [x] **D3** `scripts/gerar_kit_turismo.py` (semente fixa, identico byte a byte): BOH x 24 meses + corrigido, CAT diario, visitacao com aba Total, eventos, editais. T1-T8 em `tests/test_padroes_turismo.py`. Decisao 019.
- [x] **D4** Pagina "Turismo" com as 7 abas, pagina padrao de indicador (exportar planilha e PDF), alertas de 5 partes (`pronta.alertas_turismo` + `config/alertas_turismo.yaml`, decisao 021), comparacao regional, boletim mensal em PDF (fpdf2 + matplotlib), selo "Dado simulado", prazos com fonte (decisao 022). Dashboard antigo virou "Gestao interna".
- [ ] **D5** Assistente IA (fora do escopo por enquanto: falta escolher o modelo).

## Numeros atuais (15/12, maquina do trabalho)
- dbt build: 283/283 (29 modelos de tabela + views + 4 seeds + testes), banco local com todas as fontes da demo.
- pytest (ultima rodada completa): 231 passaram, 1 falhou (`test_zero_rejeicoes`). A falha revelou um bug real
  (CNAE com zero a esquerda rejeitado no CAGED); bug e teste foram corrigidos, mas a rodada completa depois da
  correcao **nao foi conferida** (o reprocessamento do CAGED estava rodando quando a sessao parou).
- 14 migracoes SQL, 17 regras YAML, 17 contratos Pydantic.

## Dividas conhecidas
- Views `*_legado` (3) continuam no schema `sec_cultura_turismo`, sem acesso. Apagar so com ok do fundador (regra 9).
- Banco de teste `vergov_zero` (criado para conferir o banco do zero) continua no Postgres local. Apagar so com ok.
- `docs/layout-plataforma-streamlit.md` citado no roteiro da demo nao existe: o painel segue `estilo.py` e a anatomia de 5 partes.
- Neon / Streamlit Cloud nao recebeu as migracoes 013-014 nem os dados novos (falta `.env.neon` nesta maquina).
- Painel novo (paginas Turismo e Indicadores, boletim PDF) **ainda nao foi aberto no navegador**: so importacao e lint conferidos.
- D5 (IA) fora do escopo por enquanto.

## Proximo passo (em casa)
1. `/iniciar` (vai aplicar as migracoes 013 e 014 e rodar `task preparar`). Banco de casa tem dados antigos: conferir.
2. Carregar a demo: `uv run task demo` (1o download do CAGED leva ~15 min) e rodar `uv run pytest`.
3. Abrir o painel (`uv run task painel`) e revisar as 7 abas, a pagina de indicadores e o boletim PDF.
4. Conferir a coluna `regra_id` em `tratada.rejeicoes` do banco de casa (a migracao 013 cria se faltar).

## Como rodar do zero
```bash
docker compose up -d db
uv sync --all-extras
uv run --extra dev pre-commit install
uv run task preparar     # migracoes + dbt build + views (banco novo ou existente)
uv run task demo         # coleta fontes publicas + kit SIM_ + processa + dbt + views
uv run --extra dev pytest
uv run task painel
```

## Login de teste
- Email: cultura@tiradentes.gov.br
- Senha: teste123
