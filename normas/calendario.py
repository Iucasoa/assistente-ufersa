"""Leitura do calendário acadêmico: uma atividade por trecho.

A tabela é lida pelas bordas desenhadas no PDF. A extração automática do
pdfplumber quebra as atividades de duas linhas e perde as seções em 2027.
"""

import re
from pathlib import Path

import pdfplumber

from normas.artigos import Trecho
from normas.catalogo import Documento


def montar_linhas(
    palavras: list[dict], colunas: tuple[float, float],
    bordas_secao: list[float], bordas_atividade: list[float],
) -> list[list[str]]:
    """Agrupa as palavras em [seção, atividade, período], linha por linha da tabela."""
    fim_secao, fim_atividade = colunas

    def meio(p: dict) -> float:
        return (p["top"] + p["bottom"]) / 2

    def texto(de: float, ate: float, coluna: int) -> str:
        def dentro(p: dict) -> bool:
            x = (p["x0"] + p["x1"]) / 2
            return de < meio(p) < ate and coluna == (x > fim_secao) + (x > fim_atividade)

        escolhidas = sorted(filter(dentro, palavras), key=lambda p: (round(p["top"]), p["x0"]))
        return " ".join(p["text"] for p in escolhidas)

    linhas = []
    for topo, base in zip(bordas_atividade, bordas_atividade[1:]):
        atividade, periodo = texto(topo, base, 1), texto(topo, base, 2)
        if atividade or periodo:
            centro = (topo + base) / 2
            faixa = next((f for f in zip(bordas_secao, bordas_secao[1:]) if f[0] < centro < f[1]), None)
            linhas.append([texto(*faixa, 0) if faixa else "", atividade, periodo])
    return linhas


def extrair_linhas(pdf: Path) -> tuple[int, list[list[str]]]:
    """Acha a página com a tabela de atividades e devolve (página, linhas)."""
    with pdfplumber.open(pdf) as aberto:
        for numero, pagina in enumerate(aberto.pages, start=1):
            palavras = pagina.extract_words()
            atividade = next((p for p in palavras if p["text"] == "ATIVIDADE"), None)
            periodo = next((p for p in palavras if p["text"].startswith("DATA/PER")), None)
            if not (atividade and periodo):
                continue

            verticais = [e["x0"] for e in pagina.edges if e["orientation"] == "v"]
            colunas = (
                max(x for x in verticais if x < atividade["x0"]),
                min(x for x in verticais if x > atividade["x1"]),
            )
            tracos = [r for r in pagina.rects + pagina.lines if r["bottom"] - r["top"] < 1.5]

            def bordas(de: float, ate: float) -> list[float]:
                """Traços horizontais que atravessam a coluna inteira."""
                ys = sorted(r["top"] for r in tracos if r["x0"] <= de and r["x1"] >= ate)
                return [y for i, y in enumerate(ys) if i == 0 or y - ys[i - 1] > 2]

            esquerda = min(verticais)
            centro_secao = (esquerda + colunas[0]) / 2
            return numero, montar_linhas(
                palavras, colunas,
                bordas(centro_secao - 20, centro_secao + 20),
                bordas(colunas[0] + 10, colunas[1] - 10),
            )
    raise ValueError(f"{pdf.name}: tabela de atividades não encontrada")


def _nome(secao: str) -> str:
    return secao.capitalize().replace("prograd", "PROGRAD")


def ler_tabela(linhas: list[list[str | None]], doc: Documento, pagina: int = 1) -> list[Trecho]:
    semestre = re.search(r"\d{4}\.\d", doc.titulo)[0]
    registros: list[list[str]] = []
    secao = ""
    for nome, atividade, periodo in linhas:
        if atividade == "ATIVIDADE":
            continue
        secao = " ".join((nome or secao).split())
        if periodo:
            registros.append([secao, atividade or "", periodo])
        elif atividade and registros:
            registros[-1][1] += " " + atividade  # continuação da linha de cima
    return [
        Trecho(doc.id, doc.titulo, "", pagina, f"{semestre} | {_nome(s)} | {a.rstrip('.')}: {p}", doc.url)
        for s, a, p in registros
    ]
