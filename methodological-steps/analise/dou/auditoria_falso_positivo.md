# Auditoria de falsos positivos da leitura pelo modelo

**Registro:** 28/11/2026 08:21, antes do sorteio. Passo decidido depois de ver os dados, relatado como tal.

**Por quê.** O conjunto de referência usa a resposta do modelo onde nenhuma pessoa leu o ato. O modelo marcou 248 atos como decisão sobre a consolidação de projeto nomeado, e 203 deles não têm leitura humana. Nos 45 positivos lidos por pessoas, o modelo errou 1 (taxa de falsa descoberta de 2,2%, intervalo de Clopper-Pearson de 95% de 0,06% a 11,8%), mas esses 45 não são amostra aleatória dos positivos, porque vieram da auditoria estratificada pela proximidade dos termos e dos atos sem trecho ancorado.

**Amostra.** 40 atos sorteados sem reposição entre os 203, com semente 20261129 no gerador `random.Random` do Python. O leitor recebe o texto integral de cada ato, com CPF mascarado, sem a resposta do modelo, e responde à pergunta das instruções de leitura: o ato consolida, afasta, anula ou revoga a consolidação de projeto de assentamento nomeado? Também indica o efeito e o projeto. A chave fica separada da planilha.

**Leitura.** Cada "Não" do leitor num ato que o modelo marcou "Sim" é falso positivo. Com nenhum, o limite superior exato de 95% para os falsos positivos entre os 203, pela hipergeométrica, é relatado. Com algum, a taxa e o intervalo são relatados, e o efeito sobre o conjunto de referência e sobre a recuperação é recalculado.

## Resultado (28/11/2026 08:26)

O autor leu os 40 atos sem ver a resposta do modelo: 36 "Sim" e 4 "Dúvida", com observação em cada dúvida. Nas dúvidas: FP19 e FP37 tornam sem efeito a consolidação de glebas que o próprio ato diz terem sido consolidadas "equivocadamente como Projeto de Assentamento", e por isso são falsos positivos na leitura principal. FP33 autoriza o Superintendente a declarar consolidado o projeto, e FP09 torna sem efeito portaria que duplicava consolidação anterior. As duas são lidas como decisão pelo critério do efeito sobre o ato, e entram como falso positivo só na leitura estrita.

Taxa de falsa descoberta nos 203 positivos sem leitura humana: 0,05 (Clopper-Pearson de 95% de 0,006 a 0,169) na leitura principal, e 0,10 (0,028 a 0,237) na estrita. Com essas leituras no conjunto de referência (245 ou 243 atos), a recuperação registrada é 0,722 (0,663 a 0,775) ou 0,728 (0,669 a 0,780), e a do desvio é 0,890 (0,844 a 0,923) ou 0,893 (0,848 a 0,926). FP09, FP19 e FP37 não estavam entre os atos mantidos pela regra estreita, e FP33 está ligado só pelo desvio. Nenhuma conclusão muda: a regra registrada fica abaixo de 0,80 mesmo no limite superior e o desvio acima de 0,80 mesmo no limite inferior. Cálculo em `recuperacao_com_auditoria_fp.py`, veredictos em `auditoria_falso_positivo_veredictos.csv`.
