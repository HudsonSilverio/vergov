---
description: Prepara a maquina (casa ou trabalho) para comecar a trabalhar no VerGov sem divergencias
---

O fundador trabalha em duas maquinas (casa e trabalho) e sincroniza pelo GitHub.
O git leva so o codigo: banco (volume Docker), `.env`, `.venv` e `dados_teste/publico/`
ficam em cada maquina. Este comando confere e alinha tudo antes de comecar.

Siga as etapas EM ORDEM. Mostre o resultado de cada uma em 1 ou 2 linhas, em portugues.
Se uma etapa marcada com PARE falhar, nao continue: explique o problema e pergunte o que fazer.

## Regras durante este comando
- Nunca rode `DROP`, `TRUNCATE`, `DELETE`, `docker compose down -v`, `git reset --hard`,
  `git checkout -- .`, `git stash` nem `git push --force`.
- Nao faca commit nem push: este comando so prepara. Commit e push so quando o fundador pedir.
- Nao altere o banco a mao. Esquema so muda por migracao numerada (regra 9 do CLAUDE.md).

## 1. Identificar a maquina
Rode `hostname` e `git branch --show-current`. Informe a maquina e o branch.

## 2. Git: trazer o trabalho da outra maquina (PARE se houver conflito)
1. `git status --short`. Se houver mudancas sem commit, PARE: liste os arquivos e pergunte se
   sao da sessao anterior nesta maquina (devem ser commitadas antes do pull) ou se podem esperar.
   Nao faca pull por cima de mudancas sem commit.
2. `git fetch` e compare o branch local com o remoto (`git status -sb`).
   - Atras do remoto e sem mudancas locais: `git pull --ff-only`. Liste os commits que chegaram
     (`git log --oneline HEAD@{1}..HEAD`).
   - A frente do remoto: avise que ha commits que a outra maquina nao tem (falta push).
   - Divergiu (a frente e atras ao mesmo tempo): PARE e explique; nao faca merge nem rebase sozinho.
3. Se chegaram commits que mexem em `vergov/banco/migracoes/`, `pyproject.toml`, `uv.lock`
   ou `transformacao/`, avise: as etapas 4, 6 e 7 vao aplicar essas mudancas.

## 3. Ferramentas (PARE se o Docker nao responder)
- `uv --version` e `docker version --format '{{.Server.Version}}'`.
- Se o Docker nao responder: peca para abrir o Docker Desktop e esperar "Engine running".
  Se continuar falhando, procure no log mais recente em `%LOCALAPPDATA%\Docker\log\host\`
  a causa (ex.: "Virtual Machine Platform not enabled" = rodar `wsl --install --no-distribution`
  como administrador e reiniciar).

## 4. Dependencias Python
`uv sync --all-extras`. Informe se instalou, atualizou ou removeu pacotes.

## 5. Banco de dados
`docker compose up -d db` e espere o status `healthy` (`docker inspect -f '{{.State.Health.Status}}' vergov_db`).
Diga se o banco ja tinha dados (`select count(*) from bruta.envios`) ou se e um banco novo.

## 6. Migracoes (PARE se falhar por outro motivo)
`uv run python -m vergov.banco.migrar`.
- "Nenhuma migracao pendente" ou migracoes aplicadas: siga.
- Banco novo e erro `relation "pronta.... does not exist"` na 007 ou na 009: e a dependencia
  circular conhecida (ver "Dividas conhecidas" em `docs/handoff.md`). Siga a sequencia de
  "Como rodar do zero" do handoff (dbt seed, dbt run parcial, migrar de novo).
- Qualquer outro erro: PARE.
Depois confira se o banco bate com o git: o numero de linhas em `migracoes_aplicadas` deve ser
igual ao numero de arquivos em `vergov/banco/migracoes/`. Se for diferente, PARE e mostre a diferenca.

## 7. dbt e views da secretaria
Se a etapa 2 trouxe mudancas em `transformacao/` ou em migracoes, ou se `pronta` estiver vazio:
rode `dbt build` (em `transformacao/`, com `DBT_PROFILES_DIR` apontando para essa pasta).
Depois do `dbt build`, reaplique `vergov/banco/migracoes/009_atualizar_views_cultura_turismo.sql`
(o build derruba as views `sec_*`, decisao 005) e confira quantas views existem em
`sec_cultura_turismo`. Sem mudancas: apenas conte as views; se faltar alguma, reaplique a 009.

## 8. Testes
`uv run --extra dev pytest -q`. Compare com os numeros da secao "Numeros atuais" de
`docs/handoff.md`. Destaque so o que mudou: teste novo falhando ou falha antiga resolvida.
Nao tente corrigir nada agora; so informe.

## 9. Onde paramos
Leia em `docs/handoff.md` as secoes "Proximo passo" e "Dividas conhecidas" e resuma em ate 3 linhas.

## Relatorio final
Termine com uma tabela: etapa | resultado (ok / aviso / parou) | detalhe curto.
Depois, uma linha "Pronto para trabalhar" ou "Precisa de atencao: ...".
Lembre o fundador: ao terminar o dia, fazer commit e push para a outra maquina receber o trabalho.
