"""Leitura dos PDFs: extrai o texto que vale e tira o que não é norma."""

import re
from pathlib import Path

import pdfplumber

from normas.catalogo import Documento

CPF = re.compile(r"(?:CPF\s*(?:n[º°.]*)?\s*:?\s*)?(?<![\d.])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
ASSINATURA_DIGITAL = re.compile(r"^[A-ZÀ-Ü .]+:\s*\d{11}$")
NUMERO_DE_PAGINA = re.compile(r"^Página \d+ de \d+$")
# O trecho revogado sai por estar riscado; a nota que o acompanha ficaria solta.
NOTA_DE_REVOGADO = re.compile(r"^\(Revogad[oa]\s+pel[^)]*\)[ \t]*\n?", re.MULTILINE)
LINHAS_DE_CABECALHO = 5


def sem_riscado(letras: list[dict], linhas: list[dict]) -> list[dict]:
    """Tira as letras riscadas.

    As resoluções atualizadas mantêm a redação antiga, riscada, ao lado da nova.
    O risco passa pelo meio da letra; o sublinhado dos links passa por baixo.
    """
    finas = [r for r in linhas if r["bottom"] - r["top"] < 2 and r["x1"] - r["x0"] > 3]

    def riscada(letra: dict) -> bool:
        altura = letra["bottom"] - letra["top"]
        centro = (letra["x0"] + letra["x1"]) / 2
        return any(
            r["x0"] <= centro <= r["x1"]
            and 0.35 < ((r["top"] + r["bottom"]) / 2 - letra["top"]) / altura < 0.7
            for r in finas
        )

    return [c for c in letras if not riscada(c)]


def ler_paginas(pdf: Path) -> list[str]:
    paginas = []
    with pdfplumber.open(pdf) as aberto:
        for pagina in aberto.pages:
            ficam = {id(c) for c in sem_riscado(pagina.chars, pagina.rects + pagina.lines)}
            riscadas = {(c["x0"], c["top"], c["text"]) for c in pagina.chars if id(c) not in ficam}
            valida = pagina.filter(lambda o: (o.get("x0"), o.get("top"), o.get("text")) not in riscadas)
            paginas.append(valida.extract_text() or "")
    return paginas


def paginas_da_transcricao(texto: str) -> list[str]:
    """Separa uma transcrição pelas marcas <!-- pagina N -->."""
    return [p.strip() for p in re.split(r"<!-- pagina \d+ -->", texto) if p.strip()]


def limpar(paginas: list[str]) -> list[str]:
    """Tira cabeçalho repetido, número de página e CPF."""
    por_pagina = [p.splitlines() for p in paginas]
    inicios = [set(linhas[:LINHAS_DE_CABECALHO]) for linhas in por_pagina]
    repetidas = {l for i, a in enumerate(inicios) for b in inicios[i + 1:] for l in a & b}

    limpas = []
    for linhas in por_pagina:
        while linhas and linhas[0] in repetidas:
            linhas = linhas[1:]
        uteis = (CPF.sub("", l).strip() for l in linhas if not ASSINATURA_DIGITAL.match(l.strip()))
        texto = "\n".join(l for l in uteis if l and not NUMERO_DE_PAGINA.match(l))
        limpas.append(NOTA_DE_REVOGADO.sub("", texto))
    return limpas


def conferir_numero(doc: Documento, paginas: list[str]) -> None:
    """Garante que o PDF é o do catálogo, olhando só o título e não as citações."""
    linhas = paginas[0].splitlines()
    inicio = next(
        (i for i, l in enumerate(linhas) if re.match(r"(RESOLUÇÃO|INSTRUÇÃO NORMATIVA|Calendário)", l)), None
    )
    titulo = " ".join(linhas[inicio:inicio + 2]) if inicio is not None else ""
    if doc.tipo == "calendario" or "/" not in doc.numero:
        confere = doc.numero in titulo
    else:
        numero, ano = doc.numero.split("/")
        padrao = rf"\bn[º°o.]*\s*0*{int(numero)}\s*(/|,[^,]*?\b)\s*{ano}\b"
        confere = re.search(padrao, titulo, re.IGNORECASE) is not None
    if not confere:
        raise ValueError(f"{doc.id}: esperava a norma {doc.numero}, mas o título do PDF é {titulo!r}")
