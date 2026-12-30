from datetime import date

import pytest

from busca.semestre import fim, fora_de_hora
from normas.artigos import Trecho

HOJE = date(2026, 12, 30)


def atividade(semestre, nome, periodo, secao="Período letivo"):
    return Trecho("cal-" + semestre, "Calendário", "", 1, f"{semestre} | {secao} | {nome}: {periodo}", "u")


AULAS = [
    atividade("2026.2", "Início das aulas", "10/08/2026"),
    atividade("2027.1", "Início das aulas", "08/03/2027"),
    atividade("2027.2", "Início das aulas", "09/08/2027"),
]
NORMA = Trecho("n", "Norma", "1", 1, "Art. 1º Vale desde 2020.1.", "u")


def restam(trechos, pergunta="quando?", hoje=HOJE):
    fora = fora_de_hora(trechos, pergunta, hoje)
    return [t for t in trechos if t not in fora]


@pytest.mark.parametrize("periodo, esperado", [
    ("10/08/2026", date(2026, 8, 10)),
    ("Até 02/10/2026", date(2026, 10, 2)),
    ("25/01 a 05/02/2027", date(2027, 2, 5)),
    ("Novembro/2027", date(2027, 11, 30)),
    ("março/2027", date(2027, 3, 31)),
    ("a definir", None),
])
def test_ultimo_dia_do_periodo(periodo, esperado):
    assert fim(periodo) == esperado


def test_fica_a_proxima_data():
    assert restam(AULAS) == [AULAS[1]]


def test_o_ultimo_dia_do_prazo_ainda_vale():
    assert restam(AULAS, hoje=date(2026, 8, 10)) == [AULAS[0]]


def test_cada_atividade_tem_a_sua_proxima_data():
    colacao = [
        atividade("2026.2", "Colação de grau", "25/01 a 05/02/2027"),
        atividade("2027.1", "Colação de grau", "23/08 a 10/09/2027"),
    ]
    assert restam(AULAS + colacao) == [AULAS[1], colacao[0]]


def test_se_tudo_ja_passou_fica_a_mais_recente():
    assert restam(AULAS, hoje=date(2030, 1, 1)) == [AULAS[2]]


def test_semestre_citado_na_pergunta_vale_mais_que_a_data():
    assert restam(AULAS, "quando começaram as aulas de 2026.2?") == [AULAS[0]]
    assert restam(AULAS, "aulas de 2026/2 e 2027.2") == [AULAS[0], AULAS[2]]


def test_semestre_sem_calendario_nao_devolve_outro():
    assert restam([*AULAS, NORMA], "aulas de 2031.1") == [NORMA]


def test_diferencas_pequenas_no_nome_nao_separam_a_atividade():
    turmas = [
        atividade("2026.2", "Turmas de férias pelos discentes as coordenações 2026.2", "20 a 23/10/2026"),
        atividade("2027.1", "Turmas de férias pelos discentes às coordenações 2027.1", "07 a 11/06/2027"),
        atividade("2027.2", "Turmas de férias pelos discentes às coordenações", "10 a 17/11/2027"),
    ]
    assert restam(turmas) == [turmas[1]]


def test_norma_e_periodo_sem_data_ficam():
    sem_data = atividade("2027.1", "Edital", "a definir")
    assert restam([NORMA, sem_data]) == [NORMA, sem_data]
