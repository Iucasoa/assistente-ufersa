import pytest

from normas.baixar import baixar
from normas.leitura import conferir_numero, limpar, paginas_da_transcricao, sem_riscado


def letra(texto, x, topo=100, altura=10):
    return {"object_type": "char", "text": texto, "x0": x, "x1": x + 5, "top": topo, "bottom": topo + altura}


def linha(x0, x1, y):
    return {"x0": x0, "x1": x1, "top": y, "bottom": y + 0.5, "height": 0.5, "width": x1 - x0}


def test_texto_riscado_sai():
    letras = [letra("a", 0), letra("b", 5), letra("c", 50)]
    assert [c["text"] for c in sem_riscado(letras, [linha(0, 10, 105)])] == ["c"]


def test_texto_sublinhado_fica():
    letras = [letra("a", 0), letra("b", 5)]
    assert len(sem_riscado(letras, [linha(0, 10, 108.7)])) == 2


def test_remove_cpf_da_assinatura():
    texto = limpar(["Art. 1º Texto.\nFULANO DE TAL:12345678901\nCPF 123.456.789-01"])[0]
    assert "12345678901" not in texto and "123.456.789-01" not in texto
    assert "FULANO" not in texto
    assert "Art. 1º Texto." in texto


def test_numero_de_processo_nao_e_cpf():
    assert "23091.012345/2023-11" in limpar(["Processo 23091.012345/2023-11."])[0]


def test_remove_cabecalho_repetido_e_numero_de_pagina():
    paginas = limpar([
        "MINISTÉRIO DA EDUCAÇÃO\nArt. 1º A.\nPágina 1 de 2",
        "MINISTÉRIO DA EDUCAÇÃO\nArt. 2º B.\nPágina 2 de 2",
    ])
    assert paginas == ["Art. 1º A.", "Art. 2º B."]


def test_linha_repetida_no_meio_do_texto_fica():
    paginas = limpar(["CABEÇALHO\nArt. 1º A.\nI - sim;", "CABEÇALHO\nArt. 2º B.\nI - sim;"])
    assert all("I - sim;" in p for p in paginas)


def test_pdf_de_outra_resolucao_da_erro(doc):
    with pytest.raises(ValueError, match="15/2025"):
        conferir_numero(doc(numero="15/2025"), ["RESOLUÇÃO Nº 14, DE 17 DE ABRIL DE 2025"])


def test_numero_so_citado_no_texto_nao_basta(doc):
    pagina = "RESOLUÇÃO Nº 14, DE 17 DE ABRIL DE 2025\nAltera a\nmatéria. Ver Resolução nº 15, de 17 de abril de 2025."
    with pytest.raises(ValueError):
        conferir_numero(doc(numero="15/2025"), [pagina])


@pytest.mark.parametrize("numero, titulo", [
    ("004/2018", "RESOLUÇÃO CONSEPE/UFERSA N° 004/2018, de 13 de setembro de 2018."),
    ("3/2023", "RESOLUÇÃO Nº 3, DE 19 DE JANEIRO DE 2023"),
    ("001/2008", "RESOLUÇÃO CONSEPE/UFERSA nº 01/2008, de 17 de abril de 2008."),
    ("01/2023", "INSTRUÇÃO NORMATIVA CONJUNTA N° 01, DE 01 DE DEZEMBRO DE 2023"),
    ("2026.2", "Calendário Acadêmico 2026.2"),
])
def test_formatos_de_numero_encontrados(doc, numero, titulo):
    conferir_numero(doc(numero=numero), [titulo])


def test_transcricao_guarda_a_pagina():
    texto = "<!-- pagina 1 -->\nArt. 1º A.\n<!-- pagina 2 -->\nArt. 2º B.\n"
    assert paginas_da_transcricao(texto) == ["Art. 1º A.", "Art. 2º B."]


def test_nao_baixa_de_novo(doc, tmp_path):
    (tmp_path / "teste.pdf").write_bytes(b"%PDF-1.7 local")
    chamadas = []
    caminho = baixar(doc(), tmp_path, buscar=lambda url: chamadas.append(url))
    assert caminho.read_bytes() == b"%PDF-1.7 local" and chamadas == []


def test_resposta_que_nao_e_pdf_nao_fica_salva(doc, tmp_path):
    with pytest.raises(ValueError, match="PDF"):
        baixar(doc(), tmp_path, buscar=lambda url: b"<html>erro</html>")
    assert list(tmp_path.iterdir()) == []


def test_nota_de_revogado_sai_junto_com_o_texto_riscado():
    texto = limpar(["c) maior idade.\n(Revogado pela\nResolução nº 85, de 2023)\nArt. 4º Fim."])[0]
    assert texto == "c) maior idade.\nArt. 4º Fim."
