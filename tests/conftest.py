import pytest

from normas.catalogo import Documento


@pytest.fixture
def doc():
    """Cria um documento de teste; cada teste muda só o que interessa."""

    def criar(**campos):
        padrao = dict(
            id="teste",
            titulo="Norma de teste",
            numero="1/2025",
            data="2025-01-01",
            url="https://exemplo.br/norma.pdf",
            tipo="norma",
            situacao="em vigor",
            conferido_por="João",
        )
        return Documento(**(padrao | campos))

    return criar
