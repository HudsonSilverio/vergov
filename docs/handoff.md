# Handoff — estado atual do projeto

Ultima atualizacao: 2026-12-16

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
- [x] **ISO 37120 da secretaria** (16/12, decisao 023): pagina "Certificacao ISO" so com os 6 indicadores da ISO 37120:2018 da secretaria (17.1 parcial, 17.2 real, 17.3 simulado, 5.7 calculado, 14.1 e 14.2 a completar), grafico por ano e "como completar" (`config/iso_cultura_turismo.yaml`). Migracao 015, modelo `indicador_iso_cultura_turismo`, view `v_indicador_iso`, consulta `iso_valores()`. Aba ISO saiu da pagina Turismo (agora 6 abas).
- [ ] **D5** Assistente IA (fora do escopo por enquanto: falta escolher o modelo).

## Numeros atuais (16/12, maquina do trabalho DESKTOP-OIHC87J)
- dbt build: 295/295 (30 modelos de tabela + views + 4 seeds + testes).
- pytest: 252 passaram, 0 falharam, 0 pulados.
  - Na maquina de casa (15/12) T5, T6 e `test_views_legadas_sem_acesso` falharam; aqui passaram em 16/12. Suspeita: diferenca do banco de casa (criado do zero), nao a data. Nao confirmado.
- 15 migracoes SQL, 17 regras YAML, 17 contratos Pydantic de dados + 1 contrato de textos (ISO).

## Deploy remoto (Neon + Streamlit Cloud)
- Neon atualizado em 16/12: migracoes 001-015 aplicadas, dbt 295/295, views recriadas; pagina ISO conferida contra o Neon (6 indicadores, mesmos valores do local).
- Kit SIM_ (41 arquivos) carregado e processado no Neon.
- Envios no Neon (16/12): 374 aprovados, 2 aprovados com avisos, 3 com problema, 1 parado em `processando`. Os ~240 pendentes de antes ja foram processados.
- App: https://vergov.streamlit.app (Streamlit Community Cloud, branch `trabalho`, `vergov/painel/app.py`). Deploy do codigo e automatico a cada push no `trabalho`; o banco Neon NAO: depois de migracao ou mudanca no dbt, rodar `task preparar` com as variaveis do `.env.neon` (linha `NEON_URL=`, nunca commitada).
- Streamlit Cloud funcional: login ok, SET ROLE ok. Tela de login conferida em 16/12; a pagina ISO depois do login ainda nao foi vista no app remoto.
- `.env.neon` existe na maquina do trabalho (nao na de casa, salvo se copiado).

## Dividas conhecidas
- Views `*_legado` (3) continuam no schema `sec_cultura_turismo`, sem acesso. Apagar so com ok do fundador (regra 9).
- Banco de teste `vergov_zero` (criado para conferir o banco do zero) continua no Postgres local. Apagar so com ok.
- `docs/layout-plataforma-streamlit.md` citado no roteiro da demo nao existe: o painel segue `estilo.py` e a anatomia de 5 partes.
- T5 e T6 falharam na maquina de casa e passam na do trabalho: comparar os bancos.
- Catalogo ISO: os 18 indicadores antigos (migracao 004) seguem com numeracao misturada de 2014 (ex.: "14.1 Seguranca" e "14.1 Recreacao" convivem). So afeta as outras secretarias.
- ISO: metodo de cada indicador conferido so nas previas publicas da norma; conferir no texto (ABNT NBR ISO 37120:2021) antes de auditoria. Upload de lista de equipamentos e de areas de recreacao (17.1, 14.1, 14.2) ainda nao tem regra nem contrato.
- `docs/demo-turismo-tiradentes.md` ainda fala em 7 abas com ISO dentro de Turismo (substituido pela decisao 023).
- Neon: 3 envios `com_problema` e 1 parado em `processando` (ver antes de mostrar a investidor).
- Mensagem "Nenhum indicador ISO ligado a esta secretaria" confunde quando o banco esta sem a migracao 015: trocar por aviso de banco desatualizado.
- Painel novo (paginas Turismo, Indicadores, Certificacao ISO, boletim PDF) **ainda nao foi aberto no navegador**: lint e renderizacao sem erro no AppTest do Streamlit conferidos.
- D5 (IA) fora do escopo por enquanto.

## Proximo passo (preparar a visita remota do investidor)
1. Entrar em https://vergov.streamlit.app e revisar a pagina Certificacao ISO, as 6 abas de Turismo, a pagina de indicadores e o boletim PDF.
2. No Streamlit Cloud, em Share: deixar o app publico ou convidar o e-mail do investidor; abrir o link antes da reuniao (o app dorme sem visitas).
3. Conferir no Neon os 3 envios `com_problema` e o parado em `processando`.
4. Na maquina de casa: `/iniciar` (aplica a migracao 015 no banco local) e investigar T5 e T6 comparando com o banco do trabalho.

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
