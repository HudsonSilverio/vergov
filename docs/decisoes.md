# Decisoes do projeto

Cada decisao registra o que foi decidido, quando e por que.

## 003 — API SICONFI: estrutura confirmada (2026-12-09)

**Decisao:** Usar a API REST do SICONFI como fonte principal de dados publicos.

**Base URL:** `https://apidatalake.tesouro.gov.br/ords/siconfi/tt/`

**Endpoints confirmados para o MVP:**
- `/rreo` — Execucao orcamentaria (bimestral). Anexo 02 = despesa por funcao.
- `/rgf` — Gestao fiscal (quadrimestral). Anexo 01 = despesa com pessoal/RCL.
- `/dca` — Balanco anual.
- `/entes` — Cadastro de municipios.

**Formato:** JSON com campos: exercicio, periodo, cod_ibge, conta, coluna, valor.
Valores monetarios em decimal (ex: 458015994.48). Sem autenticacao necessaria.

**Dados de SJDR confirmados:** RREO 2024 bimestre 6 retorna 201 linhas.
RGF 2024 quadrimestre 3 retorna 184 linhas. Despesa pessoal/RCL = 36,31%.

---

## 001 — Volume do Postgres 18 no Docker (2026-12-09)

**Decisao:** Montar o volume em `/var/lib/postgresql` (nao `/var/lib/postgresql/data`).

**Por que:** O Postgres 18 mudou o layout de armazenamento para suportar `pg_upgrade --link` entre versoes. O caminho antigo causa erro no container.

## 003 — API SICONFI: estrutura confirmada (2026-12-09)

**Decisao:** Usar a API REST do SICONFI como fonte principal de dados publicos.

**Base URL:** `https://apidatalake.tesouro.gov.br/ords/siconfi/tt/`

**Endpoints confirmados para o MVP:**
- `/rreo` — Execucao orcamentaria (bimestral). Anexo 02 = despesa por funcao.
- `/rgf` — Gestao fiscal (quadrimestral). Anexo 01 = despesa com pessoal/RCL.
- `/dca` — Balanco anual.
- `/entes` — Cadastro de municipios.

**Formato:** JSON com campos: exercicio, periodo, cod_ibge, conta, coluna, valor.
Valores monetarios em decimal (ex: 458015994.48). Sem autenticacao necessaria.

**Dados de SJDR confirmados:** RREO 2024 bimestre 6 retorna 201 linhas.
RGF 2024 quadrimestre 3 retorna 184 linhas. Despesa pessoal/RCL = 36,31%.

---

## 002 — Auditoria no mesmo banco por enquanto (2026-12-09)

**Decisao:** O esquema `auditoria` fica dentro do banco `vergov`, nao em um banco separado.

**Por que:** Na Fatia 0 nao temos multiplos bancos. Quando chegar a Fatia 3 (login e isolamento), podemos mover para banco separado. Por enquanto, o esquema proprio ja garante separacao logica.

## 003 — API SICONFI: estrutura confirmada (2026-12-09)

**Decisao:** Usar a API REST do SICONFI como fonte principal de dados publicos.

**Base URL:** `https://apidatalake.tesouro.gov.br/ords/siconfi/tt/`

**Endpoints confirmados para o MVP:**
- `/rreo` — Execucao orcamentaria (bimestral). Anexo 02 = despesa por funcao.
- `/rgf` — Gestao fiscal (quadrimestral). Anexo 01 = despesa com pessoal/RCL.
- `/dca` — Balanco anual.
- `/entes` — Cadastro de municipios.

**Formato:** JSON com campos: exercicio, periodo, cod_ibge, conta, coluna, valor.
Valores monetarios em decimal (ex: 458015994.48). Sem autenticacao necessaria.

**Dados de SJDR confirmados:** RREO 2024 bimestre 6 retorna 201 linhas.
RGF 2024 quadrimestre 3 retorna 184 linhas. Despesa pessoal/RCL = 36,31%.

---
