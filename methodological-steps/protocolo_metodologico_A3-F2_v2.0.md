# Protocolo metodológico do Artigo 3 · versão 2.0

03/11/2026 · Pedro Carvalho Brom (líder do Artigo 3)

## 1. Para que serve e regra de registro

Este protocolo fixa, antes de qualquer cálculo de carência com os dados reais, as regras que o Artigo 3 vai seguir. Ele substitui a versão 1.0, de 03/11/2026, que propunha uma nota composta de água, energia e acesso, um conjunto de pesos justificáveis e a escolha de vistorias. Um debate adversarial sobre a versão 1.0, feito no mesmo dia, mostrou quatro problemas:

- A energia não é obra do INCRA.
- A indecisão causada pelos pesos era desprezível.
- A coleta por formulário não tem fonte.
- A incerteza da água vem da composição dos setores censitários, e nenhum peso a resolve.

A versão 2.0 reorganiza o artigo em três partes: quem responde pela infraestrutura, o que o dado público determina e quanto custaria determinar o resto. As análises multivariada, bayesiana e de otimização das seções 8 e 9 passaram por um teste de viabilidade com a estrutura real e carência sintética antes deste registro (seção 13). A seção 15 resume o que saiu da versão 1.0 e por quê. A versão 1.0 fica registrada como histórico.

**Regra de registro.**

1. O protocolo é versionado no repositório da frente antes de qualquer cálculo de carência. O commit, com data, é a evidência do material e métodos.
2. Até o registro, os dados só serviram para engenharia e auditoria de estrutura: chaves, contagens, cobertura, pureza dos setores, datas e fases do SIPRA, e simulação com carência sintética. Nenhuma variável de água, energia ou acesso foi lida por assentamento.
3. Os cortes e as regras abaixo são fixos. Os valores alternativos entram só como sensibilidade.
4. Todo resultado previsto é publicado, inclusive os que contrariam a tese.
5. Mudança depois do registro entra na tabela de desvios (seção 16), com data, regra alterada e motivo, antes de qualquer cálculo afetado.

## 2. O problema

A Lei 8.629/1993 (art. 17, § 6º, incluído pela Lei 13.465/2017) considera consolidado o projeto de assentamento que atinge quinze anos de sua implantação, salvo decisão fundamentada do INCRA. A Instrução Normativa INCRA nº 106/2021 organiza duas vias. Pelo art. 7º, o projeto se considera consolidado após quinze anos da implantação, independentemente do cumprimento dos requisitos, e a Superintendência pode afastar essa consolidação por decisão fundamentada aprovada pela diretoria (§ 5º). Pelo art. 8º, ressalvado o art. 7º, a consolidação por ato exige, entre outros requisitos, "a viabilização de meios de acesso no Projeto de Assentamento que permitam o trânsito de pessoas e o escoamento da produção, bem como a instalação de energia elétrica e abastecimento de água" (inciso V). O ato de consolidação encerra a disponibilização pelo INCRA dos investimentos em infraestrutura (§ 1º), e esses investimentos do inciso V "deverão ser priorizados pelos entes federativos competentes pela sua implantação" (§ 4º). A verificação dos requisitos segue o relatório do Anexo I (§ 5º).

A pergunta prática para quem encaminha uma demanda de água ou de estrada num assentamento é dupla. O projeto ainda está na esfera de investimento do INCRA ou já passou à dos entes federativos? E o item está de fato atendido?

Duas dificuldades tornam a resposta incerta.

- **O registro.** A consolidação depende de ato. A IN 106/2021, art. 7º, §§ 1º a 3º, prevê a identificação pela diretoria, a atualização do SIPRA e a portaria no Diário Oficial da União (DOU). O SIPRA público, porém, mostra muitos projetos com mais de quinze anos ainda na fase "Criado". O dicionário oficial define as fases só de 00 a 06, e a fase 07 aparece no cadastro sem definição publicada.
- **A medida.** A água do Censo 2022 existe só por setor censitário. A maioria dos assentamentos ocupa setores que também têm vizinhos de fora do perímetro, de modo que a fração de domicílios sem abastecimento adequado dentro do assentamento só é conhecida dentro de um intervalo. Energia e acesso são medidos por endereço, com erro de localização e de cobertura das bases.

## 3. Pergunta, tese e hipóteses

**Título de trabalho.** Quem responde, o que se sabe e quanto custa saber: consolidação legal e infraestrutura nos assentamentos da reforma agrária com dados públicos.

**Pergunta, em três partes.**

1. **Quem responde.** O registro público dos projetos de assentamento (SIPRA e DOU) segue o padrão legal de consolidação?
2. **O que se sabe.** Em cada projeto, o dado público permite dizer se os três itens do inciso V do art. 8º da IN 106/2021 estão atendidos? E os três itens formam uma medida comum?
3. **Quanto custa saber.** Quanto levantamento de campo reduziria a incerteza que resta, e em que projetos?

**Tese.** O registro diverge do padrão legal, e a incerteza sobre o atendimento do inciso V se concentra nos projetos em que a responsabilidade do INCRA pela infraestrutura é clara, os de menos de quinze anos.

**Hipóteses.**

- **H1, publicação.** Entre os projetos que completaram quinze anos de criação depois de 01/06/2017, a busca no índice do DOU encontra ato de consolidação para menos de 5% deles. H1 só é testada se a busca passar no controle positivo do portão 2 (seção 11).
- **H2, registro.** Entre os projetos com quinze anos ou mais, a Superintendência explica a presença na fase 07 do SIPRA melhor que a idade do projeto, medida pela perda logarítmica média na metade confirmatória (seção 10). O resultado é descrito como diferença de registro entre Superintendências, nunca como prática delas.
- **H3, determinação.** A fração de projetos com o item água não determinado é maior entre os de menos de quinze anos que entre os de quinze anos ou mais. A diferença é avaliada com intervalo de bootstrap por componente (seção 10). A entropia média do estado da água (seção 8) é publicada ao lado.
- **H4, estrutura.** Nos projetos de setor puro, as frações de carência de acesso, energia e água têm um fator comum. H4 não faz parte da tese. Os dois resultados são publicados, e é H4 que decide se existe uma medida composta (seção 8).

**Quantidade estimada sem hipótese.** A curva de redução esperada da incerteza da água contra o número de formulários de campo, por classe legal e por Superintendência (seção 9). O artigo publica a curva e faz a leitura técnica dela, sem limiar de aceitação.

**O que contraria a tese.** Contrariam a tese:

- A busca encontra ato de consolidação para 5% ou mais dos projetos que completaram quinze anos depois de 01/06/2017.
- A idade explica a fase 07 tão bem quanto a Superintendência.
- A água é tão determinada nos projetos jovens quanto nos antigos.

## 4. Universo, unidade e data de referência

**Unidade.** O projeto de assentamento, representado pela união dos polígonos de mesmo código na camada pública de perímetros do INCRA de 06/10/2026.

**Universo.** Projetos federais com perímetro, das modalidades listadas no SIPRA para projetos federais de reforma agrária, com forma de obtenção diferente de Reconhecimento, e com ao menos 10 domicílios do CNEFE dentro do perímetro. A lista exata de prefixos é conferida contra o SIPRA no portão 1, porque a grafia de uma modalidade do protocolo anterior não existe no cadastro. Com Reconhecimento, o universo entra na sensibilidade.

**Data de referência.** 03/11/2026. A idade de cada projeto é contada até essa data.

**Marco legal e proxy.** A lei conta os quinze anos da implantação, mas o SIPRA público traz a data do ato de criação, que é anterior à implantação. A data de criação é usada como proxy declarada. O erro tem sinal conhecido: ela envelhece os projetos e aumenta a classe dos vencidos.

## 5. Situação legal e registro

Cada projeto recebe uma classe legal, e cada classe cita o trecho literal da norma que a define:

| Classe | Definição | Norma |
| --- | --- | --- |
| Na esfera do INCRA | Menos de quinze anos da criação na data de referência | Lei 8.629/1993, art. 17, § 6º. IN 106/2021, art. 7º |
| Vencido antes de 2017 | Quinze anos ou mais de criação em 01/06/2017 | Lei 8.629/1993, art. 17, § 7º. Decreto 9.311/2018, art. 47, § 2º, na redação do Decreto 10.166/2019 |
| Vencido depois de 2017 | Completou quinze anos de criação entre 01/06/2017 e a data de referência | Lei 8.629/1993, art. 17, § 6º. Decreto 9.311/2018, art. 47, caput, na redação do Decreto 10.166/2019. IN 149/2025, art. 1º, XLV |

Para cada projeto se registram também a fase no SIPRA e, quando localizado, o ato publicado no DOU que o consolida, afasta a consolidação ou a desfaz.

A conformidade é a coincidência entre a classe legal e o registro. Um projeto vencido na fase "Criado" e sem ato localizado é registrado como divergente. O artigo não decide se ele está consolidado de direito, porque a norma admite afastamento por decisão fundamentada (IN 106/2021, art. 7º, § 5º) e não exige que o afastamento seja publicado no DOU. Esse ponto é declarado como limite.

## 6. Verificação do inciso V

Cada item do inciso V recebe, em cada projeto, um intervalo para a fração de domicílios em carência e um de três estados: atendido, não atendido ou não determinado. O Anexo I da IN 106/2021 trata acesso, energia e água como itens separados, identificados como atendido ou não atendido. O artigo segue essa separação e não soma os itens.

### Água

- **Fonte.** Censo 2022, agregados por setor, forma principal de abastecimento.
- **Adequados.** Rede geral, poço profundo, poço raso e nascente.
- **Carência.** Carro-pipa, rios e açudes, e outra forma.
- **Chuva armazenada.** Entra só no limite superior da carência. A Lei 12.873/2013, art. 11, trata a cisterna como meio de acesso à água para consumo humano, destinado às famílias rurais atingidas pela seca ou pela falta regular de água, e a norma de consolidação não define abastecimento. Assim, a chuva não é contada como carência garantida nem como atendimento garantido.
- **Mistura com os vizinhos.** Num setor com fração de carência p e pureza própria f (a fração dos domicílios do setor que pertencem ao projeto, contando os demais assentamentos do setor como vizinhos), a carência dos domicílios do projeto fica entre max(0, (p − 1 + f)/f) e min(1, p/f). O intervalo do projeto é a média desses limites, ponderada pelos domicílios do projeto em cada setor.
- **Sigilo.** Primeiro, a recuperação exata por subtração. O que restar entra pelos limites de 1 e 2 domicílios.

### Energia elétrica

- **Medida.** Fração dos domicílios do CNEFE no perímetro sem unidade consumidora correspondente. Contam as unidades ativas das classes residencial e rural, de qualquer sistema, cujo ponto de conexão cai dentro do perímetro ou a até 100 m da borda.
- **Intervalo.** Faixas de 0 e 500 m na borda, mais uma margem de erro nos dois sentidos com fonte aberta (portão 3, seção 11).
- **Destinatário.** A energia não é obra do INCRA. O item é verificado porque é condição de consolidação, e a pendência se endereça a outro ente.

### Acesso

- **Medida.** Fração dos endereços de domicílio do CNEFE no perímetro a mais de 5 km da via de tráfego permanente mais próxima.
- **Via permanente.** Trecho do SNV com superfície pavimentada ou em implantação, ou via do OpenStreetMap das classes motorway, trunk, primary, secondary e tertiary, com os acessos dessas classes.
- **Intervalo.** Distâncias de 4 e 6 km, mais uma margem de erro nos dois sentidos com fonte aberta (portão 3, seção 11).
- **Marcações.** Projeto sem nenhuma via mapeada até 5 km é marcado como possível lacuna do mapa. A estrada interna do assentamento não é medida por dado público.

### Estado de cada item

- **Corte.** O corte é a maioria: o item é não atendido quando o limite inferior da carência passa de 0,5, atendido quando o limite superior fica abaixo de 0,5, e não determinado nos demais casos. A justificativa é que o Anexo I classifica o projeto inteiro como atendido ou não atendido sem fixar fração, e a maioria é a leitura mínima de que o projeto como um todo está nessa condição.
- **Sensibilidade.** Os cortes de 0,3 e 0,7 entram como sensibilidade.
- **Intervalos.** São sempre publicados, para que o leitor possa aplicar outro corte.
- **Limite declarado.** No estudo de simulação, a classe de muitos projetos mudou ao longo da grade de cortes.

## 7. Distribuição e agregação

**Distribuição, sem limiar de aceitação.** O artigo não fixa teto para a fração não determinada. Publica a distribuição e faz a leitura técnica dela, em duas camadas.

1. **Identificação, sem suposição.**
   - Para cada item e para cada grupo (classe legal, Superintendência e classe legal dentro de cada Superintendência), o artigo publica a distribuição das larguras dos intervalos e a distribuição da posição do corte dentro de cada intervalo: (0,5 − limite inferior) / (limite superior − limite inferior), nos projetos não determinados.
   - Publica também as contagens e as frações dos três estados.
2. **Modelo declarado, como sensibilidade.** A probabilidade de cada estado sob a classe de prioris da seção 8.

   Essa camada é rotulada como dependente de suposição e nunca substitui a primeira.

**Agregação.** Por grupo, a taxa ajustada de Alkire e Foster com corte k = 1 e pesos iguais (M0), que é a média das frações de itens não atendidos, publicada com os seus limites. Os limites saem dos dois extremos dos três itens. O M0 não é chamado de índice de carência. Grupos só são comparados quando a ordem entre eles se mantém em toda a grade de cortes e em todo o intervalo, ou seja, quando um domina o outro.

**O que o artigo não faz.** Não ordena projetos, não prioriza demandas e não diz o que o INCRA ou uma Superintendência fazem ou fariam. Onde a pendência e a classe legal se combinam, o texto diz a quem a norma endereça o item e que a evidência pode instruir um pedido. Não diz que será usada.

## 8. Estrutura dos itens e camada bayesiana

**Projetos de setor puro.** Um projeto é de setor puro quando ao menos 90% dos seus domicílios estão em setores dos quais ele ocupa 90% ou mais. Neles, a carência de água dos domicílios do projeto é observada quase sem mistura. O subconjunto não é aleatório: no teste de viabilidade, os projetos de setor puro eram maiores e um pouco mais antigos que os demais, e quase nenhum tinha menos de quinze anos. O artigo publica a comparação estrutural entre o subconjunto e o universo (ano de criação, domicílios, capacidade, distância à cidade e Superintendência), e toda análise ajustada no subconjunto declara esse viés.

**H4, fator comum.**

- **Medida.** Nos projetos de setor puro da metade exploratória (seção 10), a fração do primeiro autovalor da matriz de correlação das três carências no ponto central.
- **Teste.** Permutação independente das três colunas, com 1.000 permutações e nível de 5%.
- **Confirmação.** O mesmo teste nos projetos de setor puro da metade confirmatória, com as cargas do primeiro componente de mesmo sinal nas duas metades.
- **Critério.** H4 se sustenta se as duas metades rejeitarem a independência e as cargas tiverem o mesmo sinal.
- **Complemento.** A informação mútua entre os estados binários dos itens é publicada ao lado, como complemento. No teste de viabilidade, ela só detectou dependência forte.

**Medida composta, condicional.** Se, e só se, H4 se sustentar, o artigo publica uma medida composta descritiva: o escore do primeiro componente, com as cargas da metade exploratória, aplicado a cada projeto com o intervalo propagado dos três itens. A medida descreve. Não ordena projetos nem prioriza demandas. Se H4 não se sustentar, não há medida composta, e os três itens seguem em separado.

**Classe de prioris.** Para a carência de água q dos domicílios do projeto dentro do seu intervalo identificado, ficam fixadas agora:

- Uniforme no intervalo.
- Triangular com moda no ponto central (a suposição de carência uniforme no setor).
- Triangular com moda em cada extremo.
- **Modelo auxiliar, condicional a H4 na metade exploratória.** Normal truncada ao intervalo, centrada na previsão de uma regressão linear da água sobre energia, acesso e Superintendência, ajustada nos projetos de setor puro da metade exploratória, com o desvio padrão dos resíduos. A calibração é conferida nos projetos de setor puro da metade confirmatória, pelo escore de Brier da probabilidade de carência majoritária.

**Saídas por projeto.** Para cada priori, o artigo publica as saídas abaixo e a faixa de cada saída sobre a classe de prioris, que é a sensibilidade por Bayes robusto:

- a probabilidade de carência majoritária, P(q ≥ 0,5).
- a entropia do estado em bits, H = −p log₂ p − (1 − p) log₂(1 − p), com p = P(q ≥ 0,5).
- a divergência de Kullback-Leibler da priori em relação à uniforme.

O problema tem identificação parcial: dentro do intervalo, o que dá forma à distribuição é a priori, e mais dado público não a concentra. Por isso a camada bayesiana separa a parte da incerteza que o dado resolve (a largura do intervalo) da que só a suposição resolve, e nunca substitui a camada de identificação.

## 9. Quanto custaria saber

**Natureza.** É uma recomendação de desenho, não um uso. Nenhuma fonte mostra hoje um levantamento por lote que registre a forma de abastecimento nas categorias do Censo, e o artigo não afirma que haverá um.

**Valor da informação.** Num projeto com a água não determinada, observar n lotes sorteados ao acaso troca a priori de q pela posteriori, com verossimilhança binomial (hipergeométrica quando n passar de 10% das famílias do projeto). O valor de n lotes é a redução esperada da entropia do estado da água: a entropia da priori menos a esperança da entropia da posteriori sobre os resultados possíveis da amostra. Como a amostra observa q diretamente, ela quebra a não identificação, e o ganho vem do dado e não da priori.

**Otimização.** Cada projeto não determinado pode receber 0, 5, 10, 20 ou 40 lotes, com custo de um formulário por lote. A escolha de uma opção por projeto que maximiza a redução total esperada da entropia, dado um teto de formulários, é o problema da mochila de múltipla escolha, resolvido de forma exata por programação dinâmica com custos inteiros.

**Saídas.**

- A curva de redução esperada da entropia contra o teto, para os tetos de 500, 1.000, 2.000 e 4.393 formulários. O último é a meta de formulários do plano de trabalho para 2026 e 2027, usada só como escala de referência.
- A mesma curva por classe legal e por Superintendência, com a parte da redução que cai nos projetos da esfera do INCRA.
- O número esperado de projetos que passam a ter o estado da água decidido com probabilidade de 90% ou mais.
- A faixa de cada saída sobre a classe de prioris da seção 8.

O artigo não fixa limiar para a curva. Publica a curva e faz a leitura técnica dela.

## 10. Higienização e divisão da amostra

**Higienização coluna a coluna.** Antes de qualquer cálculo de carência, cada variável usada passa por uma conferência técnica, e cada problema encontrado vira regra escrita e justificada, registrada como desvio. O script reporta só métricas de qualidade (contagens, frações faltantes, inconsistências), nunca carência por projeto. As conferências mínimas são:

| Fonte | Conferência |
| --- | --- |
| Censo 2022 por setor | Soma das formas de abastecimento contra o total de domicílios particulares permanentes ocupados. Marcadores de sigilo e valores ausentes. Setores sem correspondência na malha |
| CNEFE 2022 | Espécie de endereço, domicílios coletivos, endereços sem coordenada e endereços cujo código de setor não existe na malha (resolvidos pela malha). Diferença de denominador entre domicílios do CNEFE, que incluem vagos, e domicílios ocupados do Censo, com regra para a pureza própria |
| SIPRA | Projetos com famílias acima da capacidade. Datas de criação faltantes ou futuras. Fases fora do dicionário. Prefixos de modalidade |
| Perímetros do INCRA | Geometria inválida, polígono repetido, código com vários polígonos, perímetro sem projeto no SIPRA, sobreposição entre projetos |
| BDGD da ANEEL | Unidades duplicadas, situação de atividade, classes, coordenadas fora do município |
| SNV e OpenStreetMap | Classes e superfície, trechos sem geometria, duplicidade entre as duas fontes |

**Divisão exploratória e confirmatória.** Uma só divisão vale para H2, H4 e o modelo auxiliar.

- **Sorteio.** 30% das componentes conexas do grafo entre projetos e setores censitários (dois projetos ficam na mesma componente quando dividem um setor) vão à metade exploratória, com estratificação por Superintendência e semente 20261112.
- **Exploração.** Na metade exploratória se escolhem a forma funcional da idade e a codificação da Superintendência para H2, se faz o teste de H4 e se ajusta o modelo auxiliar.
- **Registro.** Os modelos de H2, o resultado de H4 na metade exploratória e o modelo auxiliar são congelados e registrados como desvio antes de abrir a metade confirmatória.
- **Avaliação de H2.** H2 se sustenta se o intervalo de bootstrap por componente da diferença de perda logarítmica média, idade menos Superintendência, ficar acima de zero na metade confirmatória.

O bootstrap por componente dá também o intervalo de H3.

## 11. Portões

| Ordem | Portão | Data | Passa se | Se não passar |
| --- | --- | --- | --- | --- |
| 1 | Classificação legal pelo texto literal, com tabela do que cada norma determina e do que deixa em aberto, e lista de prefixos conferida | 12/11/2026 | Toda classe cita trecho literal vigente | A classe sem trecho sai |
| 2 | Sensibilidade da busca no DOU, com as frases fixas das minutas da IN 106/2021 e divisão mensal de 2022 a 2024 | 12/11/2026 | Recupera as Resoluções CDR SR(27) nº 176/2018 e SR(30) nº 548/2020, e todo recorte fica abaixo do teto de resultados da busca | H1 não é testada e a coluna do DOU passa a se chamar "sem ato no índice" |
| 3 | Margens de erro de energia e acesso nos dois sentidos, com fonte aberta, e simulação com erro de ±0,10 | 12/11/2026 | Nenhum falso "atendido" na simulação | O item fica só descritivo, com intervalo e sem estado |
| 4 | Pedido ao INCRA, pela Lei de Acesso à Informação, sobre o significado da fase 07 e a publicação dos afastamentos | Envio até 12/11/2026, resposta até 18/12/2026 | Resposta recebida | A fase 07 é tratada como não documentada |
| 5 | Higienização coluna a coluna concluída e regras registradas | Antes do cálculo de carência | Todas as conferências da seção 10 com regra escrita | Nenhum cálculo de carência começa |
| 6 | Registro, na metade exploratória, dos modelos de H2, do resultado de H4 e do modelo auxiliar | Antes de abrir a metade confirmatória | Registro com data | H2 e H4 não são testadas, e o modelo auxiliar não é usado |
| 7 | Conferência do código da camada bayesiana e da programação dinâmica sobre carência sintética, com a probabilidade, a entropia e a curva batendo com cálculo independente | Antes do cálculo com os dados reais | Diferença numérica abaixo de 10⁻⁶ | As seções 8 e 9 não são calculadas |

## 12. Sensibilidades

| Dimensão | Regra principal | Alternativas |
| --- | --- | --- |
| Universo | Sem Reconhecimento | Com Reconhecimento. Sem os projetos de maioria urbana |
| Tamanho mínimo | 10 domicílios | 30 domicílios |
| Marco da idade | Data de criação | Criação mais um e mais dois anos, como aproximação da implantação |
| Corte dos itens | 0,5 | 0,3 e 0,7 |
| Água: poço raso e nascente | Adequados | Carência |
| Energia: borda | 100 m | 0 e 500 m |
| Acesso: distância | 5 km | 2 e 10 km |
| Distribuição dentro do intervalo | Só identificação | Classe de prioris da seção 8 |
| Setor puro | 90% dos domicílios em setores com 90% ou mais do projeto | 80% e 95% |

## 13. Estudo de simulação e teste de viabilidade

Antes do cálculo com os dados reais, as seções 6 a 9 rodam sobre a estrutura real com carência sintética. A simulação confere quatro coisas:

- Se os limites contêm a verdade.
- Se a pureza própria elimina os erros de classe causados por assentamentos que dividem setor.
- Se as margens de energia e acesso evitam falso "atendido".
- Se o código faz o que este protocolo diz.

Nenhum corte é ajustado pela simulação.

O teste de viabilidade de 03/11/2026, feito numa amostra de 20% das componentes com a estrutura real e carência sintética gerada por um fator latente, mostrou cinco coisas:

- Há 814 projetos de setor puro no universo.
- O teste de fator rejeita a independência em 3,5% das vezes sob a hipótese nula e detecta dependência moderada em 85% das vezes com o tamanho da amostra.
- A informação mútua sobre os estados binários rejeita em 5,0% sob a nula e só detecta dependência forte.
- O modelo auxiliar só ajuda quando a dependência entre os itens é forte.
- A programação dinâmica resolve a mochila do universo em menos de um segundo.

Esses números são de dado sintético e não antecipam o resultado real.

## 14. Limites declarados

- O SIPRA público traz a criação e não a implantação, e a fase 07 não tem definição publicada.
- A norma não exige publicação no DOU do afastamento da consolidação, por isso "sem ato localizado" não equivale a "não consolidado".
- O setor censitário mistura assentados e vizinhos, e a água é conhecida só dentro de um intervalo, largo nos projetos de pureza baixa.
- O Censo mede a forma principal de abastecimento, não a qualidade nem a regularidade da água.
- O ponto de conexão da unidade consumidora não é a casa. A proximidade a uma via ou a uma rede mede proximidade, não trânsito nem ligação.
- O OpenStreetMap tem lacunas, sobretudo na Amazônia, e a estrada interna não é medida.
- Os projetos de setor puro são maiores e mais antigos que os demais, e quase não existem entre os de menos de quinze anos, de modo que o modelo auxiliar não pode ser validado justamente nos projetos da esfera do INCRA.
- Dentro do intervalo identificado, a camada bayesiana depende da priori.
- A otimização dos levantamentos é recomendação de desenho, sem fonte de levantamento por lote.
- As fontes têm datas de 2022 a 2026.

## 15. O que saiu da versão 1.0 e por quê

| Saiu | Motivo |
| --- | --- |
| Nota composta de água, energia e acesso | A energia não é obra do INCRA, e uma soma compensatória deixa um item compensar outro, enquanto a norma trata os itens em separado e o destinatário muda por tipo de obra. A medida composta só volta se os dados mostrarem um fator comum (H4) e, mesmo assim, como descrição |
| Conjunto de pesos (pesos iguais, CRITIC e AHP Gaussiano) e consulta por AHP | Com carência sintética, a indecisão causada pelos pesos ficou entre 0,8% e 1,8%. Sob a hipótese nula sem carência de água, o peso que o CRITIC dá à água variou com a pureza dos setores de 0,463 a 0,275, ou seja, mede a qualidade da medição e não a carência. O CRITIC fica, no máximo, como contraexemplo descritivo |
| Ordem relativa e conjunto prioritário de 20% por Superintendência | A indecisão pela composição dos setores deixou de 37% a 72% dos projetos indecididos na simulação |
| Escolha de vistorias pelo pior caso e regras de referência | A meta de formulários do plano de trabalho é de supervisão ocupacional para atualizar o cadastro, sem registro de forma de abastecimento nem controle dos lotes pela frente. A otimização volta na seção 9 como recomendação de desenho, pelo valor esperado da informação |

## 16. Desvios

Nenhum desvio registrado até esta versão.

## 17. Referências

ALKIRE, S.; FOSTER, J. Counting and multidimensional poverty measurement. *Journal of Public Economics*, v. 95, n. 7-8, p. 476-487, 2011. DOI 10.1016/j.jpubeco.2010.11.006.

BRASIL. Lei nº 8.629, de 25 de fevereiro de 1993, com a redação da Lei nº 13.465, de 11 de julho de 2017.

BRASIL. Lei nº 12.873, de 24 de outubro de 2013.

BRASIL. Decreto nº 9.311, de 15 de março de 2018, com a redação do Decreto nº 10.166, de 10 de dezembro de 2019.

IBGE. *Censo Demográfico 2022*: agregados por setores censitários, malha de setores e Cadastro Nacional de Endereços para Fins Estatísticos. Rio de Janeiro: IBGE.

INCRA. Instrução Normativa nº 106, de 18 de outubro de 2021, com a alteração da Instrução Normativa nº 145, de 2024.

INCRA. Instrução Normativa nº 149, de 16 de abril de 2025.

INCRA. Instrução Normativa nº 150, de 16 de abril de 2025.

INCRA. Camada de perímetros dos projetos e relação de projetos (SIPRA).
