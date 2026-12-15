"""
Coletor do IEPHA-MG: pontuacao definitiva do ICMS Patrimonio Cultural (PDF).

Baixa o PDF oficial e registra como envio. O leitor de PDF
(vergov/leitor/pdf.py) e a regra regras/publico/iepha/pontuacao_definitiva.yaml
fazem a leitura (decisao 009).

Uso:
    from vergov.publicos.iepha import ColetorIEPHA

    ColetorIEPHA().coletar_pontuacao_definitiva(2027)
"""

from __future__ import annotations

import httpx

from vergov.ingestao.ingestao import registrar_envio

# Endereco por exercicio (o IEPHA publica um PDF por ano). Quando sair o de um
# ano novo, acrescente aqui (endereco de fonte publica, nao regra de municipio).
URLS_PONTUACAO_DEFINITIVA = {
    2027: (
        "https://www.mg.gov.br/system/files/media/iepha/documento_detalhado/2026/"
        "pontuacao_definitiva_exercicio_2027.pdf"
    ),
}


class ColetorIEPHA:
    def __init__(self, cliente: httpx.Client | None = None):
        self.client = cliente or httpx.Client(
            timeout=120.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}
        )

    def coletar_pontuacao_definitiva(self, exercicio: int) -> int | None:
        """Baixa o PDF do exercicio e registra. None se ja coletado."""
        url = URLS_PONTUACAO_DEFINITIVA.get(exercicio)
        if not url:
            raise ValueError(f"Endereco do PDF do exercicio {exercicio} nao cadastrado")
        resposta = self.client.get(url)
        resposta.raise_for_status()
        if not resposta.content.startswith(b"%PDF"):
            raise ValueError(f"O endereco nao devolveu um PDF: {url}")
        resultado = registrar_envio(
            conteudo=resposta.content,
            nome_arquivo=f"iepha_pontuacao_definitiva_{exercicio}.pdf",
            origem="publica",
            fonte="iepha_pontuacao_definitiva",
            enviado_por="coletor_iepha",
        )
        return resultado.envio_id if resultado.novo else None
