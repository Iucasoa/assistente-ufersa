from normas.calendario import ler_tabela, montar_linhas


def test_junta_atividade_quebrada_em_duas_linhas(doc):
    linhas = [["MATRÍCULA", "Matrícula das engenharias e áreas", "23 e 24/07/2026"], [None, "afins", None]]
    t = ler_tabela(linhas, doc(titulo="Calendário 2026.2"))
    assert len(t) == 1
    assert "engenharias e áreas afins: 23 e 24/07/2026" in t[0].texto


def test_secao_vale_para_as_linhas_seguintes(doc):
    linhas = [["MATRÍCULA", "A", "01/07/2026"], [None, "B", "02/07/2026"]]
    t = ler_tabela(linhas, doc(titulo="Calendário 2026.2"))
    assert t[1].texto == "2026.2 | Matrícula | B: 02/07/2026"


def test_cabecalho_da_tabela_nao_vira_atividade(doc):
    linhas = [["", "ATIVIDADE", "DATA/PERÍODO"], ["PERÍODO LETIVO", "Início", "03/08/2026"]]
    assert len(ler_tabela(linhas, doc(titulo="Calendário 2026.2"))) == 1


def palavra(texto, x, y):
    return {"text": texto, "x0": x, "x1": x + 10, "top": y, "bottom": y + 8}


def test_monta_linhas_pelas_bordas():
    """A seção fica no meio de várias linhas e a data pode encostar na borda de baixo."""
    palavras = [
        palavra("MATRÍCULA", 10, 26),
        palavra("Ajuste", 120, 12), palavra("(Veteranos)", 140, 12), palavra("05/08", 320, 21),
        palavra("Aluno", 120, 32), palavra("especial", 120, 42), palavra("06/08", 320, 37),
        palavra("LETIVO", 10, 56), palavra("Início", 120, 56), palavra("07/08", 320, 56),
    ]
    linhas = montar_linhas(
        palavras, colunas=(100, 300), bordas_secao=[10, 50, 70], bordas_atividade=[10, 28, 50, 70]
    )
    assert linhas == [
        ["MATRÍCULA", "Ajuste (Veteranos)", "05/08"],
        ["MATRÍCULA", "Aluno especial", "06/08"],
        ["LETIVO", "Início", "07/08"],
    ]


def test_ponto_final_e_sigla(doc):
    linhas = [["EDITAIS PELA PROGRAD", "Aprovação do Colegiado.", "junho/2027"]]
    t = ler_tabela(linhas, doc(titulo="Calendário 2027.1"))
    assert t[0].texto == "2027.1 | Editais pela PROGRAD | Aprovação do Colegiado: junho/2027"
