"""
Contrato Pydantic: Boletim de Ocupacao Hoteleira (BOH).

Uma linha por pousada por mes. O ano e o mes vem do nome do arquivo
(SIM_TIR_TUR_boh_AAAA-MM.xlsx), lidos pela regra YAML.

Regras do dado:
- UHs ocupadas (dias uteis ou fim de semana) acima das disponiveis e erro:
  a linha vai para rejeicoes com o motivo (padrao T1 da demo).
- Fim de semana vazio NAO e erro: entra como None e vira aviso de qualidade
  no dbt (padrao T8).
"""

from pydantic import BaseModel, field_validator, model_validator

from vergov.contratos._helpers import float_flexivel, int_flexivel


class OcupacaoHoteleira(BaseModel):
    """Ocupacao mensal de uma pousada/hotel."""

    ano: int
    mes: int
    pousada: str
    uh_disponiveis: int
    uh_ocupadas_uteis: int = 0
    uh_ocupadas_fds: int | None = None
    diarias_vendidas: int | None = None
    hospedes: int | None = None
    receita_hospedagem: float | None = None
    uf_origem_principal: str | None = None

    @field_validator("ano", "mes", "uh_disponiveis", "uh_ocupadas_uteis", mode="before")
    @classmethod
    def inteiro_obrigatorio(cls, v):
        valor = int_flexivel(v, None)
        if valor is None:
            raise ValueError("Campo obrigatorio vazio")
        return valor

    @field_validator("uh_ocupadas_fds", "diarias_vendidas", "hospedes", mode="before")
    @classmethod
    def inteiro_opcional(cls, v):
        return int_flexivel(v, None)

    @field_validator("receita_hospedagem", mode="before")
    @classmethod
    def valor_numerico(cls, v):
        return float_flexivel(v, None)

    @field_validator("mes")
    @classmethod
    def mes_valido(cls, v):
        if not 1 <= v <= 12:
            raise ValueError(f"Mes deve ser 1-12, recebeu: {v}")
        return v

    @field_validator("uh_disponiveis")
    @classmethod
    def disponiveis_positivo(cls, v):
        if v <= 0:
            raise ValueError("UHs disponiveis deve ser maior que zero")
        return v

    @model_validator(mode="after")
    def ocupacao_ate_100(self):
        for campo in ("uh_ocupadas_uteis", "uh_ocupadas_fds"):
            ocupadas = getattr(self, campo)
            if ocupadas is not None and ocupadas > self.uh_disponiveis:
                raise ValueError(
                    f"Ocupacao acima de 100%: {campo}={ocupadas} maior que "
                    f"uh_disponiveis={self.uh_disponiveis}"
                )
        return self
