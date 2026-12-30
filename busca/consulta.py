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
    """Basta uma palavra em comum; quem tem mais palavras vem antes."""
    linhas = conexao.execute(
        f"""with consulta as (
                select string_agg(quote_literal(lexeme), ' | ')::tsquery as q
                from unnest(to_tsvector('portuguese', %s) || to_tsvector('portuguese', %s))
            )
            select {CAMPOS}, ts_rank(t.palavras, q, 1) as nota
            from trechos t, consulta where t.palavras @@ q
            order by nota desc, t.id limit %s""",
        (pergunta, sem_acento(pergunta), limite),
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
