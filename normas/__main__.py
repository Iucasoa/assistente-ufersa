import argparse
import sys
from pathlib import Path

from normas.catalogo import carregar
from normas.preparar import executar, processar

RAIZ = Path(__file__).parent.parent


def main() -> int:
    opcoes = argparse.ArgumentParser(prog="python -m normas", description="Prepara os trechos das normas.")
    opcoes.add_argument("--previa", action="store_true", help="inclui normas ainda não conferidas, em outro arquivo")
    opcoes.add_argument("--amostra", type=int, default=0, metavar="N", help="sorteia N trechos para conferir")
    args = opcoes.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    dados = RAIZ / "dados"
    return executar(
        carregar(dados / "documentos.toml"),
        RAIZ / "saida",
        lambda doc: processar(doc, RAIZ / "pdfs", dados / "transcricoes"),
        previa=args.previa,
        amostra=args.amostra,
    )


if __name__ == "__main__":
    sys.exit(main())
