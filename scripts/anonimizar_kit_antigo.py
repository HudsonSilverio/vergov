"""
Converte o kit antigo (dados_teste/uploads/, sem prefixo SIM_) em arquivos
simulados rotulados, em dados_teste/tiradentes/SIM_TIR_<tipo>.csv.

Por que (decisao 017, regra 10 e demo secao 0 regra 2): os CSVs antigos
tinham nomes de empresas e CNPJs que pareciam reais e nomes reais de
atrativos ligados a numeros simulados. Aqui:
- fornecedor vira "Fornecedor Simulado NN Ltda" e o CNPJ vira um numero
  ficticio (raiz 99.9xx.xxx, digitos verificadores validos);
- atrativo da visitacao vira nome generico por tipo ("Museu A", "Igreja B");
- eventos publicos mantem o nome real (permitido pela demo); os numeros
  continuam simulados e o arquivo leva o prefixo SIM_.

Uso (uma vez so):
    uv run python scripts/anonimizar_kit_antigo.py
"""

from __future__ import annotations

import string
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "dados_teste" / "uploads"
DESTINO = RAIZ / "dados_teste" / "tiradentes"

TIPOS = {
    "orcamento_secretaria": "SIM_TIR_orcamento_secretaria.csv",
    "eventos": "SIM_TIR_eventos_antigo.csv",
    "patrimonio": "SIM_TIR_patrimonio.csv",
    "editais_fomento": "SIM_TIR_editais_antigo.csv",
    "visitacao": "SIM_TIR_visitacao_antigo.csv",
    "contratos": "SIM_TIR_contratos.csv",
    "pessoal": "SIM_TIR_pessoal.csv",
}

NOME_GENERICO_TIPO = {
    "museu": "Museu",
    "igreja": "Igreja",
    "monumento": "Monumento",
    "natureza": "Atrativo natural",
    "passeio": "Passeio",
    "gastronomia": "Polo gastronomico",
}


def cnpj_ficticio(numero: int) -> str:
    """CNPJ com raiz 99.9xx.xxx (ficticia) e digitos verificadores validos."""
    base = f"999{numero:05d}0001"
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6, *pesos1]
    d1 = sum(int(a) * b for a, b in zip(base, pesos1, strict=True)) % 11
    d1 = 0 if d1 < 2 else 11 - d1
    d2 = sum(int(a) * b for a, b in zip(base + str(d1), pesos2, strict=True)) % 11
    d2 = 0 if d2 < 2 else 11 - d2
    c = base + f"{d1}{d2}"
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def _ler(tipo: str) -> pd.DataFrame:
    arquivo = next(ORIGEM.glob(f"*_{tipo}.csv"))
    return pd.read_csv(arquivo, sep=";", encoding="utf-8", dtype=str, keep_default_na=False)


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for tipo, nome_saida in TIPOS.items():
        df = _ler(tipo)
        if tipo == "contratos":
            fornecedores = {f: i + 1 for i, f in enumerate(dict.fromkeys(df["fornecedor"]))}
            df["cnpj"] = [cnpj_ficticio(fornecedores[f]) for f in df["fornecedor"]]
            df["fornecedor"] = [
                f"Fornecedor Simulado {fornecedores[f]:02d} Ltda" for f in df["fornecedor"]
            ]
        if tipo == "visitacao":
            contagem: dict[str, int] = {}
            novos: dict[str, str] = {}
            for ponto, tipo_ponto in dict.fromkeys(zip(df["ponto_id"], df["tipo"], strict=True)):
                n = contagem.get(tipo_ponto, 0)
                contagem[tipo_ponto] = n + 1
                base = NOME_GENERICO_TIPO.get(tipo_ponto, "Atrativo")
                novos[ponto] = f"{base} {string.ascii_uppercase[n]}"
            df["nome"] = df["ponto_id"].map(novos)
        df.to_csv(DESTINO / nome_saida, sep=";", index=False, encoding="utf-8")
        print(f"{nome_saida}: {len(df)} linhas")


if __name__ == "__main__":
    main()
