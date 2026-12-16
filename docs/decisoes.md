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

**Decisao:** Aprovada em 15/12/2026 (ver decisao 020).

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

---

## 012 — Views das secretarias saem das migracoes (2026-12-15)

**Decisao:** As views `sec_*` ficam em `vergov/banco/views/<schema>.sql` e sao recriadas depois de cada `dbt build` (`vergov.banco.views`, chamado por `vergov.processador.atualizar_camadas` e por `task preparar`). Schemas, papeis e permissoes continuam nas migracoes. As migracoes 007, 009, 010 e 011 deixaram de criar views (a 009 virou `SELECT 1`). As 3 views antigas que liam a `tratada` direto foram renomeadas para `*_legado` (migracao 013, sem DROP) e perderam o acesso da secretaria.

**Por que:** as views leem tabelas que o dbt cria. Num banco novo a migracao 007 falhava (dependencia circular) e, a cada `dbt build`, o dbt troca a tabela e as views caiam junto (decisao 005). Agora `uv run task preparar` monta um banco do zero num comando (conferido em 15/12 num banco `vergov_zero`).

---

## 013 — Envio: status 'lido', repetidos e carga sem apagar (2026-12-15)

**Decisoes:**
1. **Novo status `lido`.** O leitor termina em `lido`; o validador da o status final (`aprovado`, `aprovado_com_avisos`, `com_problema`). Antes o leitor marcava `aprovado` e o validador nunca mudava o status: rodar o validador duas vezes duplicava todas as linhas na `tratada` (bug).
2. **Reenvio identico (mesmo hash) vai para `bruta.envios_repetidos`** e nada e reprocessado (padrao T2).
3. **Arquivo corrigido substitui o periodo sem apagar nada.** O validador sempre acrescenta; o staging do dbt usa so o envio mais recente de cada particao (macro `com_envio`): exercicio (orcamento), ano do evento (eventos), ano x mes (visitacao, BOH), dia (CAT), municipio inteiro (patrimonio, contratos, pessoal, editais), bimestre/quadrimestre (RREO/RGF). O modo `upsert` (Robin Hood) atualiza a linha da mesma chave.
4. **Um unico caminho:** `vergov/ingestao` registra (hash + original em `armazenamento/originais/`, fora do git), `vergov/processador` le, valida e concilia. Upload do painel e coletores usam o mesmo codigo (regra 1). O coletor do Robin Hood deixou de gravar direto na `tratada`.
5. **Dados da secretaria ganham municipio** pelo envio (`bruta.envios.cod_ibge`), com `operacao.secretarias` como reserva para envios antigos.

**Por que:** regra 1 (nada entra por fora do processador), regra 3 (origem em cada linha) e regra 9 (nada de DELETE para trocar um periodo).

---

## 014 — Consultas com o papel da secretaria e auditadas (2026-12-15)

**Decisao:** `vergov/consultas` faz `SET ROLE sec_<secretaria>_ro` em toda consulta e grava cada chamada em `auditoria.consultas`. O historico de envios e as rejeicoes passam por views da secretaria (`v_envios`, `v_rejeicoes`). O catalogo ISO 37120 e publico: o papel da secretaria pode le-lo. O municipio de cada secretaria vem de `operacao.secretarias`, nao de `cod_ibge` escrito nas views.

**Por que:** antes o painel lia com o usuario dono do banco; o isolamento da regra 5 existia, mas nao era usado. Teste: `tests/test_consultas_isolamento.py` (o papel nao le `bruta`, `tratada`, `pronta`, `operacao` nem `auditoria`).

---

## 015 — Comparacao regional usa dado publico de outros municipios (2026-12-15)

**Decisao:** Views `v_comparativo_*` do schema da secretaria mostram dado **publico** de outros municipios (ICMS da FJP, pontuacao do IEPHA, gasto do SICONFI, Cadastur). Dado enviado pela secretaria nunca aparece para outro municipio. Vizinhos da demo (Campo das Vertentes): Sao Joao del-Rei, Santa Cruz de Minas, Prados, Coronel Xavier Chaves, Resende Costa e Ritapolis.

**Por que:** a demo (secao 9, aba Dinheiro) compara Tiradentes com os vizinhos. Isolamento (regra 5) vale para dado da secretaria; dado publico pode ser comparado. Sem ranking de "melhor" ou "pior" (demo, secao 11).

---

## 016 — Robin Hood: todos os criterios entram; area filtrada no dbt (2026-12-15)

**Decisao:** A regra `fjp_robin_hood_valores_mes` (versao 2) carrega os 18 criterios de transferencia do mes, com o indice do mesmo criterio (juntado pelo nome). A area de turismo (Turismo, Patrimonio Cultural, Esportes) e a variavel `criterios_area_turismo` do `dbt_project.yml`. O municipio vem do nome do arquivo gravado pelo coletor e e conferido com o `ibge6` do dado. Criterio sem indice proprio (partes de Meio Ambiente) fica com indice vazio, nunca zero.

**Por que:** a API nao traz linha de total: o ICMS total do municipio (base do TUR02) e a soma dos criterios. Os valores de referencia da demo (secao 4.1) viraram o teste dbt `assert_repasse_icms_valores_referencia`.
---

## 017 — Kit antigo vira simulado rotulado (2026-12-15)

**Decisao:** Os 7 CSVs de `dados_teste/uploads/` (sem prefixo `SIM_`) foram convertidos por `scripts/anonimizar_kit_antigo.py` em `dados_teste/tiradentes/SIM_TIR_*.csv`: fornecedores viram "Fornecedor Simulado NN Ltda" com CNPJ ficticio (raiz 99.9xx.xxx, digitos validos) e atrativos viram nomes genericos ("Museu A", "Igreja B"). Eventos publicos mantem o nome real. Os originais sairam do repositorio (ficam no historico do git).

**Por que:** regra 10 e demo (secao 0, regra 2): nada de nome real de pousada ou empresa ligado a numero simulado. Escolha do fundador: manter e renomear.

---

## 018 — Municipios de MG completos e casamento por nome (2026-12-15)

**Decisoes:**
1. O seed `municipios_mg.csv` tem os **853 municipios de MG**, gerado por `scripts/gerar_seed_municipios_mg.py` a partir da API de localidades do IBGE (nome oficial e microrregiao) e do Censo 2022 (SIDRA, tabela 4709). Tiradentes: 7.744 habitantes. Antes eram 36 municipios com populacao estimada.
2. Fontes que trazem so o **nome** do municipio (IEPHA, Cadastur) casam com o seed pela macro dbt `chave_nome` (sem acento, minusculo, so letras e numeros). O CAGED usa codigo de 6 digitos: casa pelos 6 primeiros do codigo IBGE.

**Por que:** a regra 2 proibe tabela de municipio no codigo; o seed e dado de referencia publico, refeito por script.

---

## 019 — BOH: significado das colunas e fim de semana (2026-12-15)

**Decisoes:**
1. `uh_disponiveis` = UHs (quartos) da pousada; `uh_ocupadas_uteis` e `uh_ocupadas_fds` = media de UHs ocupadas por dia util e por dia de fim de semana.
2. **Dia util = segunda a quinta; fim de semana = sexta a domingo** (Tiradentes e destino de fim de semana).
3. Ocupacao do mes = (UHs uteis x dias uteis + UHs fds x dias fds) / (UHs x dias do mes).
4. UHs ocupadas acima das disponiveis: a linha vai para `rejeicoes` (T1). Fim de semana vazio: a linha entra, a ocupacao daquela pousada usa so os dias uteis e vira aviso de qualidade (T8).
5. O mes vem do nome do arquivo (`..._boh_2026-08.xlsx`); a tabela ganhou `ano` e `mes` (migracao 013).

**Por que:** o modelo de BOH do Observatorio MG nao foi baixado nesta etapa; as colunas seguem a demo (secao 5).

---

## 020 — Novo CAGED: recorte por municipio e atividades do turismo (2026-12-15)

**Decisao:** Fecha a decisao 008. O coletor baixa o `CAGEDMOV<AAAAMM>.7z` (py7zr) para `armazenamento/cache/caged/`, guarda so as linhas de Tiradentes e dos 6 vizinhos e registra esse recorte como envio, com o nome e o SHA-256 do arquivo nacional em colunas. Quais atividades sao "turismo" fica no seed `cnae_turismo.csv` (Atividades Caracteristicas do Turismo por classe CNAE): o recorte guarda todas as atividades. Saldo de 12 meses = TUR13.

**Por que:** o arquivo nacional (~48 MB por mes) nao cabe como envio; o hash do nacional preserva a evidencia (regra 3).

---

## 021 — Alertas da area: limites no dbt, texto no YAML (2026-12-15)

**Decisao:** O modelo `pronta.alertas_turismo` calcula os 7 alertas da demo (R1 queda de repasse, R2 criterio zerado, prazo, arquivo nao enviado, ocupacao fora do normal, custo de evento, qualidade do dado) com os limites nas vars `alerta_*` do `dbt_project.yml` e entrega os numeros em `parametros`. O texto de 5 partes (o que, quanto, onde, quem age, proximo passo) fica em `config/alertas_turismo.yaml` e e montado por `vergov/consultas/alertas_texto.py` (painel e boletim usam o mesmo). A data de "hoje" e a macro `data_referencia()` (var, padrao `current_date`): os testes T1-T8 fixam 15/12/2026.

**Por que:** antes os alertas R1/R2 estavam em Python com 25% e os orgaos escritos no codigo. O CLAUDE.md pede limite no `dbt_project.yml`; a demo pede regra em `config/alertas_turismo.yaml`: cada um ficou com uma parte, sem repeticao.

---

## 022 — Prazos de conformidade com fonte (2026-12-15)

**Decisao:** `dados_manuais/tiradentes/prazos_conformidade.csv` (regra `manual_prazos_conformidade`), carregado pelo pipeline como qualquer envio. Conferidos em 15/12/2026:
- ICMS Patrimonio Cultural, exercicio 2028: envio da documentacao pelo FTP do IEPHA ate **16/01/2027** (comunicado 01/2026 retificado).
- ICMS Turismo, ano-referencia 2026: envio da documentacao a Secult-MG ate **01/02/2027** (Agencia Minas; Resolucao Secult 44/2021, art. 11).
- Pontuacao provisoria do IEPHA e indice provisorio do ICMS Turismo: **a confirmar** (sem data publicada).
Prazos de prestacao de contas de editais vem da planilha de editais (kit simulado).

**Por que:** a demo pede a fonte de cada data e proibe inventar prazo.
---

## 023 — ISO 37120 da secretaria de turismo e cultura (2026-12-16)

**Decisao:** A pagina "Certificacao ISO" mostra so os indicadores da ISO 37120:2018 (norma vigente em 2026; no Brasil, ABNT NBR ISO 37120:2021; a 3a edicao, ISO/DIS 37120, ainda e rascunho) que dependem da secretaria: 17.1, 17.2 e 17.3 (Esporte e cultura), 14.1 e 14.2 (Recreacao) e 5.7 (estadias de visitantes, em Economia). A aba "ISO 37120" saiu da pagina Turismo. Os indicadores das outras secretarias nao aparecem.
- Catalogo: migracao 015 acrescenta os 6 com a numeracao de 2018; os 18 antigos (migracao 004) nao mudam.
- Valores: modelo dbt `pronta.indicador_iso_cultura_turismo` (municipio x indicador x ano), view `v_indicador_iso`.
- **17.2** = empenhado nas funcoes 13 e 27 / empenhado em todas as funcoes (SICONFI DCA Anexo I-E). Dado real. E uma aproximacao: a norma fala em orcamento de "instalacoes" culturais e esportivas.
- **17.3** = eventos dos tipos festival, feira e religioso / populacao x 100 mil. Esportivo fica fora (nao e evento cultural). Simulado.
- **5.7** = hospedes estimados no ano (TUR09) / populacao x 100 mil. Calculado sobre o BOH simulado. Ano com menos de 12 meses e marcado incompleto.
- **17.1** = museus da lista de atrativos / populacao x 100 mil, **parcial** (faltam outras instituicoes culturais e as instalacoes esportivas). Conta museus por nome, porque o kit repete o mesmo museu com codigos diferentes.
- **14.1 e 14.2**: sem dado, aparecem "a completar".
- Populacao: `dim_municipio.populacao` (IBGE), a mesma para todos os anos da serie.
- Ano incompleto: no 17.1 e no 17.3, o ano da `data_referencia()` (hoje) conta como incompleto; no 5.7, ano com menos de 12 meses de BOH. O grafico mostra esses anos em cinza e o cartao usa o ultimo ano completo.
- Funcoes e tipos nas vars `iso_*` do `dbt_project.yml`; textos de "ja feito" e "como completar" em `config/iso_cultura_turismo.yaml`, validado pelo contrato `vergov/contratos/recomendacao_iso.py`.
- A norma nao tem meta nem nota: a pagina mostra valor, fonte e serie, sem "bom" ou "ruim".

**Por que:** o fundador pediu que a secretaria veja a sua parte na certificacao da prefeitura, so com indicadores que fazem sentido para ela e com os dados que ela ja tem. Numeracao e tipo (essencial/apoio) foram conferidos nas previas publicas da norma; o metodo detalhado esta no texto pago e deve ser conferido antes de uma auditoria.
