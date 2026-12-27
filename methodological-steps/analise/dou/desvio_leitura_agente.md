# Portão 2 do Artigo 3: desvio para leitura por agente com auditoria humana

Registro feito em 04/11/2026, antes do piloto e antes de qualquer leitura humana, junto com o script `leitura_agente.py`, cujos sha256 estão em `MANIFESTO.sha256` nesta pasta. Complementa `desvio_amostra_estratificada.md`.

## O que muda e por quê

A classificação dos atos da extração ampla é uma tarefa de regra clara (achar a palavra, achar a parte que decide, classificar), que um modelo de linguagem pode fazer sobre todos os 1.633 candidatos, e não só sobre a amostra de 300. A referência passa a ser um censo lido pelo agente, e a leitura humana passa a medir o erro do agente. Uma referência só de máquina mediria o acordo entre dois métodos automáticos com erros possivelmente correlacionados, por isso a leitura humana continua, agora como auditoria.

## Agente

- **Modelo.** Qwen3.8-27B em NVFP4, servido localmente pelo contêiner vLLM v0.24.0 na RTX 5090, sem custo de API.
- **Parâmetros.** Raciocínio desligado (`enable_thinking` falso), temperatura 0, até 600 tokens de saída, resposta em JSON restrita por esquema. O raciocínio fica desligado porque, neste modelo e neste serviço, ele não converge em parte das entradas e, quando cortado, vaza para a saída com trecho da fonte.
- **Entrada.** Data, órgão, identificação, ementa e até três janelas de 500 caracteres em torno de cada "consolid" fora de nome de unidade, mais 1.500 caracteres a partir de "resolve", com teto de 6.000 caracteres.
- **Instrução.** Os mesmos quatro passos, as mesmas perguntas e os mesmos três exemplos resolvidos do formulário dos leitores humanos.
- **Portão determinístico.** O trecho decisivo citado pelo agente precisa existir literalmente na entrada, com espaços e caixa normalizados. Resposta sem âncora vai para leitura humana.

## Piloto

50 atos da extração ampla fora da amostra humana de 300 (30 do estrato próximo e 20 dos demais), sorteados com semente 20261105, sem os três atos dos exemplos resolvidos, que também ficam fora do cálculo da precisão do agente. O piloto mede o tempo, a taxa de âncora, a taxa de respostas cortadas e de erro de formato, e a coerência das respostas lidas pelo coordenador do artigo. Ajustes de prompt ou de entrada depois do piloto são registrados aqui, antes do censo. Os atos do piloto não entram no cálculo da precisão do agente.

## Censo e auditoria

Depois do piloto, o agente lê os 1.633 candidatos com o mesmo prompt, a mesma entrada e os mesmos parâmetros. Decisão de 04/11/2026, registrada antes do censo: não há segunda leitura por máquina, e a verificação é só humana.

**Auditoria humana.** Cada um dos dois leitores lê 75 atos, os 50 comuns da amostra de 300 mais 25 exclusivos tirados do seu conjunto exclusivo, com alocação proporcional ao estrato e semente 20261106 (`auditoria_humana.py`). São 100 atos distintos. A probabilidade de inclusão de cada ato na auditoria é o produto da probabilidade de estar entre os 300 pela de ser comum ou de ser sorteado entre os exclusivos do estrato, e o peso é o inverso dela. Precisão e revocação do agente, contra a resposta humana final, são estimadas com esse peso. Nos 50 comuns, a concordância entre os dois leitores é medida pelo percentual de concordância, pelo kappa de Cohen e pelo AC1 de Gwet. Divergências entre os leitores e respostas Dúvida são resolvidas pelo coordenador do artigo. Os atos sem âncora literal no censo vão também para leitura humana.

## Resultado do censo e atos sem âncora

O censo de 04/11/2026 leu os 1.633 candidatos em 497 segundos, com 1 resposta de formato inválido e 124 sem âncora literal (101 com resposta Não e 23 com Sim). A regra registrada foi mantida: todos vão para leitura humana. Os 7 que já estão na auditoria não se repetem, e os outros 118 são divididos ao acaso entre os dois leitores, com semente 20261107 (`extras_humanos.py`), lidos por um leitor só e misturados aos atos da auditoria em ordem aleatória, sem indicação de origem. Para registro, 65 dos 124 trechos sem âncora batem com o texto quando se ignoram pontuação e acento, e 59 não batem nem assim. Esses números não alteram a regra.

## Instrumento final de leitura humana

Decisão de 04/11/2026, antes de qualquer resposta humana: a leitura sai dos formulários e passa a uma Planilha Google única (`planilha_unica.py`), com uma aba explicativa (o problema com um exemplo, os termos dos atos, o que o artigo quer saber, por que a leitura humana é necessária, como as respostas entram no artigo, como responder e os mesmos passos e exemplos resolvidos dos formulários) e uma aba por leitor, com os 135 atos de cada um e listas suspensas nas respostas. A independência entre os leitores depende da instrução de não abrir a aba do outro antes de terminar, o que é declarado como limite da medida de concordância. O formulário de teste criado antes desta decisão não é usado.

## Leitores

Decisão de 04/11/2026, antes de qualquer resposta humana: a leitura humana é feita por todos os autores do Artigo 3, exceto o coordenador do artigo, que construiu o instrumento, o agente e as regras, para evitar viés de construção. São quatro leitores. Os 50 atos comuns são lidos pelos quatro, e a concordância passa a ser medida pelo kappa de Fleiss e pelo AC1 de Gwet para vários avaliadores, além da concordância par a par. Os outros 168 atos da leitura humana (50 exclusivos da auditoria e 118 sem âncora no censo) são divididos ao acaso entre os quatro, com semente 20261108 (`redistribui_leitores.py`), e lidos por um leitor cada. As probabilidades de inclusão e os pesos não mudam, porque dependem do sorteio do ato e não de quem o lê. Cada leitor tem uma aba própria na planilha única, e o texto explicativo passa a dizer que parte dos atos é lida por todas as pessoas.

## Chave dos atos e texto integral na planilha

Decisão de 04/11/2026, antes de qualquer resposta humana. A amostra de 300 (`sorteia_leitura.py`) identifica cada ato pela posição entre os 1.633 candidatos, e o censo e o piloto o identificam pela linha da extração ampla. As chaves passam a trazer as duas formas (`linha_extracao` e `linha_parquet`), conferidas pelo arquivo XML de cada ato, e toda junção entre leitura humana e censo usa `linha_parquet`. Com a chave única, os atos sem âncora fora da auditoria são 118, e a leitura humana tem 218 atos distintos, 92 por leitor. Os 8 atos do piloto que caíram na amostra de 300, 3 deles na auditoria, ficam fora do cálculo da precisão do agente, pela regra do piloto. A versão anterior das chaves e das planilhas fica em `antes_correcao_indice/`.

Na mesma decisão, a coluna de trecho passa a trazer o texto do ato (`texto_integral.py`): completo até 32.000 caracteres, limite seguro da célula do xlsx, e, nos 73 atos mais longos, todos os trechos de 700 caracteres em torno de "consolid" fora de nome de unidade, até o mesmo limite, com a mesma máscara de CPF, RG, Siape e matrícula. A leitura deixa de depender do link do PDF, cujo visualizador não respondeu a acesso automático. A aba explicativa ganha a definição de reconhecimento, com a instrução de responder Não e anotar "reconhecimento" na observação, porque 21 atos da amostra de 300 reconhecem projeto estadual com a cláusula de tão-somente PRONAF.
