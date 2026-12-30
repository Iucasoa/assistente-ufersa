"""Junta as etapas: catálogo, leitura, divisão, conferência e gravação."""

import json
import random
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from normas.artigos import Trecho, aplicar_substituicoes, dividir, lacunas
from normas.baixar import baixar
from normas.calendario import extrair_linhas, ler_tabela
from normas.catalogo import Documento, publicaveis, vale
from normas.leitura import CPF, conferir_numero, ler_paginas, limpar, paginas_da_transcricao

SEMENTE = 2026


def processar(doc: Documento, pdfs: Path, transcricoes: Path) -> list[Trecho]:
    if doc.transcricao:
        paginas = paginas_da_transcricao((transcricoes / doc.transcricao).read_text(encoding="utf-8"))
    else:
        pdf = baixar(doc, pdfs)
        paginas = ler_paginas(pdf)
    conferir_numero(doc, paginas)
    if doc.tipo == "calendario":
        pagina, linhas = extrair_linhas(pdf)
        return ler_tabela(linhas, doc, pagina)
    return aplicar_substituicoes(doc, dividir(doc, limpar(paginas)), transcricoes)


def problemas(doc: Documento, trechos: list[Trecho]) -> list[str]:
    """O que impede de usar os trechos deste documento."""
    achados = []
    if not trechos:
        achados.append("nenhum trecho encontrado")
    if doc.tipo == "norma":
        faltam = [n for n in lacunas(trechos) if n not in doc.lacunas_explicadas]
        if faltam:
            achados.append(f"faltam os artigos {faltam}")
    if any(CPF.search(t.texto) for t in trechos):
        achados.append("há um CPF no texto")
    return achados


def executar(
    docs: list[Documento], saida: Path, ler: Callable[[Documento], list[Trecho]],
    previa: bool = False, amostra: int = 0,
) -> int:
    """Grava os trechos e devolve 0; com qualquer problema, não grava e devolve 1."""
    escolhidos = [d for d in docs if vale(d)] if previa else publicaveis(docs)
    todos, houve_problema = [], False

    for doc in docs:
        if doc not in escolhidos:
            motivo = "falta conferir" if vale(doc) else doc.situacao
            print(f"fora      {doc.id}: {motivo}")
            continue
        try:
            trechos = ler(doc)
            achados = problemas(doc, trechos)
        except (OSError, ValueError) as erro:
            trechos, achados = [], [str(erro)]
        if achados:
            houve_problema = True
            print(f"PROBLEMA  {doc.id}: {'; '.join(achados)}")
        else:
            print(f"ok        {doc.id}: {len(trechos)} trechos")
        todos += trechos

    if houve_problema:
        print("\nNada foi gravado. Corrija os problemas acima.")
        return 1

    saida.mkdir(parents=True, exist_ok=True)
    arquivo = saida / ("previa.jsonl" if previa else "trechos.jsonl")
    linhas = (json.dumps(asdict(t), ensure_ascii=False) + "\n" for t in todos)
    arquivo.write_text("".join(linhas), encoding="utf-8")
    print(f"\n{len(todos)} trechos em {arquivo}")

    if amostra:
        _gravar_amostra(todos, amostra, saida / "amostra.md")
    return 0


def _gravar_amostra(trechos: list[Trecho], quantos: int, arquivo: Path) -> None:
    sorteados = random.Random(SEMENTE).sample(trechos, min(quantos, len(trechos)))
    partes = ["# Amostra para conferir com os PDFs\n"]
    for t in sorteados:
        nome = f"{t.titulo}, art. {t.artigo}" if t.artigo else t.titulo
        citacao = t.texto.replace("\n", "\n> \n> ")
        partes.append(f"- [ ] **{nome}** ([página {t.pagina}]({t.url}#page={t.pagina}))\n\n> {citacao}\n")
    arquivo.write_text("\n".join(partes), encoding="utf-8")
    print(f"{len(sorteados)} trechos sorteados em {arquivo}")
