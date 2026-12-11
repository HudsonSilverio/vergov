# Handoff — estado atual do projeto

Ultima atualizacao: 2026-12-11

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

## Numeros atuais
- 88 testes pytest passando (incluindo regressao de upload/reprocessamento, contratos e consultas da secretaria)
- 179 testes dbt passando (27 modelos, 3 seeds, 149 data tests)
- 9 migracoes SQL aplicadas
- 9 regras YAML (2 SICONFI + 7 manual)
- 9 contratos Pydantic

## Proximo passo
- Implementar a IA de verdade: `uv sync --extra ia`, preencher os metodos do Assistente com PydanticAI
- Enviar os arquivos restantes de Tiradentes e validar os graficos Plotly no Dashboard
- Expandir catalogo ISO com indicadores de cultura/turismo, mapear fontes

## Como rodar do zero
```bash
docker compose up -d db
uv sync --all-extras
uv run python -m vergov.banco.migrar
cd transformacao && DBT_PROFILES_DIR=. uv run dbt build
cd .. && uv run --extra dev pytest -v
uv run streamlit run vergov/painel/app.py
```

## Login de teste
- Email: cultura@tiradentes.gov.br
- Senha: teste123
