"""Os calendários repetem as mesmas atividades. Aqui se escolhe a data que interessa."""

import re
from calendar import monthrange
from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from busca.texto import sem_acento
from normas.artigos import Trecho

MESES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
SEMESTRE = re.compile(r"\b(20\d\d)[./]([12])\b")


def fim(periodo: str) -> date | None:
    """Último dia de "25/01 a 05/02/2027" ou de "novembro/2026"."""
    if dias := re.findall(r"(\d{2})/(\d{2})/(\d{4})", periodo):
        dia, mes, ano = map(int, dias[-1])
        return date(ano, mes, dia)
    if meses := re.findall(rf"({'|'.join(MESES)})/(\d{{4}})", sem_acento(periodo).lower()):
        mes, ano = MESES.index(meses[-1][0]) + 1, int(meses[-1][1])
        return date(ano, mes, monthrange(ano, mes)[1])
    return None


def fora_de_hora(trechos: Iterable[Trecho], pergunta: str, hoje: date) -> set[Trecho]:
    """Atividades de calendário que não devem aparecer.

    Se a pergunta cita um semestre, sai o que é de outro. Senão, de cada atividade fica só
    a próxima data; se todas já passaram, a mais recente.
    """
    calendario = [t for t in trechos if not t.artigo]
    citados = {".".join(partes) for partes in SEMESTRE.findall(pergunta)}
    if citados:
        return {t for t in calendario if t.texto.split(" | ")[0] not in citados}

    grupos = defaultdict(list)
    for t in calendario:
        nome, periodo = t.texto.split(" | ")[-1].rsplit(": ", 1)
        if ultimo_dia := fim(periodo):
            grupos[_chave(nome)].append((ultimo_dia, t))

    fora = set()
    for datas in grupos.values():
        datas.sort(key=lambda item: item[0])
        fica = next((t for dia, t in datas if dia >= hoje), datas[-1][1])
        fora |= {t for _, t in datas if t != fica}
    return fora


def _chave(nome: str) -> str:
    return re.sub(r"[\W_]", "", sem_acento(SEMESTRE.sub("", nome)).lower())
