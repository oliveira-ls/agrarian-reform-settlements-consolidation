# Portão 2 do Artigo 3: análise exploratória do desfecho material da visibilidade

Registro feito em 28/11/2026, antes de qualquer cálculo desta comparação, junto com o script `desfecho_material.py`. A análise é exploratória, fora das hipóteses registradas, e responde ao pedido de ligar a invisibilidade da saída a um desfecho material.

## Pergunta

Na classe de projetos vencidos até 01/06/2017, a única que tem atos de consolidação ligados, os projetos com ato publicado e ligado diferem dos projetos sem ato na falta de infraestrutura medida com dados públicos?

## Unidades, tratamento e desfecho

- **Unidades.** Os 4.029 projetos do universo vencidos até 01/06/2017.
- **Tratamento.** Ato de consolidação ligado ao projeto, pelas ligações do desvio de 27/11/2026 (182 projetos), com as ligações da regra registrada (153) como sensibilidade.
- **Desfecho principal.** Falta de ao menos um dos três itens (estado "não atendido"), com a água pela regra pré-registrada e o acesso com as lacunas do mapa lidas como indeterminadas.
- **Desfechos secundários.** Cada item separado, a água com a vacância limitada e o acesso com as lacunas lidas como não atendido.

## Grafo e ajuste

O ato e a infraestrutura dependem da idade do projeto, da região e do tamanho, que entram como causas comuns: ano de criação, região geográfica e logaritmo da capacidade. A distância à cidade entra como sensibilidade. A seta do ato para a infraestrutura não é a única leitura possível: antes da regra do prazo, a emancipação pedia infraestrutura, de modo que um projeto com infraestrutura podia ter mais chance de ter ato, e o desenho não separa essa direção. Por isso o resultado é lido como associação ajustada, nunca como efeito da publicação.

## Estimação e critérios

- Diferença bruta de proporções com intervalo de Newcombe.
- Efeito ajustado pelo DoWhy, regressão linear de porta dos fundos, com as três refutações da skill causalAI (tratamento placebo, causa comum aleatória e subconjuntos de 80%), pelo mesmo critério de sobrevivência de `causas/estima.py`.
- Se a diferença ajustada tiver intervalo que contém zero, o teste de independência pela definição compara a tabela conjunta de ato e desfecho com o produto das marginais, por permutação (10.000 sorteios, semente 20261128), dentro de estratos de década de criação e região.

## O que entra no artigo

Qualquer resultado entra, com o sentido e o intervalo, rotulado como exploratório, sem leitura causal.
