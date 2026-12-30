"""Mede se o artigo certo aparece entre os primeiros resultados."""

import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from normas.artigos import Trecho


@dataclass(frozen=True)
class Pergunta:
    texto: str
    esperado: tuple[str, ...]  # "documento#artigo"; vazio quando as normas não respondem


@dataclass(frozen=True)
class Medida:
    acertos: int
    total: int
    mrr: float  # Média de 1/posição: 1,0 quer dizer sempre em primeiro lugar.
    posicoes: dict[str, int | None]


def _e(trecho: Trecho, esperado: str) -> bool:
    doc_id, _, nome = esperado.partition("#")
    if trecho.doc_id != doc_id:
        return False
    if trecho.artigo:
        return trecho.artigo == nome
    return trecho.texto.split(" | ")[-1].startswith(f"{nome}:")


def carregar_perguntas(arquivo: Path, trechos: list[Trecho]) -> list[Pergunta]:
    dados = tomllib.loads(arquivo.read_text(encoding="utf-8"))
    perguntas = [Pergunta(p["texto"], tuple(p["esperado"])) for p in dados["pergunta"]]
    for pergunta in perguntas:
        for esperado in pergunta.esperado:
            if not any(_e(t, esperado) for t in trechos):
                raise ValueError(f"{pergunta.texto!r} espera {esperado}, que não existe nas normas")
    return perguntas


def posicao(pergunta: Pergunta, trechos: list[Trecho]) -> int | None:
    for i, trecho in enumerate(trechos, start=1):
        if any(_e(trecho, e) for e in pergunta.esperado):
            return i
    return None


def medir(perguntas: list[Pergunta], buscar: Callable[[str], list[Trecho]]) -> Medida:
    """Perguntas sem resposta nas normas ficam de fora: servem para a parte 3."""
    posicoes = {p.texto: posicao(p, buscar(p.texto)) for p in perguntas if p.esperado}
    achadas = [p for p in posicoes.values() if p]
    total = len(posicoes)
    return Medida(len(achadas), total, sum(1 / p for p in achadas) / total if total else 0.0, posicoes)
