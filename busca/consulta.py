"""As três formas de busca: por palavras, por significado e as duas combinadas."""

from dataclasses import dataclass

import psycopg

from busca.banco import em_vetor, sem_acento
from normas.artigos import Trecho

CAMPOS = "t.doc_id, t.titulo, t.artigo, t.pagina, t.texto, t.url, t.alterado_por"
CANDIDATOS = 20
K = 60  # Valor usual da posição recíproca: evita que o 1º lugar de uma busca decida sozinho.


@dataclass(frozen=True)
class Achado:
    trecho: Trecho
    nota: float


def por_palavras(conexao: psycopg.Connection, pergunta: str, limite: int = 5) -> list[Achado]:
    """BM25: palavra rara vale mais, repetir ajuda cada vez menos e texto longo não leva vantagem.

    O ts_rank do PostgreSQL não considera a raridade das palavras. São poucas centenas de
    trechos, então calcular na consulta é rápido.
    """
    linhas = conexao.execute(
        f"""with termos as (
                select lexeme from unnest(to_tsvector('portuguese', %(p)s) || to_tsvector('portuguese', %(sem)s))
            ), geral as (
                select count(*) as total, avg(length(palavras)) as media from trechos
            ), iguais as (
                select t.id, lexeme, cardinality(l.positions) as vezes, length(t.palavras) as tamanho
                from trechos t cross join lateral unnest(t.palavras) l join termos using (lexeme)
            ), pesos as (
                select lexeme, ln(1 + (total - count(*) + 0.5) / (count(*) + 0.5)) as peso
                from iguais, geral group by lexeme, total
            ), notas as (
                select id, sum(peso * vezes * 2.2 / (vezes + 1.2 * (0.25 + 0.75 * tamanho / media))) as nota
                from iguais join pesos using (lexeme), geral group by id
            )
            select {CAMPOS}, nota from notas join trechos t using (id)
            order by nota desc, id limit %(limite)s""",
        {"p": pergunta, "sem": sem_acento(pergunta), "limite": limite},
    ).fetchall()
    return _achados(linhas)


def por_significado(conexao: psycopg.Connection, vetor: list[float], limite: int = 5) -> list[Achado]:
    """A nota do artigo é a da parte mais parecida com a pergunta."""
    linhas = conexao.execute(
        f"""select {CAMPOS}, 1 - min(p.vetor <=> %s::vector) as nota
            from trechos t join partes p on p.trecho_id = t.id
            group by t.id order by nota desc, t.id limit %s""",
        (em_vetor(vetor), limite),
    ).fetchall()
    return _achados(linhas)


def combinada(conexao: psycopg.Connection, pergunta: str, vetor: list[float], limite: int = 5) -> list[Achado]:
    """Soma 1/(K + posição) de cada busca (RRF), sem comparar notas de escalas diferentes."""
    notas: dict[Trecho, float] = {}
    for achados in (por_palavras(conexao, pergunta, CANDIDATOS), por_significado(conexao, vetor, CANDIDATOS)):
        for posicao, achado in enumerate(achados, start=1):
            notas[achado.trecho] = notas.get(achado.trecho, 0) + 1 / (K + posicao)
    melhores = sorted(notas.items(), key=lambda item: -item[1])[:limite]
    return [Achado(trecho, nota) for trecho, nota in melhores]


def _achados(linhas: list[tuple]) -> list[Achado]:
    return [Achado(Trecho(*campos), nota) for *campos, nota in linhas]
