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

---

## 006 — SICONFI DCA traz a Prefeitura de Tiradentes, nao o consorcio (2026-12-15)

**Decisao:** Para o gasto da area (TUR05), usar o **DCA Anexo I-E** (despesa por funcao/subfuncao, anual), e nao o RREO.

**Por que:** Conferido em 15/12/2026: `/dca?an_exercicio=2024&no_anexo=DCA-Anexo I-E&id_ente=3168804` retorna 222 linhas da instituicao "Prefeitura Municipal de Tiradentes - MG" (2025: 246 linhas). A decisao 004 vale so para o RREO e o RGF; o DCA tem o orcamento completo do municipio.

**Valores de referencia (Despesas Empenhadas, R$):**
| Conta | 2024 | 2025 |
|---|---|---|
| 13 - Cultura | 2.465.878,87 | 2.921.869,85 |
| 23.695 - Turismo | 69.724,37 | 244.895,79 |
| 27 - Desporto e Lazer | 730.804,35 | 421.454,17 |

Colunas disponiveis: Empenhadas, Liquidadas, Pagas, Restos a Pagar Processados e Nao Processados. Atraso: anual (o exercicio fecha no ano seguinte).

---

## 007 — Cadastur: fonte CKAN conferida (2026-12-15)

**Decisao:** Coletar do CKAN `https://dados.turismo.gov.br/api/3` os conjuntos de **pessoa juridica** (meios de hospedagem, agencias, restaurantes, organizadores de eventos etc.). **Nao coletar guias de turismo** (`...guia-turismo_2`, arquivos `cadasturpf`): sao pessoas fisicas.

**Por que:** 15 conjuntos, atualizados em 03/12/2026; o recurso mais recente de cada um e trimestral (ex.: "Terceiro Trimestre 2026", formato XLSX; os anos antigos sao CSV Latin-1). Ha coluna `Municipio` + `UF` (nome, sem codigo IBGE): o leitor precisa casar nome+UF com `dim_municipio`. O arquivo de meios de hospedagem traz `Unidade Habitacionais` e `Leitos`, o que alimenta o TUR09 (hospedes estimados). Tiradentes/MG tem 92 meios de hospedagem no 3o tri/2026.

**Cuidados:** o arquivo tem telefone e e-mail comercial; a regra YAML so le atividade, CNPJ, municipio, UF, situacao, tipo, UHs e leitos. O fato guarda so contagens por atividade.

---

## 008 — Novo CAGED: FTP acessivel, mas arquivo grande (2026-12-15)

**Decisao:** Pendente de ok do fundador (ver plano da D2 no handoff).

**Por que:** O FTP `ftp://ftp.mtps.gov.br/pdet/microdados/NOVO CAGED/` respondeu desta rede em 15/12/2026. Mes mais recente: 202610. Cada mes tem `CAGEDMOV` (~48 MB em .7z, Brasil inteiro), `CAGEDFOR` e `CAGEDEXC` (fora do prazo e exclusoes). Abrir .7z exige dependencia nova (`py7zr`), e o arquivo inteiro passa pelo coletor para guardar so as linhas de Tiradentes e vizinhos.

---

## 009 — IEPHA: PDF da pontuacao definitiva 2027 localizado (2026-12-15)

**Decisao:** Usar o PDF `https://www.mg.gov.br/system/files/media/iepha/documento_detalhado/2026/pontuacao_definitiva_exercicio_2027.pdf` (33 paginas, PDF com texto, tabela em paisagem).

**Por que:** E a fonte oficial da pontuacao. Existe uma segunda versao com "28_08_2027" no nome (data futura, provavel erro de nomeacao): usar a sem sufixo ate confirmar. O mapeamento das colunas e a conferencia de Tiradentes 32,00 e SJDR 34,70 ficam para quando o leitor de PDF (pdfplumber) rodar no ambiente do projeto.

---

## 010 — SICONFI DCA: como o dado e lido e carregado (2026-12-15)

**Decisoes:**
1. **Codigo da funcao vem do texto da conta.** No DCA Anexo I-E o campo `cod_conta` vale sempre `TotalDespesas`. O contrato `DespesaFuncaoAnual` extrai os codigos: `"13 - Cultura"` → funcao 13; `"23.695 - Turismo"` → funcao 23, subfuncao 695; `"FU24 - Demais Subfuncoes"` → funcao 24, subfuncao `demais`. Conta fora desses padroes vai para `rejeicoes`.
2. **Linha de total e ignorada** (`Despesas Exceto Intraorcamentarias`), mas serve de conciliacao: por coluna, a soma das linhas de funcao bate com ela ao centavo (conferido em 2024 e 2025 para Tiradentes).
3. **Valor vazio e erro, nao zero.** Diferente do RREO, uma linha do DCA sem valor e rejeitada.
4. **Tabela propria** `tratada.despesa_funcao_anual` (migracao 012): a `tratada.despesa_funcao` exige bimestre e o DCA e anual.
5. **Reenvio nao duplica:** um DCA igual tem o mesmo hash e o coletor ignora. Um DCA retificado vira outro envio; `stg_despesa_funcao_anual` usa so o envio mais recente de cada municipio x exercicio.
6. **Amostras publicas para teste ficam em `dados_teste/amostras_publicas/`**, porque `dados_teste/publico/` esta no `.gitignore` (originais baixados pelos coletores). So entram amostras sem dado pessoal; a primeira e a resposta do DCA 2025 de Tiradentes (totais de orcamento).

**Por que:** manter a origem de cada numero (Regra 3) e permitir conciliar o arquivo com o banco (PRD secao 7).

---

## 011 — Regra sem criterio de assinatura nao reconhece arquivo (2026-12-15)

**Decisao:** `identificar_regra` pula regras sem `campos_obrigatorios` e sem `campo_identificador`.

**Por que:** a regra `fjp_robin_hood_valores_mes` descreve a assinatura com `estrutura`, que o leitor nao entende. Sem nenhum criterio, ela casava com qualquer arquivo, e por ordem alfabetica ganhava das regras do SICONFI e era a escolhida para CSVs nao reconhecidos no upload. Nao afetou dados ate hoje porque o coletor do Robin Hood grava direto na `tratada` sem passar pelo leitor (divida com a Regra 1). Teste: `test_regra_sem_criterio_nao_reconhece_nada`.
