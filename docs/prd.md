# PRD técnico — VerGov
Versão 1.0 · 09/12/2026 · Documento para construção (Claude Code). Consolida o PRD de negócio (`vergov/prd.md` v2.0), a arquitetura v2.2 e a trilha em fatias v2.0 do projeto "Projeto Startup". Em conflito, vale este documento para decisões técnicas; para negócio, vale o PRD de negócio.

---

## 1. Contexto em 5 linhas
- **O quê:** plataforma que organiza os dados que a prefeitura já tem, calcula indicadores e alertas de risco legal e responde perguntas em português **sempre com a fonte**, sem trocar o sistema de gestão (ERP).
- **Para quem:** prefeituras de até 100 mil habitantes, começando por Minas Gerais.
- **Piloto:** São João del-Rei (SJDR), código IBGE 3162500, 90.225 habitantes (Censo 2022). Secretaria piloto: **Fazenda**.
- **MVP:** módulo Execução e Conformidade + Raio-X gratuito com dados públicos.
- **Restrição:** custo zero até o piloto (open source, Oracle Cloud Always Free).

## 2. Objetivos do MVP
1. Gerar o **Raio-X** de qualquer município de MG só com dados públicos (sem pedir nenhum arquivo).
2. Mostrar ao gestor a **execução do orçamento** e os **indicadores legais** com semáforo: % educação (mínimo 25%), % saúde (mínimo 15%), % pessoal sobre a receita corrente líquida (limites da LRF).
3. **Alertar** antes do descumprimento (tendência e previsão até dezembro).
4. Responder perguntas em português **citando relatório, período e linha de origem**; nunca inventar números; dizer "não sei" quando faltar dado.
5. Receber os arquivos da Fazenda (planilhas, CSV e PDFs de sistema), conferir linha a linha e mostrar os erros a quem enviou.
6. Garantir que cada secretaria veja só os próprios dados.

**Demonstração-alvo (fim da fatia 1):** Raio-X de SJDR → semáforo dos mínimos legais (destaque para Educação) → pergunta à IA "quanto falta para chegar a 25% na Educação?" com fonte → o mesmo Raio-X de outro município trocando só o código IBGE.

## 3. Usuários
| Papel | O que faz no sistema | Quando entra |
|---|---|---|
| Visitante da demonstração | Vê Raio-X, painel e IA com dados públicos, sem login | Fatia 1 |
| Servidor da Fazenda | Envia arquivos, vê status e erros por linha, vê painel e pergunta à IA | Fatias 2 e 3 |
| Servidor de outra secretaria | O mesmo, só com os dados dela | Fatia 3 |
| Equipe VerGov | Cria regras de leitura, acompanha status, testes e coletas | Todas |
| Coordenador ISO | Lê todos os indicadores ISO, aprova revisões | Depois do piloto |
| Gabinete | Vê todas as secretarias | Depois |

## 4. Arquitetura

### 4.1 Componentes
| Componente | Função |
|---|---|
| Postgres | Um banco por prefeitura + banco `publico` (dados públicos de todos os municípios de MG) + banco `auditoria` |
| Coletores públicos (`vergov/publicos/`) | Um por fonte. Baixam o arquivo, registram como envio de origem `publica` |
| Portal (Streamlit) | Painel, Raio-X, chat; depois login e envio de arquivos |
| Processador | Lê a fila de envios e executa: leitor → contrato → carga → `dbt build` → conciliação → status |
| Agendador | Coletas públicas, backup diário, aviso de quem não enviou (fatia 4) |
| Assistente de IA | Filtro (código) → escolha (modelo) → consulta (código) → resposta (modelo) → verificação (código) → registro (código) |

Tudo em docker compose; o mesmo compose roda no computador do fundador e na Oracle.

### 4.2 Camadas do banco de uma prefeitura
| Esquema | Conteúdo | Quem escreve | Quem lê |
|---|---|---|---|
| `bruta` | `envios` (origem, secretaria ou fonte, quem, quando, hash, tipo, regra e versão, status) e `linhas_extraidas` (linha lida + origem) | processador; portal só registra envios | processador |
| `tratada` | tabelas tipadas por tipo de dado, `rejeicoes` (linha, campo, motivo), cadastros e de-para | processador | dbt |
| `pronta` | modelos dbt: fatos, dimensões, indicadores, alertas | dbt | views `sec_*` |
| `sec_<secretaria>` | views de `pronta` filtradas pela secretaria + status dos próprios envios | migração SQL | usuário de banco da secretaria |
| `operacao` | status por etapa, conciliações, resultados dos testes dbt, quem não enviou | processador | equipe |
| `catalogo_iso` | catálogo ISO 37120 (só leitura), já criado na fatia 0 | migração | módulo ISO |
| banco `auditoria` | perguntas, consultas, acessos (inclusive negados) | aplicação (só INSERT) | equipe |
| banco `publico` | arquivos públicos e tabelas por município, para o Raio-X | coletores + processador | Raio-X |

Quando uma prefeitura vira cliente, o processador copia o recorte do município do banco `publico` para a `bruta` dela, com hash e origem.

### 4.3 Caminho de um envio
1. Grava o arquivo original e o envio (status `recebido`).
2. Hash já existe → `repetido`, para.
3. O leitor compara a assinatura do arquivo com as regras. Nenhuma reconhece → `com_problema` ("relatório não reconhecido"). PDF sem texto → `com_problema` ("PDF escaneado: OCR ainda não disponível").
4. Extrai linhas para `bruta.linhas_extraidas` com arquivo, aba/página, linha e versão da regra.
5. Contrato Pydantic: válidas → `tratada`; inválidas → `rejeicoes` com o motivo.
6. Carga pelo modo do tipo: `substituir_periodo` ou `atualizar_por_chave`.
7. `dbt build --select` dos modelos afetados (com testes).
8. Conciliação: total declarado no arquivo = total carregado.
9. Status final: `aprovado`, `aprovado_com_avisos` (rejeições abaixo do limite ou teste dbt de aviso) ou `com_problema`.

### 4.4 Arquivo de regras do leitor (formato inicial, pode evoluir)
```yaml
# regras/publico/siconfi/rreo_anexo_02.yaml  (exemplo ilustrativo; conferir o formato real da fonte)
id: siconfi_rreo_anexo_02
versao: 1
tipo_dado: despesa_por_funcao        # define o contrato Pydantic de destino
assinatura:                          # como reconhecer o arquivo
  formato: json                      # json | csv | xlsx | pdf_texto
  campos_obrigatorios: [exercicio, periodo, cod_ibge, conta, coluna, valor]
mapeamento:                          # coluna de origem -> campo do contrato
  exercicio: an_exercicio
  periodo: nr_periodo
  cod_ibge: cod_ibge
  conta: conta
  coluna: coluna
  valor: valor
conversoes:
  valor: numero_br                   # "1.234,56" -> 1234.56 quando vier como texto
ignorar_linhas:
  - campo: conta
    contem: ["TOTAL"]
carga:
  modo: substituir_periodo
  chave_periodo: [cod_ibge, exercicio, periodo]
conciliacao:
  total: soma(valor)
```
Para planilhas e CSV, a assinatura inclui codificação, separador, linhas de preâmbulo, linha do cabeçalho e colunas esperadas; para PDF com texto, as palavras do cabeçalho do relatório e a área da tabela.

### 4.5 Caminho de uma pergunta à IA
| Etapa | Quem faz | Regra |
|---|---|---|
| Filtro | código | Pedido de CPF/dado pessoal, tentativa de manipulação ou outra secretaria → recusa padrão |
| Escolha | modelo (chamada 1) | Recebe a pergunta e a lista de funções da secretaria; devolve função + parâmetros validados por Pydantic. Função inexistente ou baixa confiança → pede para reformular |
| Consulta | código | Executa a função de `consultas/` com o usuário de banco da secretaria (3 s); o resultado traz a origem |
| Resposta | modelo (chamada 2) | Escreve só com o resultado e cita a origem |
| Verificação | código | Todo número da resposta existe no resultado (tolerância de arredondamento) e há fonte citada; senão mostra a tabela pura e registra a falha |
| Registro | código | Tudo vai para `auditoria` |

Funções iniciais de `consultas/` (fatia 1): `indicador_legal(indicador, exercicio, periodo)`, `execucao_por_funcao(exercicio, periodo)`, `previsao_fim_ano(indicador)`, `alertas_ativos()`, `comparar_municipios(indicador, cod_ibge_lista)`, `fonte_do_dado(indicador, exercicio, periodo)`.

## 5. Modelo de dados (camada pronta, v1)
Baseado na seção 7 do PRD de negócio, ajustado às camadas. Toda tabela de fato tem `envio_id` e `origem` (arquivo, aba/página, linha) para rastrear a fonte.

| Modelo | Colunas principais | Fatia |
|---|---|---|
| `dim_municipio` | cod_ibge, nome, uf, populacao, microrregiao | 0 |
| `dim_orgao` | orgao_id, cod_ibge, nome, sigla, funcao_principal | 0 |
| `dim_tempo` | ano_mes, ano, mes, bimestre, quadrimestre | 0 |
| `fato_orcamento` | cod_ibge, orgao_id, ano_mes ou periodo, funcao, subfuncao, dotacao, empenhado, liquidado, pago, envio_id | 1 (público) e 2 (ERP) |
| `fato_receita` | cod_ibge, periodo, natureza, previsto, arrecadado, envio_id | 1 |
| `fato_indicador_legal` | cod_ibge, exercicio, periodo, indicador (`educacao_25`, `saude_15`, `pessoal_rcl`), valor, limite, status, envio_id | 1 |
| `fato_iegm` | cod_ibge, ano_base, dimensao, nota, faixa, envio_id | 1 (se a fonte permitir) |
| `fato_despesa_empenho`, `fato_contrato`, `fato_abastecimento` | conforme o kit `SIM_` da Fazenda | 2 |
| `alerta` | cod_ibge, regra, indicador, periodo, gravidade, mensagem, envio_id | 1 e 2 |

O dicionário de indicadores (`docs/indicadores.md`) define nome, fórmula, fonte, regra de corte e semáforo; cada indicador é um modelo dbt documentado com o mesmo nome.

## 6. Plano de construção em fatias
Cada fatia termina com algo demonstrável e com testes passando.

### Fatia 0 — Fundação
- Repositório, `pyproject.toml` com uv, `compose.yaml` com Postgres 18, `.env.example`, pre-commit.
- Migrações SQL numeradas com registro do que já foi aplicado; esquemas `bruta`, `tratada`, `pronta`, `operacao`, `catalogo_iso`; bancos `publico` e `auditoria`.
- Tabela `bruta.envios` e a fila (status + `FOR UPDATE SKIP LOCKED`).
- Projeto dbt vazio conectado, com `dim_municipio` e um teste.
- `docs/`: `handoff.md`, `decisoes.md`, `indicadores.md` (primeira versão com os 3 indicadores legais), `glossario.md` (empenho, liquidação, pagamento, dotação, função, RCL, RREO, RGF).
- **Pronto quando:** `docker compose up -d db`, migrações e `dbt build` rodam do zero e `pytest` passa.

### Fatia 1 — Dados públicos → painel, Raio-X e IA (demonstração)
1. **Conferir as fontes** (primeira tarefa, registrar em `docs/decisoes.md`): API do SICONFI (RREO, RGF, DCA: endpoints, parâmetros, paginação, atraso), SICOM/TCE-MG, portal da transparência de SJDR e IEGM. Para cada uma: nível de detalhe, período mais recente, forma de acesso.
2. Coletor do SICONFI (e depois das outras fontes confirmadas), gravando o arquivo e o envio no banco `publico`.
3. Leitor configurável + regras em `regras/publico/`.
4. Contratos e carga dos relatórios fiscais.
5. Modelos dbt: staging → `fato_orcamento`, `fato_receita` → `fato_indicador_legal` e `alerta`.
6. Painel Streamlit sem login (só dado público): semáforo dos 3 indicadores, série histórica, execução por função, alertas.
7. Raio-X de 1 página por código IBGE, com exportação em PDF ou imagem.
8. Assistente com as 6 etapas da seção 4.5.
- **Pronto quando:**
  - o Raio-X de SJDR (3162500) e o de outro município de MG saem trocando só o código IBGE;
  - o % de educação calculado bate com o valor publicado no relatório oficial (conferência manual registrada em `docs/decisoes.md`);
  - a IA responde citando relatório, período e linha; um número que não está no resultado bloqueia a resposta (teste automático);
  - nenhuma pergunta usa mais de 2 chamadas ao modelo (teste automático).

### Fatia 2 — Arquivos da Fazenda
- Envio de arquivo pelo portal (ainda sem login real: secretaria escolhida em configuração de desenvolvimento).
- Regras para o kit `SIM_`: CSV do sistema contábil, planilhas de controle (empenhos, contratos, abastecimento) e PDFs de sistema com texto.
- Rejeições por linha, modos de carga, conciliação, status visível no portal.
- Modelos dbt e alertas da Fazenda.
- **Pronto quando:** os arquivos do kit (exceto os escaneados) entram; erros aparecem por linha; reenviar não duplica; os padrões plantados P1–P9 que não dependem de documento escaneado viram alertas (`tests/test_padroes_plantados.py`).
- **Pré-requisito externo:** saber qual ERP a Fazenda de SJDR usa e como os relatórios saem dele.

### Fatia 3 — Login e separação entre secretarias
- Login próprio simples (usuário → secretaria → papel de banco), senhas com hash.
- Um usuário de banco por secretaria; views `sec_<secretaria>`; cache por secretaria; auditoria de acessos.
- **Pronto quando:** a matriz de isolamento passa (cada usuário × cada esquema = permitido/negado como esperado) e a 2ª secretaria não vê nada da Fazenda nem pelo painel nem pela IA.

### Fatia 4 — Operação na nuvem
- Agendador (coletas, backup diário fora da máquina, "quem não enviou"), resultados dos testes dbt em `operacao`, deploy na Oracle (ARM).
- **Pronto quando:** roda sozinho por uma semana com coletas públicas e envios simulados.

### Depois do início do piloto (não construir antes)
OCR de PDF escaneado; servidor MCP expondo `consultas/`; módulo ISO (Raio-X ISO pode ser antecipado logo após a fatia 1, se pedido; aba, painel de prontidão e dossiê depois do piloto).

## 7. Testes obrigatórios
- Contratos com casos ruins (campo vazio, valor negativo, data impossível, número em texto "1.234,56").
- Cada arquivo de regras com o seu arquivo de exemplo (kit `SIM_` ou amostra pública salva em `dados_teste/publico/`).
- Testes dbt em todos os modelos da `pronta` (not_null, unique, relationships, accepted_values e "empenhado ≥ liquidado ≥ pago").
- Reenvio do mesmo arquivo não duplica; planilha acumulada reenviada não soma em dobro.
- Conciliação: total do arquivo = total no banco.
- Padrões plantados P1–P9 viram alertas (fatia 2).
- Matriz de isolamento (fatia 3).
- IA: recusa de outra secretaria e de CPF; bloqueio de número inventado; fonte obrigatória; ≤ 2 chamadas.

## 8. Requisitos não funcionais
- **LGPD:** MVP sem dados pessoais; CPF mascarado antes da IA; registro de acessos.
- **Segurança:** credenciais fora do código; usuário de banco só leitura por secretaria; consultas com limite de 3 s; SQL destrutivo bloqueado no desenvolvimento.
- **Replicabilidade:** nenhuma regra de município fora de `regras/`; meta de implantar a 2ª prefeitura em menos de 30 dias sem código novo.
- **Continuidade:** dados pertencem ao município; exportação completa sempre possível.
- **Custo:** R$ 0 até o piloto; tudo roda em 2 núcleos ARM e 12 GB de RAM.
- **Linguagem:** interface em português simples, legível por quem não é da área de dados.

## 9. Pendências que afetam a construção
| Pendência | Bloqueia | Responsável |
|---|---|---|
| Detalhe, atraso e acesso de SICONFI, SICOM/TCE-MG, portal da transparência e IEGM | Fatia 1 (é a primeira tarefa dela) | Fundador + Claude Code |
| Conferir o índice de educação de SJDR (24,9% no protótipo) no relatório oficial | Demonstração | Fundador |
| ERP da Fazenda de SJDR e formato dos relatórios | Fatia 2 | Fundador (contato na prefeitura) |
| Modelo de IA da demonstração (Ollama local ou API gratuita) | Fatia 1, passo 8 | Fundador |
| Sistema operacional do fundador e Docker instalado | Fatia 0 | Fundador |

## 10. Repositórios de referência (farol máximo)
Estes três repositórios definem o padrão de qualidade do projeto. Toda decisão técnica deve se alinhar a eles. Quando se afastar, justifique em `docs/decisoes.md`.

1. **lvgalvao/data-engineering-roadmap** — pyproject.toml + taskipy, testes pytest com fixtures, dbt Medallion (bronze→silver→gold por domínio), variáveis de negócio no `dbt_project.yml`, pre-commit + formatação.
2. **caio-moliveira/sales-pipeline-project** — ETL modular (extract/transform/load), Pydantic row-by-row, Streamlit com `@st.cache_data` + funções de consulta separadas, credenciais via `env_var()` no dbt.
3. **FabioCantarimM/pdf-extractor** — regras de leitura configuráveis, orquestração extract→sanitize→db.

**Regra:** use só as ideias, reescreva, nunca copie código (nenhum tem licença, exceto `agent-harness-prod` MIT).

## 11. Glossário mínimo
**Dotação:** valor autorizado no orçamento · **Empenho:** reserva do valor para uma despesa · **Liquidação:** confirmação de que o serviço ou bem foi entregue · **Pagamento:** saída do dinheiro · **Função:** área de governo da despesa (Educação, Saúde...) · **RCL:** receita corrente líquida · **RREO:** Relatório Resumido da Execução Orçamentária (bimestral) · **RGF:** Relatório de Gestão Fiscal (quadrimestral) · **SICONFI:** sistema do Tesouro Nacional que recebe os relatórios fiscais · **SICOM:** sistema do TCE-MG · **IEGM:** Índice de Efetividade da Gestão Municipal · **LRF:** Lei de Responsabilidade Fiscal · **Envio:** qualquer arquivo que entra no sistema, público ou da secretaria · **Regra de leitura:** arquivo YAML que ensina o leitor a ler um relatório.
