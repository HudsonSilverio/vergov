"""
Helpers compartilhados entre contratos Pydantic.

Conversoes para os formatos que aparecem em arquivos brasileiros:
datas DD/MM/AAAA, numeros "1.234,56", "R$ 1.234", booleanos sim/nao.
"""

import re
from datetime import date, datetime

_MESES = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
}


def data_flexivel(v):
    """Converte data em varios formatos para date.

    Aceita: 2025-01-02, 02/01/2025, 02-01-2025, 02.01.2025, 02/01/25,
    2025/01/02, 20250102, "02 jan 2025", date/datetime. Vazio -> None.
    """
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, int | float):
        texto = str(int(v))
    elif isinstance(v, str):
        texto = v.strip()
    else:
        return v
    if not texto:
        return None

    # ISO com hora: 2025-01-02T00:00:00 ou 2025-01-02 00:00:00
    texto = texto.split("T")[0].split(" ")[0] if re.match(r"^\d{4}-\d{2}-\d{2}", texto) else texto

    # Ano primeiro: 2025-01-02 ou 2025/01/02
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", texto)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))

    # Dia primeiro: 02/01/2025, 02-01-2025, 02.01.2025, 02/01/25
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})", texto)
    if m:
        ano = int(m[3])
        ano = ano + 2000 if ano < 100 else ano
        return date(ano, int(m[2]), int(m[1]))

    # Compacto: 20250102
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", texto)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))

    # Por extenso: "02 jan 2025" ou "2 de janeiro de 2025"
    m = re.fullmatch(
        r"(\d{1,2})(?:\s+de)?\s+([a-zA-Zç]{3})[a-zA-Zç]*(?:\s+de)?\s+(\d{4})", texto.lower()
    )
    if m and m[2] in _MESES:
        return date(int(m[3]), _MESES[m[2]], int(m[1]))

    raise ValueError(f"Data em formato nao reconhecido: {v!r}")


def str_flexivel(v):
    """Converte valor para string (util para matricula que vem como int do CSV)."""
    if v is None:
        return None
    return str(v)


def _limpar_numero(texto: str) -> str:
    """'R$ 1.234,56' -> '1234.56'; '1.234' -> '1234'; '12,5%' -> '12.5'."""
    texto = re.sub(r"[R$\s%]", "", texto)
    negativo = texto.startswith("(") and texto.endswith(")")
    texto = texto.strip("()")
    if "," in texto:
        # Padrao brasileiro: ponto e milhar, virgula e decimal.
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?[1-9]\d{0,2}(\.\d{3})+", texto):
        # So pontos em grupos de 3 ("1.234.567"): separador de milhar.
        # "0.125" nao entra aqui: e decimal.
        texto = texto.replace(".", "")
    return f"-{texto}" if negativo else texto


def float_flexivel(v, padrao: float | None = 0.0) -> float | None:
    """Converte numero aceitando None, vazio, 'R$' e formato brasileiro."""
    if v is None:
        return padrao
    if isinstance(v, str):
        v = v.strip()
        if not v or v in ("-", "--"):
            return padrao
        return float(_limpar_numero(v))
    return float(v)


def int_flexivel(v, padrao: int | None = 0) -> int | None:
    """Converte inteiro aceitando None, vazio, '1.234' (milhar) e '10.0'."""
    numero = float_flexivel(v, None)
    if numero is None:
        return padrao
    if numero != int(numero):
        raise ValueError(f"Esperado numero inteiro, recebeu: {v!r}")
    return int(numero)


def bool_flexivel(v) -> bool:
    """Converte booleano aceitando strings brasileiras ('sim', 's', 'true', '1')."""
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip().lower() in ("sim", "true", "1", "s")
    return bool(v)
