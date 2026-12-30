"""Divisão das normas em trechos: um artigo, com seus parágrafos e incisos, por trecho."""

import re
from dataclasses import dataclass, replace
from pathlib import Path

from normas.catalogo import Documento

ARTIGO = re.compile(r"^Art\s*\.?\s*(\d+)\s*(?:[º°ª]|o\b)?\s*(?![\d,])")
TITULO = re.compile(r"^(T[ÍI]TULO|CAP[ÍI]TULO|SE[ÇC][ÃA]O|SUBSE[ÇC][ÃA]O)\s+([IVXLC]+|\d+)\b", re.IGNORECASE)
NOVA_LINHA = re.compile(r"^(§|Parágrafo [úu]nico|[IVXLC]+\s*[-–—.]|[a-z]\)|\d+\s*[-–)]\s)", re.IGNORECASE)
LOCAL_E_DATA = re.compile(r"^Mossoró\b.*\d{4}")
NOME_EM_MAIUSCULAS = re.compile(r"^[A-ZÀ-Ü]{2,}( [A-ZÀ-Ü]+)+$")
SALTO_MAXIMO = 3  # um número muito à frente é citação de outra norma, não um artigo novo


@dataclass(frozen=True)
class Trecho:
    doc_id: str
    titulo: str
    artigo: str
    pagina: int
    texto: str
    url: str
    alterado_por: str = ""


def dividir(doc: Documento, paginas: list[str]) -> list[Trecho]:
    artigos: list[tuple[str, int, list[str]]] = []
    anterior, anexo, em_titulo, aspas = 0, "", False, 0

    for pagina, texto in enumerate(paginas, start=1):
        for linha in texto.splitlines():
            marca = ARTIGO.match(linha) if aspas == 0 else None
            if marca:
                numero = int(marca[1])
                if numero == 1 and anterior >= 1:
                    _tirar_assinatura(artigos[-1][2])
                    anexo, anterior = " (anexo)", 0
                if anterior < numero <= anterior + SALTO_MAXIMO:
                    artigos.append((f"{numero}{anexo}", pagina, []))
                    anterior, em_titulo = numero, False
            elif aspas == 0 and TITULO.match(linha):
                em_titulo = True
            aspas = max(0, aspas + linha.count("“") - linha.count("”"))
            if artigos and not em_titulo:
                artigos[-1][2].append(linha)

    if artigos:
        _tirar_assinatura(artigos[-1][2])
    return [
        Trecho(doc.id, doc.titulo, artigo, pagina, _juntar(linhas), doc.url)
        for artigo, pagina, linhas in artigos
    ]


def _juntar(linhas: list[str]) -> str:
    texto = ""
    for linha in linhas:
        if not texto:
            texto = linha
        elif NOVA_LINHA.match(linha):
            texto += "\n" + linha
        elif re.search(r"\w-$", texto):
            texto += linha
        else:
            texto += " " + linha
    return texto


def _tirar_assinatura(linhas: list[str]) -> None:
    for i, linha in enumerate(linhas):
        if LOCAL_E_DATA.match(linha) or NOME_EM_MAIUSCULAS.match(linha):
            del linhas[i:]
            break
    while len(linhas) > 1 and not re.search(r"[.;:)”]$", linhas[-1]):
        linhas.pop()


def lacunas(trechos: list[Trecho]) -> list[int]:
    """Números que faltam na sequência de artigos, na norma e no anexo."""
    faltam = []
    for em_anexo in (False, True):
        numeros = {int(t.artigo.split()[0]) for t in trechos if t.artigo.endswith("(anexo)") == em_anexo}
        faltam += sorted(set(range(1, max(numeros, default=0) + 1)) - numeros)
    return faltam


def aplicar_substituicoes(doc: Documento, trechos: list[Trecho], pasta: Path) -> list[Trecho]:
    """Troca o texto dos artigos alterados pelo atual, com a fonte da alteração."""
    novos = list(trechos)
    for s in doc.substituicoes:
        posicao = next((i for i, t in enumerate(novos) if t.artigo == s.artigo), None)
        if posicao is None:
            raise ValueError(f"{doc.id}: o art. {s.artigo} não foi encontrado para substituir")
        texto = (pasta / s.transcricao).read_text(encoding="utf-8").strip()
        novos[posicao] = replace(
            novos[posicao], texto=texto, url=s.url, pagina=s.pagina, alterado_por=s.numero
        )
    return novos
