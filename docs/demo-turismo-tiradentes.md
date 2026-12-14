# Demonstração VerGov — Turismo, Cultura, Esporte e Lazer de Tiradentes
Versão 1.0 · 14/12/2026 · Especificação para o Claude Code. Complementa `CLAUDE.md`, `docs/prd.md` (PRD técnico v1.0) e `docs/layout-plataforma-streamlit.md`. Em conflito sobre esta demonstração, vale este documento; para todo o resto, valem os outros.

---

## 0. Como começar no Claude Code
Cole na primeira mensagem da sessão:

> Leia `CLAUDE.md`, `docs/prd.md`, `docs/layout-plataforma-streamlit.md` e `docs/demo-turismo-tiradentes.md`. Vamos construir a demonstração de Tiradentes seguindo a seção 12 (ordem D0 a D5). Antes de escrever código, me mostre o plano da etapa atual, confira o que já existe no repositório e me diga o que falta da fatia 0.

Regras desta demonstração (somam-se às do `CLAUDE.md`):
1. **Três tipos de dado, sempre rotulados:** `real` (fonte pública, com link e data da coleta), `simulado` (kit `SIM_`, com selo "Dado simulado" na tela e no arquivo) e `calculado` (fórmula visível ao clicar).
2. **Nada de nome real de pousada, restaurante ou pessoa nos dados simulados.** Eventos públicos podem aparecer com o nome e a data reais, mas todo número ligado a eles no kit é simulado e rotulado.
3. **Estimativa nunca vira fato:** toda estimativa mostra a fórmula e as premissas.

---

## 1. Objetivo e público
- **Município:** Tiradentes (MG), código IBGE 3168804 (6 dígitos: 316880), 7.744 habitantes (Censo 2022).
- **Quem vai ver:** Secretaria Municipal de Turismo, Cultura, Esporte e Lazer de Tiradentes.
- **Mensagem central:** "A VerGov junta o que a sua secretaria já faz com o que o Estado e a União já publicam sobre Tiradentes, mostra o que isso vale em reais e avisa antes de um prazo ou de uma queda virar prejuízo."
- **Pergunta-âncora da demonstração:** "Quanto o turismo, a cultura e o esporte trazem para Tiradentes, e o que a secretaria precisa fazer para não perder esse dinheiro?"

## 2. O que os 8 observatórios ensinaram (e o que copiamos)
| Referência | O que tem | O que a VerGov copia |
|---|---|---|
| Observatório de Turismo e Eventos de São Paulo (SPTuris) — painéis | 69 indicadores em 9 categorias (ISS, aeroportos, rodoviárias, empregos, meios de hospedagem, eventos de negócios, faturamento, fluxo de turistas, atendimentos nos CITs). Cada indicador tem página própria: escolha dos anos, total, média, variação, comparativo anual, desempenho mês a mês, exportar planilha e PDF | Catálogo de indicadores por categoria e a **página padrão de indicador**. Atendimentos no CAT separados em moradores, turistas nacionais e internacionais |
| Observatório do Turismo de MG (Secult-MG) | Painéis Power BI de RAIS e Novo CAGED com filtro por município e região turística; boletim mensal "Panorama Mensal do Turismo"; modelo de Boletim de Ocupação Hoteleira (BOH); pesquisas em eventos, nenhuma em Tiradentes | **Boletim mensal automático**; o **modelo de BOH** como formato das pousadas; empregos do CAGED por município; a lacuna de pesquisa em eventos vira oportunidade |
| Caderno de Dados do Observatório de BH (Belotur, fev/2017) | Ocupação hoteleira em dias úteis e fins de semana, diária média e receita por unidade; calendário de eventos; ISS turístico separado em atividades típicas e parcialmente turísticas; pesquisa de satisfação | **Ocupação em dias úteis × fim de semana** (Tiradentes é destino de fim de semana); ISS por atividade turística (quando a Fazenda entrar) |
| Observatório do Turismo de Salvador — dados mensais | Taxa de ocupação, turistas estimados, receita turística estimada, voos, rodoviária, visitantes de um equipamento cultural, em PDF mensal | **Estimativas com método transparente**; visitação por atrativo |
| IBGE — estatísticas de turismo | Pesquisa de Serviços de Hospedagem só para capitais e regiões metropolitanas | Lição: estatística nacional não chega a Tiradentes; o dado do município precisa vir da secretaria e de parceiros. Esse é o valor da VerGov |
| Secretaria de Turismo de Florianópolis (SMTDI) | Diagnóstico e plano estratégico em PDF, sem painel de dados | Lição: plano sem dado vivo; a VerGov acompanha metas do plano municipal |
| Dados Abertos de Curitiba | Conjuntos em CSV, inclusive a agenda de eventos da prefeitura | Depois: publicar o calendário de eventos como dado aberto |
| Dados Abertos do Estado do RJ (CKAN) | Mais de mil conjuntos e API, mas a maioria sem licença e sem dicionário | Lição: dado aberto precisa de dicionário e fonte; o dbt já gera isso |

## 3. Escopo da demonstração: três camadas
| Camada | Conteúdo | Origem |
|---|---|---|
| 1. Dinheiro e contexto (real) | Repasses do ICMS por turismo, patrimônio cultural e esportes; pontuação do ICMS Patrimônio Cultural; oferta turística cadastrada; empregos formais no turismo; gasto municipal com cultura, esporte e turismo; população | Fontes públicas (seção 4), coletadas automaticamente |
| 2. Rotina da secretaria (simulado) | Ocupação das pousadas (BOH), atendimentos no CAT, visitação aos atrativos, eventos (custo, público, origem do recurso), editais culturais e prazos | Kit `SIM_TIR_TUR_*` (seção 5), no formato que a secretaria teria |
| 3. Inteligência (calculado) | Indicadores, alertas, prazos, estimativas, comparação com municípios vizinhos, boletim mensal, IA com fonte | dbt + regras de alerta + assistente |

## 4. Fontes públicas reais
| Fonte | O que traz | Acesso | Situação |
|---|---|---|---|
| **Lei Robin Hood — Fundação João Pinheiro** | Índices e valores mensais em R$ do ICMS por critério (Turismo, Patrimônio Cultural, Esportes e outros) | API JSON usada pelo próprio portal (ver 4.1) | **Conferida em 14/12/2026** |
| IEPHA-MG — ICMS Patrimônio Cultural | Pontuação definitiva por município (exercício 2027: Tiradentes 32,00; São João del Rei 34,70) e prazos do programa | PDF em mg.gov.br/iepha | Conferida (só os totais; as colunas do PDF precisam ser mapeadas) |
| Secult-MG — ICMS Turismo | Índices provisório e definitivo, municípios habilitados, prazos de envio | icmsturismo.mg.gov.br e secult.mg.gov.br (planilhas e PDFs) | A conferir |
| Cadastur — dados.turismo.gov.br (CKAN) | Prestadores cadastrados por atividade: meios de hospedagem, guias, agências, restaurantes, organizadores de eventos etc. | API CKAN em `https://dados.turismo.gov.br/api/3` (CSV, XLS, XLSX) | A conferir: se há coluna de município e a data de atualização de cada conjunto |
| Novo CAGED — PDET/MTE | Admissões e desligamentos por município e CNAE | Microdados mensais em `ftp://ftp.mtps.gov.br/pdet/microdados/NOVO CAGED/` | A conferir: o FTP pode ser bloqueado pela rede; alternativa é o painel do Observatório MG |
| SICONFI — Tesouro Nacional | Gasto do município por função: 13 Cultura, 27 Desporto e Lazer; subfunção 695 Turismo | API do SICONFI (DCA e RREO), já prevista na fatia 1 do PRD | A conferir na fatia 1 |
| IBGE | População (Censo 2022: 7.744) | API SIDRA ou valor fixo com fonte | Conferida |
| Mapa do Turismo Brasileiro — MTur | Categoria do município (desde 2025: "município turístico", "com oferta turística complementar" ou "de apoio ao turismo") | Base para download no painel de categorização | A conferir |

### 4.1 API da Lei Robin Hood (conferida em 14/12/2026)
- Lista de municípios: `GET https://robin-hood-config.fjp.mg.gov.br/api/municipios` (traz o `id` interno e o código IBGE de 6 dígitos). **Tiradentes tem `municipio_id = 808` e `ibge6 = 316880`.**
- Valores do mês: `GET https://robin-hood-config.fjp.mg.gov.br/api/valores/mes/{mes}/ano/{ano}/municipio/{municipio_id}/ordenado`
- Resposta: `valores.indices` (índice por critério, com periodicidade e fonte), `valores.transferencias` (R$ por critério no mês), `valores.dados_basicos` e outros. Valores vêm como texto no padrão brasileiro (`"13.633,27"`): converter com a regra `numero_br`.
- Outros endpoints vistos: `/api/categorias`, `/api/valores/anos`, `/api/parametros`.
- **Cuidados:** a API não tem documentação pública. Use cache local, no máximo 1 requisição por segundo, só leitura, e guarde o JSON bruto como envio (evidência). Antes de usar em produção, confirmar com a FJP (leirobin@fjp.mg.gov.br). Se a API mudar, o coletor marca o envio como "com problema" e o painel mostra a última coleta boa.

**Valores de referência para os testes do coletor (Tiradentes, conferidos em 14/12/2026):**
| Período | Turismo (R$) | Patrimônio Cultural (R$) | Esportes (R$) |
|---|---|---|---|
| Outubro/2026 | 13.633,27 | 45.657,41 | 8.142,48 |
| Ano 2024 | 0,00 (índice de turismo = 0 nos 12 meses) | 443.255,93 | 398.721,83 |
| Ano 2025 | 164.594,93 | 527.998,90 | 253.063,34 |
| Jan–out/2026 | 136.196,69 | 456.015,30 | 82.039,76 |

Índice do critério Esportes: 0,48791436 (2024) → 0,28914158 (2025) → 0,108901745 (2026). Em 2025, os três critérios somaram R$ 945.657,17, cerca de 17% de todo o ICMS que a plataforma registra para Tiradentes no ano (R$ 5.505.677,02).

## 5. Kit simulado da secretaria (`dados_teste/turismo_tiradentes/`)
Gerador com semente fixa (`scripts/gerar_kit_turismo.py`), 24 meses (dez/2024 a nov/2026), com a sazonalidade de Tiradentes: alta em janeiro (Mostra de Cinema e férias), Semana Santa, julho, agosto (Festival Cultura e Gastronomia; em 2026, de 21 a 30/08) e fins de semana; baixa nos dias úteis fora de temporada. Todo arquivo leva o prefixo `SIM_` e a marca "simulado" nas propriedades ou no rodapé.

| Arquivo | Formato | Conteúdo | Dificuldades plantadas |
|---|---|---|---|
| `SIM_TIR_TUR_boh_AAAA-MM.xlsx` | Planilha mensal, uma por mês | Uma linha por pousada (10 pousadas fictícias, "Pousada A" a "Pousada J"): UHs disponíveis, UHs ocupadas em dias úteis e em fins de semana, diárias vendidas, hóspedes, receita de hospedagem, UF de origem principal. **Antes, baixe o "Modelo de BOH" do Observatório do Turismo de MG e reproduza as colunas dele**; se não abrir, use estas | Cabeçalho na linha 3; uma pousada com ocupação acima de 100% (T1); um mês reenviado igual e outro corrigido (T2); uma pousada sem fins de semana preenchidos (T8) |
| `SIM_TIR_TUR_cat_atendimentos_AAAA.csv` | CSV diário, `;`, Latin-1 | Data, ponto de atendimento ("CAT Centro"), tipo de público (morador, turista nacional, turista internacional), UF ou país de origem, quantidade | Datas em 3 formatos e números em texto (T7); junho de 2026 sem envio (T3) |
| `SIM_TIR_TUR_visitacao_AAAA.xlsx` | Planilha mensal | Visitantes por atrativo, com nomes genéricos ("Museu A", "Igreja B", "Estação ferroviária") | Aba de total digitada à mão que não bate (conciliação) |
| `SIM_TIR_TUR_eventos_AAAA.xlsx` | Planilha anual | Evento (nomes reais de eventos públicos, como Mostra de Cinema, Semana Santa e Festival Cultura e Gastronomia, com datas públicas), local, público estimado, custo para a prefeitura, patrocínio captado, origem do recurso (próprio, ICMS, PNAB, incentivo), situação da prestação de contas | Um evento com custo por participante 3 vezes a média (T5) |
| `SIM_TIR_TUR_editais_cultura_AAAA.xlsx` | Planilha | Edital, fonte (PNAB, municipal), valor total, inscritos, aprovados, valor pago, prazo da prestação de contas, situação. **Só dados agregados, sem CPF nem nome de pessoa** | Prestação de contas vencendo em menos de 30 dias (T6) |

**Padrões plantados que viram teste (`tests/test_padroes_turismo.py`):**
- **T1:** linha com ocupação acima de 100% vai para `rejeicoes` com o motivo.
- **T2:** reenvio idêntico fica `repetido`; versão corrigida substitui o período.
- **T3:** mês sem envio do CAT gera aviso "quem não enviou".
- **T4:** ocupação de agosto acima da média aparece como destaque positivo (Festival).
- **T5:** custo por participante muito acima da média gera alerta de atenção.
- **T6:** prazo de prestação de contas em menos de 30 dias gera alerta.
- **T7:** datas e números em formatos mistos entram convertidos.
- **T8:** fins de semana vazios geram aviso de qualidade, sem bloquear o envio.

Alertas com dado real:
- **R1:** ICMS Esportes de jan–out/2026 cerca de 60% abaixo do mesmo período de 2025.
- **R2:** ICMS Turismo zerado em 2024 aparece como histórico, para mostrar por que existe o alerta de prazo.

## 6. Modelo de dados (dbt)
Novos modelos na camada `pronta`, todos com `envio_id` e origem:
| Modelo | Grão | Colunas principais |
|---|---|---|
| `fato_repasse_icms` | município × mês × critério | cod_ibge, ano_mes, criterio, indice, valor_rs, fonte |
| `fato_pontuacao_patrimonio` | município × exercício | cod_ibge, exercicio, pontuacao_total (e as colunas do PDF quando mapeadas) |
| `fato_oferta_cadastur` | município × data de coleta × atividade | cod_ibge, atividade, quantidade |
| `fato_emprego_turismo` | município × mês × grupo de atividade | cod_ibge, ano_mes, grupo, admissoes, desligamentos, saldo |
| `fato_despesa_funcao` | município × exercício × função/subfunção | já previsto na fatia 1; filtrar 13, 27 e 23.695 |
| `fato_ocupacao` | pousada × mês (simulado) | uh_disponiveis, uh_ocupadas_uteis, uh_ocupadas_fds, diarias, hospedes, receita |
| `fato_atendimento_cat` | dia × tipo de público × origem (simulado) | quantidade |
| `fato_visitacao` | atrativo × mês (simulado) | visitantes |
| `fato_evento` | evento × edição (simulado) | publico, custo, patrocinio, origem_recurso, situacao_contas |
| `fato_edital_cultura` | edital (simulado) | valores, prazos, situação |
| `dim_prazo_conformidade` | prazo | programa, etapa, data, fonte, responsável (preenchido à mão, com fonte de cada data) |

## 7. Indicadores (entram em `docs/indicadores.md`)
| Código | Indicador | Fórmula | Tipo |
|---|---|---|---|
| TUR01 | ICMS da área no ano | soma de Turismo + Patrimônio Cultural + Esportes | real |
| TUR02 | Participação da área no ICMS | TUR01 ÷ ICMS total registrado na FJP | real |
| TUR03 | Variação do repasse por critério | mesmo período do ano anterior | real |
| TUR04 | Pontuação no ICMS Patrimônio Cultural | total do IEPHA, comparado a municípios vizinhos | real |
| TUR05 | Gasto municipal da área | funções 13 e 27 e subfunção 695 (SICONFI) | real |
| TUR06 | Repasse de ICMS por real gasto na área | TUR01 ÷ TUR05. **Comparação, não causa:** a tela diz isso | calculado |
| TUR07 | Ocupação das pousadas | UHs ocupadas ÷ UHs disponíveis, geral, dias úteis e fins de semana | simulado |
| TUR08 | Diária média e receita por UH disponível | receita ÷ diárias; receita ÷ UHs disponíveis | simulado |
| TUR09 | Hóspedes estimados no município | hóspedes da amostra × (UHs do município ÷ UHs da amostra); fórmula e premissas visíveis | calculado |
| TUR10 | Atendimentos no CAT | por tipo de público e origem | simulado |
| TUR11 | Visitação aos atrativos | por atrativo e mês | simulado |
| TUR12 | Custo por participante de evento | custo para a prefeitura ÷ público | simulado |
| TUR13 | Empregos formais no turismo | saldo do CAGED em 12 meses | real |
| TUR14 | Oferta cadastrada | contagem no Cadastur por atividade | real |
| TUR15 | Editais culturais | valor pago ÷ valor total; prazos | simulado |

Ganchos ISO 37120 (aba ISO, em âmbar): seção 17 (Esporte e cultura) e seção 14 (Recreação). As duas ficam no campo desta secretaria. Entram com `"definicao_a_confirmar": true` até a conferência na norma; não inventar fórmula.

## 8. Alertas (regras em `config/alertas_turismo.yaml`, nunca no código)
| Regra | Nível | Gatilho |
|---|---|---|
| Queda de repasse | atenção | critério com queda acima de 25% no acumulado do ano contra o mesmo período do ano anterior (dispara o R1) |
| Critério zerado | crítico | índice igual a 0 em critério que o município recebia no ano anterior |
| Prazo de conformidade | atenção a 30 dias; crítico a 7 dias | datas de `dim_prazo_conformidade` (ICMS Turismo, IEPHA, prestação de contas de editais) |
| Arquivo não enviado | atenção | BOH ou CAT do mês anterior ausente até o dia 10 |
| Ocupação fora do normal | informativo | mês mais de 25% acima ou abaixo da média do mesmo mês nos anos anteriores |
| Custo de evento | atenção | custo por participante acima de 2 vezes a mediana dos eventos |
Cada alerta segue a anatomia de 5 partes do `layout-plataforma-streamlit.md` (o quê, quanto, onde, quem age, próximo passo). Na queda do ICMS Esportes, o "próximo passo" é "Verificar com a SEDESE o motivo da mudança do índice"; a VerGov **não afirma a causa**.

## 9. Telas (Streamlit, com o layout oficial)
Página da secretaria "Turismo, Cultura, Esporte e Lazer", com as abas:
1. **Visão geral:** 4 cartões (ICMS da área no ano, ocupação do último mês, atendimentos no CAT no mês, saldo de empregos no turismo em 12 meses); gráfico do repasse mensal por critério; alertas; faixa da IA.
2. **Dinheiro:** repasses por critério e série dos índices; gasto da área; TUR06; comparação com municípios vizinhos do Campo das Vertentes (a API da FJP permite qualquer município de MG).
3. **Visitantes:** ocupação (dias úteis × fim de semana), diária média, hóspedes estimados com a fórmula, CAT por público e origem, visitação.
4. **Eventos:** calendário; antes, durante e depois de cada evento (ocupação, CAT, visitação); custo por participante; origem do recurso.
5. **Oferta e empregos:** Cadastur por atividade e CAGED.
6. **Prazos:** linha do tempo de conformidade (ICMS Turismo, ICMS Patrimônio Cultural, editais), com responsável e fonte de cada data.
7. **ISO 37120:** seções 14 e 17, em âmbar.

**Página padrão de indicador** (inspirada no observatório de São Paulo): seleção de anos, total, média mensal, variação, comparativo anual em barras, desempenho mês a mês em linhas, fonte e período, botões "Exportar planilha" e "Imprimir/PDF".

**Boletim mensal automático** ("Panorama do Turismo de Tiradentes — mês/ano"): PDF de 2 a 4 páginas com os destaques do mês, os gráficos principais, os alertas e as fontes. Gerado por um botão e, depois, pelo agendador.

Selo "Dado simulado": pílula com contorno na cor `mute`, em todo cartão, gráfico e tabela que use o kit. Não usar âmbar (reservado ao ISO) nem cores de status.

## 10. IA (2 chamadas ao modelo, verificação por código)
Funções novas em `consultas/`: `repasse_icms(criterio, ano, mes=None)`, `comparar_repasse(criterio, ano, municipios)`, `pontuacao_patrimonio(exercicio, municipios)`, `ocupacao(periodo, recorte)`, `atendimentos_cat(periodo, publico=None)`, `evento_resumo(evento, ano)`, `prazos_conformidade(dias=60)`, `empregos_turismo(periodo)`.

Perguntas da demonstração e o que a resposta precisa ter:
| Pergunta | Resposta esperada |
|---|---|
| "Quanto Tiradentes recebeu de ICMS Turismo em 2025?" | R$ 164.594,93, com a fonte (FJP, Lei Robin Hood, jan–dez/2025) |
| "Por que o ICMS do esporte caiu em 2026?" | Mostra a queda do índice (0,289 → 0,109) e diz que **não sabe o motivo**; sugere verificar com a SEDESE |
| "Como estamos no ICMS Patrimônio comparado com São João del-Rei?" | 32,00 contra 34,70 (IEPHA, pontuação definitiva, exercício 2027) |
| "Quais prazos vencem nos próximos 60 dias?" | Lista de `dim_prazo_conformidade`, com fonte de cada data |
| "Como foi a ocupação das pousadas no Festival?" | Número do kit, com o selo "simulado" na resposta |

## 11. Cuidados
- **LGPD:** o conjunto de guias do Cadastur traz pessoas físicas; usar só a contagem e descartar nomes na camada `tratada`. Editais só agregados.
- **API não documentada:** ver 4.1.
- **Dado simulado:** nunca mistura com real no mesmo número sem rótulo. Um indicador que usa os dois tipos herda o rótulo "simulado".
- **Estimativas:** sempre com fórmula e premissas. Nada de "receita turística" sem pesquisa de gasto do próprio município; se aparecer, só como cenário com as premissas ajustáveis.
- **Comparações regionais:** mostrar dados, sem ranking de "melhor" ou "pior" prefeito.

## 12. Ordem de construção
| Etapa | O que fazer | Pronto quando |
|---|---|---|
| D0 | Fatia 0 do PRD, se ainda não estiver pronta (repositório, Postgres, migrações, dbt, envios e fila) | `docker compose up -d db`, migrações, `dbt build` e `pytest` passam |
| D1 | **Fatia fina de ponta a ponta com a FJP:** coletor Robin Hood → envio com hash → regra `regras/publico/fjp_robin_hood/valores_mes.yaml` → contrato → carga → `fato_repasse_icms` → um gráfico no Streamlit | Os valores de referência da seção 4.1 batem em teste automático; reenvio não duplica |
| D2 | IEPHA (PDF), Cadastur (CKAN), SICONFI (funções 13 e 27, subfunção 695) e, se o FTP funcionar, Novo CAGED. Registrar cada conferência em `docs/decisoes.md` | Cada fonte com regra, contrato, modelo dbt e teste; Tiradentes 32,00 e São João del Rei 34,70 conferem |
| D3 | Gerador do kit simulado + regras em `regras/manual/tiradentes/` + rejeições + status por envio | Os padrões T1 a T8 passam |
| D4 | Página da secretaria com as 7 abas, página padrão de indicador, alertas (incluindo R1 e R2), comparação regional e boletim mensal em PDF | Checklist do layout atendido; alertas com 5 partes; selo "simulado" em tudo que usa o kit |
| D5 | Assistente com as funções da seção 10 + ensaio do roteiro da seção 13 | As 5 perguntas respondem como esperado; número inventado bloqueia a resposta; no máximo 2 chamadas ao modelo |

**Versão mínima, se o prazo apertar:** D1 + D3 só com BOH e eventos + D4 sem boletim e sem comparação regional. O ICMS real e o alerta R1 já sustentam a conversa.

## 13. Roteiro da demonstração (7 minutos)
1. **Dinheiro que já entra (real):** "Em 2025, turismo, patrimônio cultural e esporte trouxeram R$ 946 mil de ICMS para Tiradentes, cerca de 17% do que a FJP registra para o município."
2. **O alerta (real):** queda do ICMS Esportes em 2026 e o histórico do ICMS Turismo zerado em 2024. A mensagem é "a plataforma avisa antes", sem culpar ninguém.
3. **O mês da secretaria (simulado, rotulado):** ocupação nos fins de semana, CAT, Festival de agosto.
4. **Pergunta à IA:** uma pergunta real e uma em que a IA responde "não sei".
5. **Boletim mensal:** o PDF pronto para o prefeito e o conselho de turismo.
6. **Próximo passo:** "Com 3 arquivos que vocês já têm ou podem ter (BOH das pousadas, registro do CAT e calendário de eventos), o simulado vira real."

## 14. Para pedir à secretaria depois da demonstração
- BOH das pousadas (se já coletam) ou adesão ao modelo do Observatório MG, em parceria com a associação empresarial local.
- Registro de atendimentos do CAT.
- Calendário de eventos com custo, patrocínio e origem do recurso.
- Editais culturais (PNAB e municipais) com prazos.
- O que já entregam ao ICMS Turismo e ao IEPHA, e as datas de cada entrega.
- Visitação de atrativos parceiros; passageiros do trem turístico (pedido à operadora).
- ISS por atividade turística (com a Fazenda, quando ela entrar).
