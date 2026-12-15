"""
Contrato Pydantic: prestador de servico turistico cadastrado no Cadastur (MTur).

So pessoa juridica (decisao 007): o conjunto de guias de turismo nao e coletado.
O leitor so passa atividade, CNPJ, municipio, UF, situacoes, tipo, UHs e leitos
(somente_colunas_mapeadas): nome, endereco, telefone e e-mail nunca entram.

A data de referencia e o ultimo dia do trimestre do arquivo
(ex.: '2026T3' -> 2026-09-30), tirada do nome do arquivo pelo leitor.
"""

import re
from datetime import date

from pydantic import BaseModel, field_validator, model_validator

from vergov.contratos._helpers import int_flexivel

_FIM_TRIMESTRE = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}


class OfertaCadastur(BaseModel):
    """Um prestador cadastrado num trimestre."""

    trimestre: str  # ex.: '2026T3'
    data_referencia: date | None = None
    atividade: str
    cnpj: str
    uf: str
    municipio: str
    situacao_cadastral: str | None = None
    situacao_atividade: str | None = None
    tipo_estabelecimento: str | None = None
    tipo_hospedagem: str | None = None
    unidades_habitacionais: int | None = None
    leitos: int | None = None

    @field_validator("cnpj", mode="before")
    @classmethod
    def cnpj_14_digitos(cls, v):
        digitos = re.sub(r"\D", "", str(v or ""))
        if len(digitos) < 14:
            digitos = digitos.zfill(14)
        if len(digitos) != 14:
            raise ValueError(f"CNPJ invalido: {v!r}")
        return digitos

    @field_validator("uf", mode="before")
    @classmethod
    def uf_sigla(cls, v):
        texto = str(v or "").strip().upper()
        if len(texto) != 2:
            raise ValueError(f"UF invalida: {v!r}")
        return texto

    @field_validator("atividade", "municipio", mode="before")
    @classmethod
    def texto_obrigatorio(cls, v):
        texto = " ".join(str(v or "").split())
        if not texto:
            raise ValueError("Campo obrigatorio vazio")
        return texto

    @field_validator("unidades_habitacionais", "leitos", mode="before")
    @classmethod
    def inteiro_opcional(cls, v):
        if isinstance(v, str) and v.strip() in ("", "-"):
            return None
        return int_flexivel(v, None)

    @field_validator(
        "situacao_cadastral",
        "situacao_atividade",
        "tipo_estabelecimento",
        "tipo_hospedagem",
        mode="before",
    )
    @classmethod
    def texto_opcional(cls, v):
        texto = " ".join(str(v).split()) if v is not None else ""
        return None if texto in ("", "-") else texto

    @model_validator(mode="after")
    def data_do_trimestre(self):
        encontrado = re.fullmatch(r"(\d{4})T([1-4])", self.trimestre)
        if not encontrado:
            raise ValueError(f"Trimestre invalido: {self.trimestre!r}")
        ano, tri = int(encontrado[1]), int(encontrado[2])
        mes, dia = _FIM_TRIMESTRE[tri]
        self.data_referencia = date(ano, mes, dia)
        return self
