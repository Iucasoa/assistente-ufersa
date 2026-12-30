from pathlib import Path

import pytest

from normas.catalogo import carregar, publicaveis

CATALOGO_REAL = Path(__file__).parent.parent / "dados" / "documentos.toml"


def escrever(pasta, extra="", **campos):
    padrao = dict(id="a", titulo="A", numero="1/2025", data="2025-01-01",
                  url="https://exemplo.br/a.pdf", tipo="norma", situacao="em vigor")
    linhas = [f'{k} = "{v}"' for k, v in (padrao | campos).items()]
    caminho = pasta / "documentos.toml"
    caminho.write_text("[[documento]]\n" + "\n".join(linhas) + "\n" + extra, encoding="utf-8")
    return caminho


def test_so_entra_o_que_vale_e_foi_conferido(doc):
    docs = [
        doc(id="a", situacao="em vigor"),
        doc(id="b", situacao="alterado"),
        doc(id="c", situacao="revogado"),
        doc(id="d", situacao="em dúvida"),
        doc(id="e", situacao="em vigor", conferido_por=""),
    ]
    assert [d.id for d in publicaveis(docs)] == ["a", "b"]


def test_situacao_desconhecida_da_erro(tmp_path):
    with pytest.raises(ValueError, match="situacao"):
        carregar(escrever(tmp_path, situacao="talvez"))


def test_tipo_desconhecido_da_erro(tmp_path):
    with pytest.raises(ValueError, match="tipo"):
        carregar(escrever(tmp_path, tipo="portaria"))


def test_id_repetido_da_erro(tmp_path):
    caminho = escrever(tmp_path)
    caminho.write_text(caminho.read_text(encoding="utf-8") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="repetido"):
        carregar(caminho)


def test_sem_conferencia_o_campo_fica_vazio(tmp_path):
    assert carregar(escrever(tmp_path))[0].conferido_por == ""


def test_le_substituicoes_e_lacunas_explicadas(tmp_path):
    extra = """
[documento.lacunas_explicadas]
12 = "O original pula do 11 para o 13."

[[documento.substituicoes]]
artigo = "4"
numero = "98/2025"
url = "https://exemplo.br/98.pdf"
pagina = 1
transcricao = "art-4.md"
"""
    lido = carregar(escrever(tmp_path, extra))[0]
    assert lido.lacunas_explicadas == {12: "O original pula do 11 para o 13."}
    assert lido.substituicoes[0].numero == "98/2025"


def test_catalogo_do_projeto_e_valido():
    docs = carregar(CATALOGO_REAL)
    assert docs
    transcricoes = [d.transcricao for d in docs] + [s.transcricao for d in docs for s in d.substituicoes]
    for nome in filter(None, transcricoes):
        assert (CATALOGO_REAL.parent / "transcricoes" / nome).exists(), nome
