"""
Prepara o banco num comando so (banco novo ou existente):

    1. migracoes SQL numeradas (esquemas, tabelas, papeis)
    2. dbt build (seeds, modelos e testes: tratada -> pronta)
    3. views das secretarias (sec_*), que dependem do dbt (decisao 012)

Uso:
    uv run python -m vergov.banco.preparar
    uv run task preparar
"""

from __future__ import annotations

import sys

from vergov.banco.migrar import aplicar
from vergov.processador.processador import atualizar_camadas


def preparar() -> bool:
    print("1/3 Migracoes")
    aplicar()
    print("2/3 e 3/3 dbt build + views das secretarias")
    ok, resumo = atualizar_camadas()
    print(f"  {resumo.strip()}")
    print("Banco pronto." if ok else "Banco preparado, mas o dbt build teve falhas (veja acima).")
    return ok


if __name__ == "__main__":
    sys.exit(0 if preparar() else 1)
