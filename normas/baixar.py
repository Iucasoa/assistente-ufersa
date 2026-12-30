"""Baixa os PDFs oficiais. Eles não ficam no repositório."""

from collections.abc import Callable
from pathlib import Path
from urllib.request import Request, urlopen

from normas.catalogo import Documento


def buscar_na_internet(url: str) -> bytes:
    # O site da universidade recusa o identificador padrão do Python.
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as resposta:
        return resposta.read()


def baixar(doc: Documento, pasta: Path, buscar: Callable[[str], bytes] = buscar_na_internet) -> Path:
    destino = pasta / f"{doc.id}.pdf"
    if destino.exists():
        return destino
    conteudo = buscar(doc.url)
    if not conteudo.startswith(b"%PDF"):
        raise ValueError(f"{doc.id}: o link não devolveu um PDF: {doc.url}")
    pasta.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(conteudo)
    return destino
