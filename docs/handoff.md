# Handoff — estado atual do projeto

Ultima atualizacao: 2026-12-09

## O que ja esta pronto

### Fase 0 — Preparacao do Ambiente
- Python 3.13, uv, Docker, Git instalados e verificados

### Fase 1 — Fundacao (em andamento)
- [x] pyproject.toml com dependencias + taskipy
- [x] compose.yaml com Postgres 18 (volume em /var/lib/postgresql)
- [x] .env.example + .gitignore
- [x] Sistema de migracoes SQL numeradas (vergov/banco/migrar.py)
- [x] Migracao 001: esquemas bruta, tratada, pronta, operacao
- [x] Migracao 002: tabelas bruta.envios e bruta.linhas_extraidas
- [x] Migracao 003: tratada.rejeicoes + esquema auditoria (perguntas, acessos, consultas)
- [x] Projeto dbt conectado com macro de esquema
- [x] Seed municipios_mg.csv + modelo dim_municipio + 6 testes dbt
- [x] 10 testes pytest passando (esquemas, tabelas, migracoes, dbt)
- [x] Docs: decisoes.md, indicadores.md, glossario.md, handoff.md

## Proximo passo
- Passo 1.7: dim_tempo + dim_orgao (dimensoes restantes da Fatia 0)

## Como rodar do zero
```bash
docker compose up -d db
uv sync --all-extras
uv run python -m vergov.banco.migrar
cd transformacao && DBT_PROFILES_DIR=. uv run dbt build
cd .. && uv run pytest -v
```
