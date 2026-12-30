import json

import pytest

from normas.artigos import Trecho
from normas.preparar import executar


def trechos_de(doc, textos=("Art. 1º A.", "Art. 2º B.")):
    return [Trecho(doc.id, doc.titulo, str(i), i, t, doc.url) for i, t in enumerate(textos, start=1)]


def ids(caminho):
    return {json.loads(l)["doc_id"] for l in caminho.read_text(encoding="utf-8").splitlines()}


def test_revogada_nao_aparece_na_saida(doc, tmp_path):
    docs = [doc(id="vale"), doc(id="velha", situacao="revogado")]
    assert executar(docs, tmp_path, trechos_de) == 0
    assert ids(tmp_path / "trechos.jsonl") == {"vale"}


def test_previa_nao_grava_no_arquivo_final(doc, tmp_path):
    docs = [doc(id="sem-conferir", conferido_por=""), doc(id="duvida", situacao="em dúvida", conferido_por="")]
    assert executar(docs, tmp_path, trechos_de, previa=True) == 0
    assert ids(tmp_path / "previa.jsonl") == {"sem-conferir"}
    assert not (tmp_path / "trechos.jsonl").exists()


def test_amostra_repete_com_a_mesma_semente(doc, tmp_path):
    def muitos(d):
        return trechos_de(d, [f"Art. {i}º Texto {i}." for i in range(1, 101)])

    executar([doc()], tmp_path, muitos, amostra=5)
    primeira = (tmp_path / "amostra.md").read_text(encoding="utf-8")
    executar([doc()], tmp_path, muitos, amostra=5)
    assert (tmp_path / "amostra.md").read_text(encoding="utf-8") == primeira
    assert primeira.count("- [ ]") == 5
    assert "https://exemplo.br/norma.pdf#page=" in primeira


def com_erro(d):
    raise ValueError("PDF trocado")


@pytest.mark.parametrize("processar, aviso", [
    (com_erro, "PDF trocado"),
    (lambda d: [], "nenhum trecho"),
    (lambda d: [trechos_de(d)[1]], "faltam os artigos [1]"),
    (lambda d: trechos_de(d, ["Art. 1º CPF 123.456.789-01."]), "CPF"),
])
def test_problema_impede_a_gravacao(doc, tmp_path, capsys, processar, aviso):
    assert executar([doc()], tmp_path, processar) == 1
    assert not (tmp_path / "trechos.jsonl").exists()
    assert aviso in capsys.readouterr().out


def test_lacuna_explicada_nao_e_problema(doc, tmp_path):
    d = doc(lacunas_explicadas={1: "O original começa no 2."})
    assert executar([d], tmp_path, lambda d: [trechos_de(d)[1]]) == 0


def test_mostra_por_que_a_norma_ficou_fora(doc, tmp_path, capsys):
    executar([doc(id="x", conferido_por=""), doc(id="y", situacao="revogado")], tmp_path, trechos_de)
    saida = capsys.readouterr().out
    assert "falta conferir" in saida and "revogado" in saida
