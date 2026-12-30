"""PostgreSQL com pgvector: local por padrão, ou o de DATABASE_URL."""

import os
import unicodedata
from collections.abc import Callable
from pathlib import Path

import psycopg

from busca.vetores import partes
from normas.artigos import Trecho

# Fora do projeto: arquivos de banco não combinam com pastas sincronizadas (OneDrive).
PASTA_LOCAL = Path.home() / ".cache" / "assistente-ufersa" / "banco"

ESQUEMA = """
create extension if not exists vector;
create table if not exists trechos (
    id integer generated always as identity primary key,
    doc_id text not null,
    titulo text not null,
    artigo text not null,
    pagina integer not null,
    texto text not null,
    url text not null,
    alterado_por text not null,
    palavras tsvector not null
);
create index if not exists trechos_palavras on trechos using gin (palavras);
create table if not exists partes (
    trecho_id integer not null references trechos on delete cascade,
    vetor vector not null
);
"""


def conectar(url: str | None = None) -> psycopg.Connection:
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        import pgserver

        PASTA_LOCAL.mkdir(parents=True, exist_ok=True)
        url = pgserver.get_server(PASTA_LOCAL).get_uri()
    return psycopg.connect(url)


def criar(conexao: psycopg.Connection) -> None:
    conexao.execute(ESQUEMA)
    conexao.commit()


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))


def em_vetor(numeros: list[float]) -> str:
    return "[" + ",".join(map(str, numeros)) + "]"


def carregar(
    conexao: psycopg.Connection, trechos: list[Trecho], vetorizar: Callable[[list[str]], list[list[float]]]
) -> None:
    """Troca todo o conteúdo do banco. Se algo falhar, o conteúdo anterior continua."""
    pedacos = [(i, parte) for i, t in enumerate(trechos) for parte in partes(t)]
    vetores = vetorizar([parte for _, parte in pedacos])

    with conexao.transaction():
        conexao.execute("delete from trechos")
        ids = []
        for t in trechos:
            texto = f"{t.titulo}\n{t.texto}"
            linha = conexao.execute(
                """insert into trechos (doc_id, titulo, artigo, pagina, texto, url, alterado_por, palavras)
                   values (%s, %s, %s, %s, %s, %s, %s,
                           to_tsvector('portuguese', %s) || to_tsvector('portuguese', %s)) returning id""",
                (t.doc_id, t.titulo, t.artigo, t.pagina, t.texto, t.url, t.alterado_por, texto, sem_acento(texto)),
            ).fetchone()
            ids.append(linha[0])
        with conexao.cursor() as cursor:
            cursor.executemany(
                "insert into partes (trecho_id, vetor) values (%s, %s::vector)",
                [(ids[i], em_vetor(v)) for (i, _), v in zip(pedacos, vetores, strict=True)],
            )
    conexao.commit()
