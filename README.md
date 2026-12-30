# Assistente de normas da UFERSA

Projeto para responder perguntas de estudantes sobre as regras da graduação da UFERSA, **sempre com o artigo e o link do documento oficial**, e dizer "não encontrei" quando as normas não respondem.

> Projeto de estudante, em desenvolvimento. Não é um site oficial da universidade. Confirme prazos e regras no documento original.

## Estado

| Parte | Situação |
|---|---|
| 1. Preparação das normas: leitura dos PDFs e divisão por artigo | Programa pronto; normas em conferência |
| 2. Banco de dados e busca (PostgreSQL e pgvector) | Funciona no computador local; falta conferir as perguntas de teste |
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

## Busca

Estudante pergunta "tirei 5 de média, ainda tenho chance?", mas a norma fala em "média parcial" e "Avaliação Final". Por isso há duas buscas, e o resultado junta as duas:

- **Por palavras:** BM25 em SQL, com o dicionário de português do PostgreSQL. Funciona com ou sem acentos.
- **Por significado:** vetores no pgvector, gerados por um modelo que roda no próprio computador, sem chave de API.
- **Combinada:** soma pela posição em cada lista (*reciprocal rank fusion*).

Os três calendários repetem as mesmas atividades. De cada uma, a busca mostra só a próxima data que ainda não passou. Se a pergunta cita o semestre, como "2027.1", vale o calendário dele.

Resultado em 24 perguntas, contando quando o artigo certo aparece entre os 5 primeiros:

| Modelo de vetores | Palavras | Significado | Combinada |
|---|---|---|---|
| MiniLM multilíngue (em uso) | 15 | 17 | **19** |
| MPNet multilíngue | 15 | 20 | 19 |
| E5 large multilíngue | 15 | 19 | 18 |

**Limites desta medida:** são poucas perguntas, escritas durante o desenvolvimento e ainda não conferidas por outra pessoa. A busca foi ajustada com elas, então o resultado tende a ser otimista. Diferenças de um ou dois acertos não provam que um modelo é melhor. O menor foi mantido por ser mais leve. A medida final usará dúvidas reais de estudantes, que não participaram dos ajustes.

**Problema conhecido:** perguntas muito informais ainda falham, como "quantas faltas eu posso ter em uma disciplina?".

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

Para buscar, usando as normas ainda não conferidas:

```bash
python -m busca carregar --previa
python -m busca perguntar "posso fazer estágio nas férias?"
python -m busca avaliar
```

O PostgreSQL local vem junto com a instalação de desenvolvimento. O modelo (cerca de 220 MB) é baixado na primeira vez. Com a variável `DATABASE_URL`, o programa usa outro banco e só aceita normas conferidas.

Os PDFs são baixados dos sites da UFERSA e não ficam no repositório.

## Autor

João Lucas Oliveira de Andrade, estudante de Engenharia de Computação na UFERSA, campus Pau dos Ferros. [GitHub](https://github.com/Iucasoa)

Código sob licença [MIT](LICENSE).
