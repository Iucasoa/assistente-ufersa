import pytest

from normas.artigos import aplicar_substituicoes, dividir, lacunas
from normas.catalogo import Substituicao


@pytest.mark.parametrize("marca", [
    "Art. 1º", "Art. 1°", "Art. 1o", "Art 1º", "Art. 1.", "Art.1.", "Art. 1", "Art. 1 º", "Art. 1º.",
])
def test_formatos_encontrados_nos_pdfs(doc, marca):
    assert dividir(doc(), [f"{marca} Texto."])[0].artigo == "1"


def test_artigo_que_continua_na_outra_pagina(doc):
    t = dividir(doc(), ["Art. 1º Começo", "e fim.\nArt. 2º Outro."])
    assert (t[0].pagina, t[0].texto) == (1, "Art. 1º Começo e fim.")
    assert t[1].pagina == 2


def test_paragrafos_e_incisos_ficam_em_linhas_proprias(doc):
    t = dividir(doc(), ["Art. 1º São deveres:\nI - ler\ntudo;\nII – assinar.\n§ 1º Sempre.\nParágrafo único. Nunca."])
    assert t[0].texto == "Art. 1º São deveres:\nI - ler tudo;\nII – assinar.\n§ 1º Sempre.\nParágrafo único. Nunca."


def test_palavra_com_hifen_quebrada_na_linha(doc):
    assert "segunda-feira" in dividir(doc(), ["Art. 1º De segunda-\nfeira a sábado."])[0].texto


def test_artigo_citado_entre_aspas_nao_vira_novo(doc):
    t = dividir(doc(), ["Art. 1º Passa a vigorar:\n“Art. 4º Novo texto.”\nArt. 2º Fim."])
    assert [x.artigo for x in t] == ["1", "2"]


def test_citacao_em_varias_linhas_nao_vira_artigo(doc):
    t = dividir(doc(), ["Art. 1º Passa a vigorar:\n“Art. 1º A.\nArt. 2º B.”\nArt. 2º Fim."])
    assert [x.artigo for x in t] == ["1", "2"]
    assert t[1].texto == "Art. 2º Fim."


def test_referencia_no_comeco_da_linha_nao_vira_artigo(doc):
    t = dividir(doc(), ["Art. 1º Conforme o\nArt. 93, inciso I, e o\nArt. 209 do Regimento.\nArt. 2º Fim."])
    assert [x.artigo for x in t] == ["1", "2"]


def test_anexo_que_recomeca_a_numeracao(doc):
    t = dividir(doc(), ["Art. 1º Aprova o regulamento.\nArt. 2º Vigor.", "REGULAMENTO\nArt. 1º Regra.\nArt. 2º Outra."])
    assert [x.artigo for x in t] == ["1", "2", "1 (anexo)", "2 (anexo)"]
    assert t[1].texto == "Art. 2º Vigor."


def test_titulo_do_proximo_capitulo_nao_entra_no_artigo(doc):
    t = dividir(doc(), ["Art. 1º Fim.\nCAPÍTULO II\nDA ORIENTAÇÃO\nArt. 2º Outro.\nSeção I\nDas Bolsas\nArt. 3º Mais."])
    assert [x.texto for x in t] == ["Art. 1º Fim.", "Art. 2º Outro.", "Art. 3º Mais."]


@pytest.mark.parametrize("fim", [
    "Mossoró-RN, 13 de setembro de 2018.\nFulano de Tal\nPresidente",
    "FULANO DE TAL",
    "FULANO DE TAL\nREGULAMENTO DE CONVIVÊNCIA\n(Anexo da Resolução nº 97, de 2023)",
    "Fulana de Tal\nPró-Reitora de Graduação",
])
def test_assinatura_final_sai(doc, fim):
    assert dividir(doc(), [f"Art. 1º Entra em vigor hoje.\n{fim}"])[0].texto == "Art. 1º Entra em vigor hoje."


def test_lacunas(doc):
    assert lacunas(dividir(doc(), ["Art. 1º A.\nArt. 3º B."])) == [2]


def test_lacunas_no_anexo(doc):
    assert lacunas(dividir(doc(), ["Art. 1º A.\nArt. 1º B.\nArt. 3º C."])) == [2]


def test_sem_artigo_nao_ha_trecho(doc):
    assert dividir(doc(), ["Só um aviso."]) == []


def test_trecho_guarda_a_fonte(doc):
    t = dividir(doc(id="x", titulo="T", url="https://u"), ["Art. 1º A."])[0]
    assert (t.doc_id, t.titulo, t.url) == ("x", "T", "https://u")


def com_substituicao(doc, artigo="2"):
    return doc(situacao="alterado", substituicoes=(
        Substituicao(artigo=artigo, numero="98/2025", url="https://nova", pagina=7, transcricao="novo.md"),))


def test_artigo_alterado_usa_texto_novo(doc, tmp_path):
    (tmp_path / "novo.md").write_text("Art. 2º Texto novo.\n§ 1º Mais.\n", encoding="utf-8")
    d = com_substituicao(doc)
    antes = dividir(d, ["Art. 1º A.\nArt. 2º Velho.\nArt. 3º C."])
    depois = aplicar_substituicoes(d, antes, tmp_path)
    assert (depois[1].texto, depois[1].url, depois[1].pagina) == ("Art. 2º Texto novo.\n§ 1º Mais.", "https://nova", 7)
    assert depois[1].alterado_por == "98/2025"
    assert [depois[0], depois[2]] == [antes[0], antes[2]]


def test_substituicao_de_artigo_inexistente_da_erro(doc, tmp_path):
    (tmp_path / "novo.md").write_text("Art. 9º Novo.", encoding="utf-8")
    d = com_substituicao(doc, artigo="9")
    with pytest.raises(ValueError, match="art. 9"):
        aplicar_substituicoes(d, dividir(d, ["Art. 1º A."]), tmp_path)
