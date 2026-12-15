# Regras de leitura (YAML)

Cada arquivo diz ao leitor (`vergov/leitor/leitor.py`) como reconhecer e ler um tipo
de arquivo. Regra de municipio ou de ERP vive aqui, nunca no codigo (regra 2).
Pastas: `publico/<fonte>/`, `manual/<prefeitura>/`, `<erp>/`.

## Chaves

```yaml
id: manual_boh                # unico; vira o regra_id do envio e das linhas
versao: 2                     # sobe quando a regra muda (fica em cada linha extraida)
tipo_dado: ocupacao_hoteleira # contrato Pydantic em vergov/validador/validador.py (CONTRATOS)

assinatura:                   # como reconhecer o arquivo (pelo menos um criterio)
  formato: [csv, xlsx]        # json | csv | xlsx | pdf (um ou uma lista)
  nome_arquivo: '(?i)boh.*\d{4}-\d{2}'   # regex no nome (opcional)
  campos_obrigatorios: [pousada, uh_disponiveis]
  campo_identificador: {campo: categoria, valor: TRANSFERENCIA}

leitura:                      # como ler (tudo opcional)
  aba: Visitacao              # planilha: nome ou posicao da aba
  cabecalho_linha: 3          # planilha/CSV: linha do cabecalho (1 = primeira)
  registros: valores.transferencias      # JSON: caminho ate a lista de registros
  juntar:                     # JSON: traz campos de outra lista do mesmo arquivo
    - {lista: valores.indices, chave: nome, com: nome, campos: {valor: indice}}
  campos_do_nome: '(?P<ano>\d{4})-(?P<mes>\d{2})'  # grupos do regex viram campos
  normalizar_colunas: true    # "Município" -> municipio
  manter_linhas:              # filtro (igual, em, comeca_com)
    - {campo: uf, igual: MG}
  somente_colunas_mapeadas: true  # descarta o que nao esta no mapeamento (LGPD)
  tabela_pdf:                 # PDF com texto: nomes das colunas, na ordem
    colunas: [municipio, ..., pontuacao_total]
    linha_valida: {campo: pontuacao_total, regex: '^\d+,\d{2}$'}

ignorar_linhas:               # totalizadores, rodapes
  - {campo: pousada, contem: ["DADO SIMULADO"]}

mapeamento:                   # coluna do arquivo -> campo do contrato
  uh_disponiveis: uh_disponiveis

carga:                        # nada e apagado (decisao 013)
  modo: substituir_periodo    # acrescentar | substituir_periodo | substituir_tudo | upsert
  chave_periodo: [ano, mes]   # documenta a particao usada no staging do dbt
  chave_unica: [...]          # so no upsert (ON CONFLICT)

conciliacao:                  # opcional; sem 'tipo' e so documentacao
  tipo: total_em_aba
  aba: Total
  coluna_total: visitantes
  campo: visitantes
```

## Como testar uma regra nova

1. Ponha um arquivo de exemplo em `dados_teste/` (kit `SIM_`) ou `dados_teste/amostras_publicas/`.
2. Escreva um teste que chama `identificar_e_ler` + o contrato (ver `tests/test_fontes_publicas_turismo.py`).
3. Rode `uv run pytest`.
