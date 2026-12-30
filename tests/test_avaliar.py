import pytest

from busca.avaliar import Pergunta, carregar_perguntas, medir, posicao
from normas.artigos import Trecho


def t(doc_id, artigo="", texto=""):
    return Trecho(doc_id, "T", artigo, 1, texto, "u")


def test_posicao_do_artigo_esperado():
    p = Pergunta("?", ("a#2", "b#1"))
    assert posicao(p, [t("a", "1"), t("b", "1"), t("a", "2")]) == 2


def test_no_calendario_o_esperado_e_o_nome_da_atividade():
    p = Pergunta("?", ("cal#Exames finais",))
    assert posicao(p, [t("cal", texto="2026.2 | Aulas: 1"), t("cal", texto="2026.2 | Exames finais: 2")]) == 2


def test_nao_achou():
    assert posicao(Pergunta("?", ("a#2",)), [t("a", "1")]) is None


def test_medidas():
    perguntas = [Pergunta("x", ("a#1",)), Pergunta("y", ("a#2",)), Pergunta("z", ("a#3",)), Pergunta("fora", ())]
    achados = [t("a", "1"), t("a", "2")]
    m = medir(perguntas, lambda texto: achados)
    assert (m.acertos, m.total) == (2, 3)
    assert m.mrr == pytest.approx((1 + 0.5 + 0) / 3)


def test_esperado_que_nao_existe_nas_normas_da_erro(tmp_path):
    arquivo = tmp_path / "p.toml"
    arquivo.write_text('[[pergunta]]\ntexto = "?"\nesperado = ["a#99"]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="a#99"):
        carregar_perguntas(arquivo, [t("a", "1")])
