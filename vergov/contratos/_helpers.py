"""
Helpers compartilhados entre contratos Pydantic.

Funcoes de conversao para lidar com formatos brasileiros
(datas DD/MM/YYYY, booleanos sim/nao, etc).
"""

from datetime import date, datetime


def data_flexivel(v):
    """Converte string de data em diversos formatos para date.

    Aceita:
    - ISO: 2025-01-02
    - BR: 02/01/2025
    - BR com hifen: 02-01-2025
    - date / datetime
    - None ou vazio: retorna None
    """
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if not isinstance(v, str):
        return v

    v = v.strip()
    if not v:
        return None

    # Formato ISO: 2025-01-02
    if len(v) == 10 and v[4] == "-":
        return date.fromisoformat(v)

    # Formato BR: 02/01/2025 ou 02-01-2025
    for sep in ("/", "-"):
        if sep in v:
            partes = v.split(sep)
            if len(partes) == 3 and len(partes[2]) == 4:
                dia, mes, ano = int(partes[0]), int(partes[1]), int(partes[2])
                return date(ano, mes, dia)

    # Ultimo recurso: tenta ISO
    return date.fromisoformat(v)


def str_flexivel(v):
    """Converte valor para string (util para matricula que vem como int do CSV)."""
    if v is None:
        return None
    return str(v)


def float_flexivel(v, padrao: float | None = 0.0) -> float | None:
    """Converte valor numerico aceitando None, vazio e formato brasileiro."""
    if v is None:
        return padrao
    if isinstance(v, str):
        v = v.strip()
        if not v:
            return padrao
        if "," in v:
            v = v.replace(".", "").replace(",", ".")
    return float(v)


def int_flexivel(v, padrao: int | None = 0) -> int | None:
    """Converte valor inteiro aceitando None, vazio e floats como '10.0'."""
    if v is None:
        return padrao
    if isinstance(v, str):
        v = v.strip()
        if not v:
            return padrao
        return int(float(v.replace(",", ".")))
    return int(v)


def bool_flexivel(v) -> bool:
    """Converte booleano aceitando strings brasileiras ('sim', 's', 'true', '1')."""
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip().lower() in ("sim", "true", "1", "s")
    return bool(v)
