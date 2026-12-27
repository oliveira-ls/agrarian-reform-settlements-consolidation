# Portão 2 do Artigo 3: desvio na amostra de leitura humana

Registro feito em 04/11/2026, antes do sorteio, junto com o script `sorteia_leitura.py`, cujos sha256 estão em `MANIFESTO.sha256` nesta pasta. Substitui o parágrafo da amostra aleatória simples em `regra_extracao_ampla.md`.

## O que muda e por quê

A regra registrada previa ler uma amostra aleatória simples de 300 dos atos com "consolid" fora do nome de unidade, se passassem de 300. São 1.633, e a leitura de amostra mostrou que a maior parte é ruído (normas consolidadas, ação orçamentária, acórdãos). Com amostra simples, poucos atos verdadeiros entrariam no conjunto de referência, e a sensibilidade sairia imprecisa. A amostra passa a ser estratificada, com peso pelo inverso da probabilidade de inclusão (estimador de Horvitz e Thompson). A decisão foi tomada antes do sorteio e sem aplicar a regra estreita, que ainda não existe.

## Estratos e sorteio

- **Universo da amostra.** Atos da extração ampla com regra R1 e marca `consolid_fora_unidade` verdadeira.
- **Estrato próximo.** Depois de retirados os nomes de unidade, o texto normalizado tem "consolid" a até sete palavras de "projeto", "assentamento" ou "P.A.", em qualquer ordem (expressão regular em `sorteia_leitura.py`). Sorteio de 200 atos.
- **Estrato demais.** Os outros atos do universo. Sorteio de 100 atos.
- **Semente.** 20261104, com o gerador `numpy.random.default_rng`, sorteando sem reposição dentro de cada estrato.
- **Peso.** Inverso da fração amostral do estrato.

## Leitura

- **Leitores.** Dois membros da equipe, cada um com planilha própria, sem acesso às respostas do outro.
- **Divisão.** Dos 300 atos, 50 sorteados (25 de cada estrato) são lidos pelos dois, e os 250 restantes são divididos ao acaso, 125 para cada um, também com a semente 20261104.
- **Perguntas.** Se o ato consolida, afasta, anula ou revoga a consolidação de projeto de assentamento nomeado (Sim, Não ou Dúvida), o efeito (consolidação, afastamento, anulação, revogação ou outro), a forma do ato (resolução do Comitê de Decisão Regional, resolução do Conselho Diretor, portaria de Superintendente, outra portaria ou outra) e os projetos nomeados.
- **Concordância.** Nos 50 atos comuns, percentual de concordância, kappa de Cohen e AC1 de Gwet na primeira pergunta. As divergências e as respostas Dúvida são resolvidas pelo coordenador do artigo, e a decisão fica registrada.
- **Conjunto de referência.** Os atos com resposta final Sim, mais as duas âncoras do índice, com o peso do estrato.

## Dado pessoal

As planilhas trazem trechos de atos públicos do DOU. Antes de saírem da pasta de dados, passam por varredura de CPF (com ponto, hífen ou barra), RG, matrícula e Siape, com mascaramento do que for encontrado, e pela revisão do coordenador do artigo.

## Instrumento de leitura

A leitura é feita em Google Forms, um conjunto por leitor, em lotes de 25 atos, gerados por `forms_leitura.py`, para que nenhum leitor veja as respostas do outro. O texto de abertura explica o propósito da leitura e o uso das respostas no artigo, e um bloco inicial traz quatro passos de raciocínio e três exemplos resolvidos (Resolução nº 548/2020, Portaria nº 9/2002 da Superintendência no Acre e Resolução nº 5/2008 do Comitê de Decisão Regional no Tocantins), todos da extração ampla e fora da amostra sorteada.
