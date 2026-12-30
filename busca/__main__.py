import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from busca.avaliar import carregar_perguntas, medir
from busca.banco import carregar, conectar, criar
from busca.consulta import CAMPOS, combinada, por_palavras, por_significado
from busca.vetores import Vetorizador
from normas.artigos import Trecho

RAIZ = Path(__file__).parent.parent
DIA_DA_MEDIDA = date(2026, 9, 1)  # Fixo, para o resultado não mudar conforme o dia em que se roda.


def ler_arquivo(saida: Path, previa: bool, publicado: bool) -> list[Trecho]:
    if previa and publicado:
        sys.exit("A prévia tem normas não conferidas e só pode ir para o banco local. Remova DATABASE_URL.")
    arquivo = saida / ("previa.jsonl" if previa else "trechos.jsonl")
    linhas = arquivo.read_text(encoding="utf-8").splitlines() if arquivo.exists() else []
    if not linhas:
        sys.exit(f"{arquivo.name} está vazio ou não existe. Rode antes: python -m normas{' --previa' * previa}")
    return [Trecho(**json.loads(linha)) for linha in linhas]


def main() -> None:
    opcoes = argparse.ArgumentParser(prog="python -m busca", description="Busca nas normas da UFERSA.")
    comandos = opcoes.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("carregar", help="põe os trechos no banco")
    c.add_argument("--previa", action="store_true", help="usa as normas ainda não conferidas (só no banco local)")
    comandos.add_parser("perguntar", help="mostra os 5 trechos mais prováveis").add_argument("pergunta")
    comandos.add_parser("avaliar", help="compara as três buscas nas perguntas de ajuste")
    args = opcoes.parse_args()
    for canal in (sys.stdout, sys.stderr):
        canal.reconfigure(encoding="utf-8")

    if args.comando == "carregar":
        trechos = ler_arquivo(RAIZ / "saida", args.previa, publicado=bool(os.environ.get("DATABASE_URL")))

    modelo = Vetorizador()
    with conectar() as conexao:
        criar(conexao)
        if args.comando == "carregar":
            carregar(conexao, trechos, modelo.documentos)
            print(f"{len(trechos)} trechos carregados")
        elif args.comando == "perguntar":
            for a in combinada(conexao, args.pergunta, modelo.pergunta(args.pergunta)):
                t = a.trecho
                print(f"\n{t.titulo}{f', art. {t.artigo}' if t.artigo else ''}\n{t.url}#page={t.pagina}\n{t.texto[:300]}")
        else:
            _avaliar(conexao, modelo)


def _avaliar(conexao, modelo: Vetorizador) -> None:
    trechos = [Trecho(*linha) for linha in conexao.execute(f"select {CAMPOS} from trechos t")]
    perguntas = carregar_perguntas(RAIZ / "dados" / "perguntas-ajuste.toml", trechos)
    buscas = {
        "palavras": lambda p: por_palavras(conexao, p, hoje=DIA_DA_MEDIDA),
        "significado": lambda p: por_significado(conexao, modelo.pergunta(p), p, hoje=DIA_DA_MEDIDA),
        "combinada": lambda p: combinada(conexao, p, modelo.pergunta(p), hoje=DIA_DA_MEDIDA),
    }
    medidas = {nome: medir(perguntas, lambda p: [a.trecho for a in buscar(p)]) for nome, buscar in buscas.items()}

    print("Posição do artigo certo entre os 5 primeiros (- = não apareceu)\n")
    print("".join(f"{nome:>12}" for nome in medidas), " pergunta")
    for texto in next(iter(medidas.values())).posicoes:
        print("".join(f"{m.posicoes[texto] or '-':>12}" for m in medidas.values()), f" {texto}")
    print()
    for nome, m in medidas.items():
        print(f"{nome:<12} acertos {m.acertos}/{m.total}   MRR {m.mrr:.2f}")


if __name__ == "__main__":
    main()
