# Indicadores legais — VerGov v1

Cada indicador vira um modelo dbt documentado com o mesmo nome.

## educacao_25
- **Nome:** Minimo constitucional em Educacao
- **Formula:** despesa_educacao / receita_impostos_transferencias
- **Limite:** >= 25% (Art. 212 da Constituicao)
- **Fonte:** RREO Anexo 08 (SICONFI)
- **Semaforo:** verde >= 26%, amarelo 25-26%, vermelho < 25%
- **Periodicidade:** bimestral

## saude_15
- **Nome:** Minimo constitucional em Saude
- **Formula:** despesa_saude / receita_impostos_transferencias
- **Limite:** >= 15% (LC 141/2012)
- **Fonte:** RREO Anexo 12 (SICONFI)
- **Semaforo:** verde >= 16%, amarelo 15-16%, vermelho < 15%
- **Periodicidade:** bimestral

## pessoal_rcl
- **Nome:** Despesa com pessoal sobre RCL
- **Formula:** despesa_pessoal / receita_corrente_liquida
- **Limite:** <= 54% (limite prudencial LRF, Art. 22)
- **Fonte:** RGF Anexo 01 (SICONFI)
- **Semaforo:** verde <= 48%, amarelo 48-54%, vermelho > 54%
- **Periodicidade:** quadrimestral
