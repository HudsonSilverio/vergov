# Decisoes do projeto

Cada decisao registra o que foi decidido, quando e por que.

## 001 — Volume do Postgres 18 no Docker (2026-12-09)

**Decisao:** Montar o volume em `/var/lib/postgresql` (nao `/var/lib/postgresql/data`).

**Por que:** O Postgres 18 mudou o layout de armazenamento para suportar `pg_upgrade --link` entre versoes. O caminho antigo causa erro no container.

---

## 002 — Auditoria no mesmo banco por enquanto (2026-12-09)

**Decisao:** O esquema `auditoria` fica dentro do banco `vergov`, nao em um banco separado.

**Por que:** Na Fatia 0 nao temos multiplos bancos. Quando chegar a producao, podemos mover para banco separado. Por enquanto, o esquema proprio ja garante separacao logica.

---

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

## 004 — Tiradentes SICONFI retorna dados de consorcio (2026-12-10)

**Decisao:** Aceitar que os dados SICONFI de Tiradentes (cod_ibge 3168804) sao de consorcio intermunicipal de saude, nao do orcamento completo do municipio.

**Por que:** Municipios pequenos (8 mil hab) frequentemente reportam via consorcio. O RREO retorna apenas 2 funcoes (Saude) e o RGF e do consorcio (nao individual). O indicador pessoal/RCL nao funciona para Tiradentes por esse motivo.

**Impacto:** O valor real para a Secretaria de Cultura vira do upload de planilhas, nao do SICONFI. Os dados do SICONFI servem como complemento.

---

## 005 — Views sec_* invalidam apos dbt build (2026-12-10)

**Decisao:** As views do schema `sec_cultura_turismo` dependem das tabelas Gold (pronta.*). Como o dbt usa `DROP TABLE + CREATE TABLE` na materializacao `table`, as views ficam invalidas apos cada `dbt build`.

**Solucao:** Apos cada `dbt build`, rodar a migracao 007 novamente para recriar as views. Isso sera automatizado no processador.

**Por que nao usar views do dbt:** As views de secretaria tem permissoes (GRANT/REVOKE) que sao responsabilidade das migracoes SQL, nao do dbt (conforme CLAUDE.md: "Esquemas sec_*, papeis e permissoes ficam em migracoes SQL, nao no dbt").
