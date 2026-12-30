"""Transforma textos em vetores, com um modelo que roda no próprio computador."""

import re

from normas.artigos import Trecho

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def partes(trecho: Trecho, maximo: int = 450) -> list[str]:
    """Divide um artigo longo, porque o modelo ignora o que passa do limite dele."""
    pedacos, atual = [], ""
    for paragrafo in trecho.texto.split("\n"):
        for pedaco in _quebrar(paragrafo, maximo):
            if atual and len(atual) + 1 + len(pedaco) > maximo:
                pedacos.append(atual)
                atual = pedaco
            else:
                atual = f"{atual} {pedaco}".strip()
    if atual:
        pedacos.append(atual)
    return [f"{trecho.titulo}. {p}" for p in pedacos]


def _quebrar(texto: str, maximo: int) -> list[str]:
    linhas = [""]
    for palavra in texto.split():
        if linhas[-1] and len(linhas[-1]) + 1 + len(palavra) > maximo:
            linhas.append(palavra)
        else:
            linhas[-1] = f"{linhas[-1]} {palavra}".strip()
    return linhas


class Vetorizador:
    def __init__(self, modelo: str = MODELO):
        from fastembed import TextEmbedding

        self.modelo = modelo
        self._motor = TextEmbedding(modelo)
        # Os modelos E5 foram treinados com estes prefixos.
        self._prefixos = ("passage: ", "query: ") if re.search(r"\be5\b", modelo) else ("", "")

    def documentos(self, textos: list[str]) -> list[list[float]]:
        return self._gerar([self._prefixos[0] + t for t in textos])

    def pergunta(self, texto: str) -> list[float]:
        return self._gerar([self._prefixos[1] + texto])[0]

    def _gerar(self, textos: list[str]) -> list[list[float]]:
        return [v.tolist() for v in self._motor.embed(textos, batch_size=16)]
