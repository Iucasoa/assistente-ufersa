# Assistente de normas da UFERSA

Projeto para responder perguntas de estudantes sobre as regras da graduação da UFERSA, **sempre com o artigo e o link do documento oficial**, e dizer "não encontrei" quando as normas não respondem.

> Projeto de estudante, em desenvolvimento. Não é um site oficial da universidade. Confirme prazos e regras no documento original.

## Estado

| Parte | Situação |
|---|---|
| 1. Preparação das normas: leitura dos PDFs e divisão por artigo | Programa pronto; normas em conferência |
| 2. Banco de dados e busca (PostgreSQL e pgvector) | A fazer |
| 3. API e resposta com IA (RAG) | A fazer |
| 4. Página e publicação | A fazer |
| 5. Medição da qualidade | A fazer |

## O problema

Achar o texto é fácil. Difícil é achar **o texto que ainda vale**. Exemplos reais encontrados nos documentos:

- **Redação antiga dentro do PDF novo.** As resoluções atualizadas mantêm o texto revogado, riscado, ao lado do atual. Uma extração comum devolve os dois como se valessem. Na regra da láurea, isso mistura "IRA a partir de 8,5" com a regra atual, que premia o maior IRA de cada curso.
- **Norma revogada mais fácil de ler que a atual.** A regra de TCC de 2013 é um PDF com texto; a de 2019, que a revogou, é uma imagem escaneada.
- **Artigo alterado por outra resolução.** O limite de créditos por semestre está em uma resolução de 2023, mas o texto atual está em outra, de 2025.

## Como funciona

```text
catálogo conferido ─► baixa o PDF ─► confere o número ─► limpa ─► divide por artigo ─► trechos.jsonl
```

- **Catálogo** ([`dados/documentos.toml`](dados/documentos.toml)): diz a situação de cada norma. Só entra o que está em vigor e foi conferido por uma pessoa.
- **Texto riscado:** é reconhecido pela posição da linha, que passa pelo meio das letras. O sublinhado passa por baixo e é mantido.
- **Limpeza:** remove cabeçalhos, números de página e CPFs, que aparecem em algumas assinaturas digitais.
- **Artigos:** cada trecho guarda norma, artigo, página e link. Artigos citados de outras normas não são confundidos com artigos novos.
- **Calendário:** a tabela é lida pelas bordas desenhadas no PDF, uma atividade por trecho.
- **Na dúvida, para:** se faltar um artigo, se o PDF for de outra norma ou se sobrar um CPF, nada é gravado.

## Como rodar

Precisa de Python 3.12 ou mais novo.

```bash
git clone https://github.com/Iucasoa/assistente-ufersa.git
cd assistente-ufersa
pip install -e ".[dev]"

pytest                                   # testes, sem internet
python -m normas                         # só normas conferidas: saida/trechos.jsonl
python -m normas --previa --amostra 30   # inclui as não conferidas, em arquivos separados
```

Os PDFs são baixados dos sites da UFERSA e não ficam no repositório.

## Autor

João Lucas Oliveira de Andrade, estudante de Engenharia de Computação na UFERSA, campus Pau dos Ferros. [GitHub](https://github.com/Iucasoa)

Código sob licença [MIT](LICENSE).
