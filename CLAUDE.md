# CLAUDE.md — VerGov

Plataforma de dados e IA para prefeituras pequenas e médias. Organiza os dados que a prefeitura já tem (relatórios públicos e exportações do sistema de gestão), calcula indicadores e alertas de risco legal e responde perguntas em português sempre citando a fonte. Piloto: Prefeitura de São João del-Rei (MG), código IBGE 3162500, secretaria piloto: Fazenda.

Requisitos completos: `docs/prd.md`. Leia antes de qualquer tarefa nova.

## Como trabalhar comigo (fundador)
- Responda em português do Brasil, simples e direto. Estou aprendendo engenharia de dados: explique o conceito em 2 ou 3 frases antes de construir algo novo.
- Construímos em **fatias de ponta a ponta** (ver `docs/prd.md`, seção 6). Não adiante peças de fatias futuras sem eu pedir.
- Antes de uma mudança grande (novo esquema, nova dependência, mudança de arquitetura), mostre o plano e espere meu ok.
- Ao terminar uma tarefa: rode os testes, diga o que mudou e qual é o próximo passo. Atualize `docs/handoff.md`.
- Toda regra sobre o dado (ex.: "linha TOTAL é ignorada") vira uma entrada em `docs/decisoes.md`, com data e porquê.

## Stack (tudo gratuito)
Python 3.13 + uv · Postgres 18 · dbt-core + dbt-postgres · Pydantic · pandas + openpyxl · pdfplumber · Streamlit · PydanticAI (modelo trocável: Ollama local ou API gratuita) · pytest · docker compose · produção na Oracle Cloud Always Free (ARM, São Paulo).
Confira compatibilidade com ARM e com o Postgres 18 ao adicionar qualquer dependência.

## Comandos
```bash
docker compose up -d db          # sobe o Postgres
uv sync                          # instala dependências
uv run python -m vergov.banco.migrar   # aplica migrações SQL numeradas
uv run pytest                    # todos os testes
uv run pytest -m isolamento      # matriz de isolamento entre secretarias
cd transformacao && uv run dbt build   # modelos e testes dbt
uv run streamlit run vergov/painel/app.py
```
(Ajuste esta seção quando os comandos reais existirem.)

## Arquitetura em uma tela
```
Coletores públicos (SICONFI, TCE-MG...) ─┐
Envio de arquivo pelo portal ────────────┴─> envio registrado (hash) -> fila no Postgres
Processador: leitor configurável (regras YAML) -> contrato Pydantic -> carga
             -> dbt build (tratada -> pronta) -> conciliação -> status
Banco: bruta -> tratada -> pronta -> sec_<secretaria> (views)  + banco publico + banco auditoria
Saídas: painel/Raio-X (Streamlit) · IA (2 chamadas ao modelo) · Jornada ISO (depois)
```

## Regras que não podem ser quebradas
1. **Nada entra no banco por fora do processador.** Dado público, arquivo da secretaria ou ofício: tudo vira um envio com hash e passa por leitor → contrato → carga → dbt → conciliação.
2. **Regra de município ou de ERP nunca vai para o código.** Vai para um arquivo de regras em `regras/<erp>/`, `regras/publico/<fonte>/` ou `regras/manual/<prefeitura>/`. Código novo só para formato de arquivo realmente novo.
3. **Origem em cada linha:** arquivo, aba ou página, linha e versão da regra. Nunca descarte essa informação.
4. **Leitura de dados só por `vergov/consultas/`.** Painel, IA e (depois) servidor MCP usam as mesmas funções, com o usuário de banco da secretaria e limite de 3 s por consulta.
5. **Isolamento garantido pelo banco:** um usuário de banco por secretaria, acesso só às views `sec_<secretaria>`. O cache do Streamlit sempre leva a secretaria na chave.
6. **A IA nunca escreve SQL.** Ela escolhe uma função de `consultas/` e escreve a resposta. Filtro e verificação são código: todo número da resposta precisa estar no resultado da consulta, senão a resposta não é liberada. No máximo 2 chamadas ao modelo por pergunta.
7. **Texto vindo de documentos é não confiável** e chega à IA marcado assim. CPF é mascarado antes da IA (CNPJ de fornecedor é público).
8. **Auditoria nunca é apagada.** Toda pergunta, consulta e acesso negado vai para o banco `auditoria`.
9. **Banco é permanente.** Mudanças só por migração SQL numerada. Nunca rode `DROP`, `TRUNCATE` ou `DELETE` sem `WHERE` no banco de desenvolvimento sem eu confirmar; nunca em produção.
10. **Sem dados reais no repositório.** Use o kit sintético em `dados_teste/` (arquivos `SIM_*`). Credenciais só em `.env` (nunca commitado); `.env.example` documenta as variáveis.

## Convenções de código
- Identificadores, tabelas, colunas e mensagens em português, sem acento (`valor_empenhado`, `orgao_id`).
- Funções pequenas e tipadas; Pydantic para todo dado que cruza uma fronteira (arquivo → banco, banco → IA).
- SQL de transformação no dbt (`transformacao/models/`): `staging/` → `marts/` → `indicadores/` e `alertas/`. Cada modelo com descrição e testes no `.yml`.
- Esquemas `sec_*`, papéis e permissões ficam em migrações SQL, não no dbt.
- Testes ao lado de cada peça nova. Um bug corrigido ganha um teste que o reproduz.
- Commits pequenos, mensagem em português no imperativo ("adiciona coletor do SICONFI").

## Estrutura do repositório
```
CLAUDE.md · compose.yaml · pyproject.toml · .env.example
docs/        prd.md · handoff.md · decisoes.md · indicadores.md · glossario.md · adr/
regras/      <erp>/ · publico/<fonte>/ · manual/<prefeitura>/   (arquivos YAML do leitor)
vergov/
  banco/        migrações SQL numeradas (bruta, tratada, sec_*, operacao, auditoria, publico)
  ingestao/     registra o envio, guarda o original, calcula o hash
  publicos/     coletores, um por fonte
  leitor/       leitor genérico guiado por regras (planilha, CSV, PDF com texto)
  contratos/    modelos Pydantic por tipo de dado
  processador/  lê a fila e executa as etapas; dá o status
  consultas/    única porta de leitura
  assistente/   IA: filtro, escolha, resposta, verificação, registro
  acesso/       login e usuário → secretaria → papel de banco (fatia 3)
  painel/       Streamlit
transformacao/  projeto dbt
tests/          contratos, regras, padrões plantados, isolamento, IA, conciliação
dados_teste/    kit SIM_ (sintético)
```

## Fora do escopo agora (não implemente sem eu pedir)
OCR de PDF escaneado, servidor MCP, Gabinete, painel público, Keycloak, React, Grafana, pgvector, conexão direta com ERP, tempo real, módulo ISO B (aba, painel, dossiê).

## Repositórios de referência (farol máximo)
Estes três repositórios são o **padrão de qualidade máximo** do projeto. Toda decisão de arquitetura, organização de código e pipeline deve seguir os padrões deles. Quando se afastar, justifique.

1. **lvgalvao/data-engineering-roadmap** — pyproject.toml + taskipy, testes pytest com fixtures, dbt Medallion (bronze→silver→gold organizado por domínio), variáveis de negócio no `dbt_project.yml`, pre-commit + formatação.
2. **caio-moliveira/sales-pipeline-project** — ETL em módulos separados (extract/transform/load), Pydantic para validação row-by-row, Streamlit com `@st.cache_data` + ttl + funções de consulta separadas (pasta `analysis/`), credenciais via dotenv + `env_var()` no dbt.
3. **FabioCantarimM/pdf-extractor** — regras de leitura configuráveis, classe orquestradora (extract→merge→sanitize→csv→db), sanitização de dados.

**Regra:** use só as ideias, reescreva, nunca copie código (nenhum tem licença, exceto `agent-harness-prod` MIT).

### Checklist de conformidade (verificar a cada entrega)
- [ ] Variáveis de negócio (limites legais, thresholds) no `dbt_project.yml`, nunca hardcoded no SQL
- [ ] `profiles.yml` com `{{ env_var() }}`, nunca credenciais em texto
- [ ] pre-commit ativo com ruff (check + format)
- [ ] Funções de consulta separadas em `vergov/consultas/` (Regra 4)
- [ ] Streamlit com `@st.cache_data(ttl=...)`, nunca conexão em cache
- [ ] Testes pytest com fixtures reutilizáveis
- [ ] ETL em módulos separados (coletor, leitor, validador)
