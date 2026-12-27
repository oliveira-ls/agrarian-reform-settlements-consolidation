# Auditoria de falsos negativos da leitura pelo modelo

**Registro:** 27/11/2026 18:30, antes do sorteio. Passo decidido depois de ver os dados, relatado como tal.

**Por quê.** A ausência de ato de consolidação depois de 2004 depende de o modelo não ter deixado passar decisão nos atos que só ele leu. Dos 1.633 atos lidos pelo modelo, 383 também foram lidos por pessoas. Restam 1.083 que só o modelo leu e que ele não marcou como decisão sobre consolidação de projeto nomeado (1.082 com resposta "Não" e 1 sem resposta), 615 deles publicados depois de 2004.

**Amostra.** 60 atos sorteados sem reposição entre os 615 publicados depois de 2004, com semente 20261127 no gerador `random.Random` do Python. O leitor recebe o texto integral de cada ato, com CPF mascarado, sem a resposta do modelo, e responde se o ato decide a consolidação ou a emancipação de projeto nomeado, com o efeito e o projeto. A chave com a resposta do modelo fica separada da planilha.

**Leitura.** Com nenhum falso negativo entre os 60, o limite superior exato de 95% para o número de falsos negativos entre os 615, pela hipergeométrica, é relatado ao lado da ausência depois de 2004. Cada falso negativo encontrado entra no conjunto de atos e é relatado como resultado deste passo.

## Resultado (28/11/2026 08:09)

O autor leu os 60 atos sorteados, sem ver a resposta do modelo, e respondeu "Não" nos 60: nenhum decide a consolidação ou a emancipação de projeto nomeado. A leitura coincide com a do modelo em todos. Pela hipergeométrica exata, com nenhum falso negativo na amostra, o limite superior de 95% é de 28 falsos negativos entre os 615 atos lidos só pelo modelo e publicados depois de 2004, ou 4,6%. Os veredictos estão em `auditoria_falso_negativo_veredictos.csv`, sem o texto dos atos.

## Segunda leitura (28/11/2026 08:11)

Uma segunda leitura de conferência dos 60 atos, pela parte dispositiva e pelos trechos com consolidação ou emancipação, concorda com a do autor nos 60. Dez são casos de fronteira (FN06, FN07, FN12, FN13, FN16, FN21, FN39, FN42, FN51 e FN57): resoluções de 2006 a 2008 que prorrogam o prazo de resoluções de consolidação de 2001 a 2004 para concluir a titulação, a destinação dos bens remanescentes e outras pendências. Pelo exemplo 3 das instruções de leitura, prorrogação de prazo não decide a consolidação. Na extração ampla, a busca por texto acha 72 atos desse tipo, 60 deles depois de 2004. Esses atos não decidem a consolidação e entram no artigo como prorrogações de obrigações remanescentes.

## Amostra confirmatória (28/11/2026 08:13, antes do sorteio)

**Motivo.** A primeira amostra, aleatória simples, ficou desbalanceada frente à população de 615: os atos de outros órgãos de 2013 a 2020 são 24,2% da população e 6,7% da amostra, e os atos do INCRA de 2021 a 2026 são 6,8% da população e 15,0% da amostra.

**Desenho.** Seis estratos, por órgão (categoria do ato no INCRA ou não) e período de publicação (2005 a 2012, 2013 a 2020, 2021 a 2026). Para cada estrato, o total desejado nas duas amostras juntas é a parte proporcional de 120 atos, arredondada, e a segunda amostra sorteia a diferença entre esse total e o que a primeira já tem, sem repor nenhum ato da primeira, com zero no estrato que a primeira já excede. O sorteio é aleatório simples dentro de cada estrato, com semente 20261128 no `random.Random` do Python, e o total da segunda amostra é ajustado para 60 no estrato de maior déficit. A planilha é cega como a primeira.

**Leitura.** Com nenhum falso negativo, o limite superior é calculado por estrato com a hipergeométrica exata, pelo total lido no estrato nas duas amostras, e o limite da população é a soma dos limites dos estratos, conservador. Cada falso negativo encontrado entra no conjunto de atos e é relatado.

## Resultado da amostra confirmatória (28/11/2026 08:17)

O autor leu os 60 atos da segunda amostra, sem ver a resposta do modelo, e respondeu "Não" nos 60, com observação em cada um. Uma segunda leitura de conferência, pelo texto integral, inclusive além do limite de 32 mil caracteres da célula que cortou 29 atos, concorda nos 60: os únicos trechos com fórmula de decisão perto de projeto são regra geral (FC03, FC24 e FC53). Três são casos de fronteira da mesma família das prorrogações: FC51 e FC56 prorrogam até 31/12/2011 o prazo de ações pendentes de projetos consolidados no Tocantins, e FC40 reabre, em Rondônia, o prazo de obrigações residuais "observadas à época das consolidações" de três projetos emancipados.

Nas duas amostras juntas, 120 atos e nenhum falso negativo. O limite superior exato de 95%, no pior caso de distribuição dos falsos negativos entre os seis estratos, é de 13 falsos negativos entre os 615 atos, ou 2,1%, o mesmo da amostra aleatória simples de 120. Os veredictos estão em `auditoria_falso_negativo_confirmatoria_veredictos.csv`.
