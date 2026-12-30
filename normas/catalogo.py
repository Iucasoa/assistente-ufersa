"""Catálogo: a lista conferida de documentos que o assistente pode usar."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

SITUACOES = {"em vigor", "alterado", "revogado", "em dúvida"}
TIPOS = {"norma", "calendario"}


@dataclass(frozen=True)
class Substituicao:
    """Artigo cujo texto atual está em outra norma, que o alterou."""

    artigo: str
    numero: str
    url: str
    pagina: int
    transcricao: str


@dataclass(frozen=True)
class Documento:
    id: str
    titulo: str
    numero: str
    data: str
    url: str
    tipo: str
    situacao: str
    conferido_por: str = ""
    observacao: str = ""
    transcricao: str = ""
    lacunas_explicadas: dict[int, str] = field(default_factory=dict)
    substituicoes: tuple[Substituicao, ...] = ()


def carregar(caminho: Path) -> list[Documento]:
    with open(caminho, "rb") as arquivo:
        itens = tomllib.load(arquivo).get("documento", [])

    docs, vistos = [], set()
    for item in itens:
        item["lacunas_explicadas"] = {int(n): m for n, m in item.get("lacunas_explicadas", {}).items()}
        item["substituicoes"] = tuple(Substituicao(**s) for s in item.get("substituicoes", []))
        doc = Documento(**item)
        if doc.situacao not in SITUACOES:
            raise ValueError(f"{doc.id}: situacao desconhecida: {doc.situacao!r}")
        if doc.tipo not in TIPOS:
            raise ValueError(f"{doc.id}: tipo desconhecido: {doc.tipo!r}")
        if doc.id in vistos:
            raise ValueError(f"{doc.id}: id repetido no catálogo")
        vistos.add(doc.id)
        docs.append(doc)
    return docs


def vale(doc: Documento) -> bool:
    return doc.situacao in {"em vigor", "alterado"}


def publicaveis(docs: list[Documento]) -> list[Documento]:
    """Só o que está valendo e já foi conferido por uma pessoa."""
    return [d for d in docs if vale(d) and d.conferido_por.strip()]
