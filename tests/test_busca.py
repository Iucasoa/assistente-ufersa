import hashlib
import re
from datetime import date

import pytest

pgserver = pytest.importorskip("pgserver", reason="PostgreSQL local não instalado")

from busca.banco import carregar, criar, conectar
from busca.consulta import combinada, por_palavras, por_significado
from busca.vetores import partes
from normas.artigos import Trecho


def vetorizar(textos):
    """Vetor de mentira: textos com palavras em comum ficam próximos."""
    vetores = []
    for texto in textos:
        v = [0.01] * 64
        for palavra in re.findall(r"\w+", texto.lower()):
            v[int(hashlib.md5(palavra.encode()).hexdigest(), 16) % 64] += 1.0
        vetores.append(v)
    return vetores


def trecho(artigo, texto, titulo="Norma"):
    return Trecho("n", titulo, artigo, 1, texto, "https://u")


TRECHOS = [
    trecho("1", "Art. 1º O discente reprovado poderá solicitar nova matrícula."),
    trecho("2", "Art. 2º O estágio terá supervisor indicado pela empresa."),
    trecho("3", "Art. 3º A avaliação de reposição será agendada pelo professor."),
]


@pytest.fixture(scope="session")
def servidor(tmp_path_factory):
    db = pgserver.get_server(tmp_path_factory.mktemp("pg"), cleanup_mode="delete")
    yield db.get_uri()
    db.cleanup()


@pytest.fixture
def banco(servidor):
    with conectar(servidor) as conexao:
        criar(conexao)
        carregar(conexao, TRECHOS, vetorizar)
        yield conexao


def artigos(achados):
    return [a.trecho.artigo for a in achados]


def test_acha_por_variacao_da_palavra(banco):
    assert artigos(por_palavras(banco, "reprovei, faço matrículas de novo?"))[0] == "1"


def test_acha_sem_acento(banco):
    assert artigos(por_palavras(banco, "avaliacao de reposicao"))[0] == "3"


def test_basta_uma_palavra_em_comum(banco):
    assert artigos(por_palavras(banco, "quem paga o estágio na padaria")) == ["2"]


@pytest.mark.parametrize("pergunta", ["", "???", "de para com", "xyzxyz", "a' | b & (c"])
def test_pergunta_sem_palavra_util_nao_da_erro(banco, pergunta):
    assert por_palavras(banco, pergunta) == []


def test_por_significado_devolve_o_trecho_inteiro_e_a_fonte(banco):
    achado = por_significado(banco, vetorizar(["estágio supervisor empresa"])[0])[0]
    assert achado.trecho == TRECHOS[1]


def test_combinada_poe_na_frente_quem_aparece_nas_duas(banco):
    pergunta = "supervisor do estágio"
    achados = combinada(banco, pergunta, vetorizar([pergunta])[0], limite=2)
    assert artigos(achados)[0] == "2" and len(achados) == 2


def test_artigo_longo_aparece_uma_vez_so(banco):
    longo = trecho("9", "Art. 9º Bolsa.\n" + "\n".join(f"{i} - bolsa de monitoria {'x' * 200};" for i in range(9)))
    carregar(banco, [longo, *TRECHOS], vetorizar)
    achados = por_significado(banco, vetorizar(["bolsa de monitoria"])[0])
    assert artigos(achados).count("9") == 1 and achados[0].trecho.artigo == "9"


def test_carregar_de_novo_substitui(banco):
    carregar(banco, TRECHOS[:1], vetorizar)
    assert banco.execute("select count(*) from trechos").fetchone()[0] == 1


def test_carga_que_falha_mantem_o_que_havia(banco):
    def quebra(textos):
        raise RuntimeError("sem cota")

    with pytest.raises(RuntimeError):
        carregar(banco, TRECHOS[:1], quebra)
    assert banco.execute("select count(*) from trechos").fetchone()[0] == 3


def test_partes_curtas_levam_o_titulo_da_norma():
    longo = trecho("9", "Art. 9º Deveres:\n" + "\n".join(f"{n} - {'palavra ' * 30};" for n in "IVX"), titulo="Estágio")
    pedacos = partes(longo, maximo=300)
    assert len(pedacos) > 1
    assert all(p.startswith("Estágio") for p in pedacos)
    assert "X - palavra" in " ".join(pedacos)


def test_partes_dividem_paragrafo_maior_que_o_limite():
    pedacos = partes(trecho("1", "palavra " * 200), maximo=300)
    assert all(len(p) <= 330 for p in pedacos)
    assert " ".join(pedacos).count("palavra") == 200


def test_palavra_rara_vale_mais_que_palavra_comum(banco):
    comuns = [trecho(str(i), f"Art. {i}º O discente do curso.") for i in range(1, 9)]
    carregar(banco, [*comuns, trecho("9", "Art. 9º A láurea será entregue na cerimônia.")], vetorizar)
    assert artigos(por_palavras(banco, "láurea para discente do curso"))[0] == "9"


def test_buscas_trazem_so_a_proxima_data_do_calendario(banco):
    datas = [("2026.2", "10/08/2026"), ("2027.1", "08/03/2027"), ("2027.2", "09/08/2027")]
    aulas = [Trecho("c" + s, "Calendário", "", 1, f"{s} | Período | Início das aulas: {d}", "u") for s, d in datas]
    carregar(banco, [*aulas, *TRECHOS], vetorizar)
    pergunta = "início das aulas"
    vetor = vetorizar([pergunta])[0]
    hoje = date(2026, 12, 30)
    for achados in (
        por_palavras(banco, pergunta, hoje=hoje),
        por_significado(banco, vetor, pergunta, hoje=hoje),
        combinada(banco, pergunta, vetor, hoje=hoje),
    ):
        assert [a.trecho.doc_id for a in achados if a.trecho.doc_id != "n"] == ["c2027.1"]
