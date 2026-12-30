import json
from dataclasses import asdict

import pytest

from busca.__main__ import ler_arquivo
from normas.artigos import Trecho


@pytest.fixture
def saida(tmp_path):
    for nome in ("trechos", "previa"):
        t = Trecho(nome, "T", "1", 1, "Texto", "u")
        (tmp_path / f"{nome}.jsonl").write_text(json.dumps(asdict(t)) + "\n", encoding="utf-8")
    return tmp_path


def test_le_so_as_normas_conferidas(saida):
    assert [t.doc_id for t in ler_arquivo(saida, previa=False, publicado=True)] == ["trechos"]


def test_previa_no_banco_local(saida):
    assert [t.doc_id for t in ler_arquivo(saida, previa=True, publicado=False)] == ["previa"]


def test_previa_nunca_vai_para_o_banco_publicado(saida):
    with pytest.raises(SystemExit, match="não conferidas"):
        ler_arquivo(saida, previa=True, publicado=True)


def test_arquivo_vazio_nao_apaga_o_banco(saida):
    (saida / "trechos.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(SystemExit, match="python -m normas"):
        ler_arquivo(saida, previa=False, publicado=False)
