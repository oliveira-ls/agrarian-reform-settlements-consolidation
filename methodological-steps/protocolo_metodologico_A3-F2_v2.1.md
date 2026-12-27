# Protocolo metodológico do Artigo 3 · versão 2.1

03/11/2026 · Pedro Carvalho Brom (líder do Artigo 3)

## 1. Para que serve e regra de registro

Este protocolo fixa, antes de qualquer cálculo de carência com os dados reais e antes de qualquer leitura do texto completo do Diário Oficial da União (DOU), as regras que o Artigo 3 vai seguir. Ele substitui a versão 2.0, registrada no mesmo dia, depois de um parecer de revisão do protocolo e de um levantamento do estado da arte de acesso aberto. A seção 16 lista o que mudou da versão 2.0 para esta. As versões 1.0 e 2.0 ficam como histórico.

**Regra de registro.**

1. O protocolo é versionado no repositório da frente antes de qualquer cálculo de carência e antes da varredura do XML do DOU. O commit, com data, é a evidência do material e métodos.
2. Até o registro, os dados só serviram para engenharia e auditoria de estrutura (chaves, contagens, cobertura, pureza dos setores, datas e fases do SIPRA), para a busca no índice do DOU e para simulação com carência sintética. Nenhuma variável de água, energia ou acesso foi lida por assentamento, e o XML do DOU foi só baixado.
3. Os cortes e as regras abaixo são fixos. Os valores alternativos entram só como sensibilidade.
4. Todo resultado previsto é publicado, inclusive os que contrariam a tese.
5. Mudança depois do registro entra na tabela de desvios (seção 16), com data, regra alterada e motivo, antes de qualquer cálculo afetado.

**O que já se sabia na data do registro.** O quadro abaixo declara, para cada pergunta, o que a auditoria de estrutura já tinha mostrado. Só as perguntas marcadas como confirmatórias dependem de dado ainda não visto.

| Pergunta | Já se sabia | Ainda não visto | Natureza |
| --- | --- | --- | --- |
| Fase do SIPRA por classe legal | Entre os vencidos, poucos estão na fase 07 (13 dos 1.915 projetos com 30 ou mais famílias que venceram depois de 01/06/2017, 385 dos 3.114 criados antes de 01/06/2002) | Nada | Descrição |
| Ato de consolidação no DOU dos vencidos depois de 01/06/2017 (H1) | A busca no índice do DOU não achou ato que consolide projeto nomeado em 2018 a 2021 e em 2025 e 2026, e não alcança 2002 a 2017 | O texto completo de 2002 a 2026 | Confirmatória |
| Fase 07 por Superintendência (H2) | A fração dos vencidos na fase 07 vai de 0 a 0,538 entre Superintendências | Nada | Exploratória declarada |
| Indeterminação da água (H3) | Os projetos antes do prazo legal estão quase todos em setores misturados | A carência de água | Confirmatória quanto ao efeito da classe legal além da pureza |
| Dependência entre itens (H4) | Nada | As três carências | Confirmatória |

## 2. O problema

A Lei 8.629/1993 (art. 17, § 6º, incluído pela Lei 13.465/2017) considera consolidado o projeto de assentamento que atinge quinze anos de sua implantação, salvo decisão fundamentada do INCRA. A Instrução Normativa INCRA nº 106/2021, em vigor desde 03/11/2021, define a consolidação no art. 2º como o ato que "podendo ocorrer por força de lei ou por meio de ato administrativo específico", encerra "os investimentos em infraestrutura de atribuição do Incra". São duas vias.

- **Por prazo (art. 7º).** O projeto se considera consolidado após quinze anos da implantação, "independentemente do cumprimento dos requisitos". A diretoria identifica o projeto, a Superintendência atualiza o SIPRA, e a consolidação é publicada por portaria (§§ 1º a 3º), cuja cópia vai à prefeitura e ao estado (§ 4º). A Superintendência pode afastar a consolidação por decisão fundamentada aprovada pela diretoria (§ 5º).
- **Por ato (art. 8º).** "Ressalvado o disposto no art. 7º", a consolidação exige requisitos, entre eles "a viabilização de meios de acesso no Projeto de Assentamento que permitam o trânsito de pessoas e o escoamento da produção, bem como a instalação de energia elétrica e abastecimento de água" (inciso V), verificados pelo relatório do Anexo I, que classifica cada item como atendido ou não atendido. O ato encerra os investimentos do INCRA (§ 1º), e os investimentos do inciso V "deverão ser priorizados pelos entes federativos competentes pela sua implantação" (§ 4º).

A IN 149/2025 restringe a infraestrutura de atribuição do INCRA à estrada vicinal e ao abastecimento de água para consumo humano (art. 3º, I e II). A energia não é obra do INCRA.

Para quem encaminha uma demanda de água ou de estrada num assentamento, a pergunta é dupla: o projeto já passou o prazo legal de consolidação, e o item está de fato atendido? Duas dificuldades tornam a resposta incerta.

- **O registro.** O SIPRA público mostra muitos projetos com mais de quinze anos ainda na fase "Criado". O dicionário oficial define as fases só de 00 a 06, e a fase 07 aparece no cadastro sem definição publicada.
- **A medida.** A água do Censo 2022 existe só por setor censitário, e a maioria dos assentamentos divide setor com vizinhos, de modo que a fração de domicílios sem abastecimento adequado dentro do assentamento só é conhecida dentro de um intervalo. Energia e acesso são medidos por endereço, com erro de localização e de cobertura das bases.

## 3. Pergunta, tese, hipóteses e quantidades

**Título de trabalho.** Quem responde, o que se sabe e quanto custa saber: consolidação legal e infraestrutura nos assentamentos da reforma agrária com dados públicos.

**Pergunta, em três partes.**

1. **Quem responde.** O registro público dos projetos (SIPRA e DOU) acompanha o prazo legal de consolidação?
2. **O que se sabe.** Em cada projeto, o dado público decide se acesso, energia e água estão atendidos, e o quanto da indecisão vem da inserção censitária do projeto?
3. **Quanto custa saber.** Quanto levantamento de campo reduziria a indecisão que resta, e em que projetos?

**Tese.** O registro público não acompanha o prazo legal de consolidação, e o dado público decide pouco sobre a infraestrutura dos projetos antes do prazo legal. O artigo mede quanto dessa indecisão vem da inserção censitária dos projetos e quanto a classe legal acrescenta.

**Hipóteses confirmatórias.**

- **H1, publicação.** Menos da metade dos projetos vencidos depois de 01/06/2017 tem ato de consolidação localizado no DOU de 2002 a 2026. A metade é o limiar porque a lei manda consolidar todos, e a tese de que o registro não acompanha a lei se sustenta se a maioria não tem ato publicado. A classe vencida até 01/06/2017 fica fora de H1. De 31/12/2019 a 02/11/2021, a IN 99/2019 mandava consolidá-la no SIPRA (art. 89, § 2º), sem ato publicado, de modo que a falta de ato no DOU nessa classe pode ser cumprimento da norma e não lacuna de registro. Para ela, a medida é a fase do SIPRA, já conhecida na data do registro, e o resultado é descrição. H1 só é testada se a busca passar no portão 2.
- **H3, classe legal além da pureza.** Condicional a uma função da pureza própria do projeto (spline cúbica natural com quatro graus de liberdade), a classe legal melhora a previsão do estado não determinado da água. Critério: o intervalo de bootstrap de 95% do ganho de perda logarítmica média, na parte confirmatória, fica acima de zero. Qualquer dos dois resultados é publicado. Se a classe não acrescentar, o artigo publica que a indecisão nos projetos antes do prazo é produto da inserção censitária deles.
- **H4, dependência condicional entre itens.** Nos projetos de setor puro, as carências de acesso, energia e água têm dependência que permanece depois de condicionar à distância à cidade e à Superintendência. Critério: ao menos uma das três correlações parciais tem intervalo de bootstrap de 95% que exclui zero na parte confirmatória.

**Quantidades estimadas sem hipótese.**

- **Concordância entre registro e publicação.** A tabela que cruza a fase 07 (sim ou não) com o ato localizado no DOU (sim ou não), por classe legal e por regime normativo (antes e depois de 03/11/2021), com intervalos de Wilson.
- **H2 exploratória declarada.** A heterogeneidade entre Superintendências na presença da fase 07, condicional à idade (seção 10). Como a fração por Superintendência já foi vista, o resultado é descrito como diferença de registro entre Superintendências, nunca como prática delas, e não entra na tese.
- **Curvas de custo.** O ganho esperado de informação e o valor esperado da informação amostral contra o número de formulários (seção 9).

**O que contraria a tese.**

- A maioria dos projetos vencidos depois de 01/06/2017 tem ato de consolidação localizado no DOU (H1).
- O dado público decide o estado da água nos projetos antes do prazo tão bem quanto nos vencidos, o que se lê na distribuição da seção 7.

## 4. Universo, unidade e datas

**Unidade.** O projeto de assentamento, representado pela união dos polígonos de mesmo código na camada pública de perímetros do INCRA de 06/10/2026.

**Universo.** Projetos federais com perímetro, com forma de obtenção diferente de Reconhecimento e com ao menos 10 domicílios do CNEFE dentro do perímetro, das modalidades de projeto de reforma agrária criado pelo INCRA na legenda do dicionário do SIPRA: PA, PAE, PDS, PCA, PIC, PAC, PAQ, PAD, PAR, PAF, PC e PDAS. Os projetos com prefixo fora da legenda são decididos caso a caso, e entram os de forma de obtenção Desapropriação, porque desapropriar por interesse social para fins de reforma agrária é competência da União (Constituição, art. 184). Fica fora todo projeto citado em ato do INCRA que reconhece projeto criado por outro ente com a cláusula "visa tão-somente a participação dos assentados classificáveis no Programa de Fortalecimento da Agricultura Familiar - PRONAF, no Grupo A", ainda que o SIPRA registre outra forma de obtenção, porque esse reconhecimento não traz o projeto para a esfera do INCRA. Com essas regras, fixadas no portão 1, e com cada endereço contado uma vez por projeto desde 06/11/2026 (seção 16), o universo tem 7.134 projetos. Os excluídos pelo mínimo de domicílios são publicados por Superintendência e por classe legal.

**Datas.**

- **Referência da classe legal:** 03/11/2026. Como sensibilidade, a classe é recalculada na data de referência do Censo 2022, para alinhar com a medida da água.
- **SIPRA:** relação de 06/03/2026. Ato publicado depois dessa data é marcado e não conta como divergência.
- **DOU:** Seção 1, de 01/2002 até o último mês disponível na data da varredura.

**Datas das bases e direção do viés possível.** As bases têm datas de referência de 2017 a 2026. Cada cruzamento entre bases de datas diferentes tem a direção do viés possível declarada, e a que pode ser testada entra como sensibilidade (seção 12).

| Base | Referência | Cruzamento | Direção possível do viés | Tratamento |
| --- | --- | --- | --- | --- |
| CNEFE | Censo 2022 | Com a BDGD | Domicílio construído depois de 2022 não está no CNEFE, e a unidade consumidora dele pode ser casada com um domicílio de 2022 sem energia, o que reduz a carência medida, no sentido do falso "atendido" | Declarado, com a contagem de unidades consumidoras sem domicílio do CNEFE próximo, por projeto |
| BDGD | Versão mais recente de cada distribuidora, de 2022 a 2025 (99 das 104 em 31/12/2025) | Com o CNEFE | A versão de 2022 ou 2023 não traz ligações posteriores, o que infla a carência | Sensibilidade só com as distribuidoras de versão 31/12/2025 |
| SNV | Julho de 2026 | Com o CNEFE | Via pavimentada depois de 2022 conta para o domicílio de 2022. Para a pergunta sobre o estado atual, isso é correto, e o que fica defasado é o conjunto de domicílios | Declarado |
| OpenStreetMap | Dados até 05/10/2026 | Com o CNEFE | Mesmo caso do SNV. A omissão de vias infla a carência | Margem de omissão (seção 6) |
| Perímetros e SIPRA | 06/10/2026 e 06/03/2026 | Com o CNEFE | Projeto criado ou ocupado depois de 2022 tem poucos domicílios no CNEFE e sai pelo mínimo de 10 domicílios | Excluídos publicados por Superintendência e por classe legal |
| Cadastro Único, famílias assentadas | Agosto de 2026 | Com a BDGD, por município | Só famílias inscritas, cadastro voltado à baixa renda, autodeclarado, e as famílias assentadas do município incluem projetos fora do universo. Se as inscritas tiverem mais carência que as demais, a referência aumenta a margem | Censo Agropecuário como sensibilidade. Declarado |
| Censo Agropecuário | 2017 | Com a BDGD, por município | Anterior às ligações do Programa Luz para Todos de 2023 a 2026, o que tende a dar carência maior que a atual e a aumentar a margem. Estabelecimento não é domicílio, e o assentado com título definitivo aparece como proprietário | Só sensibilidade. Declarado |

Os vieses possíveis das duas referências de energia apontam para margem maior. Margem maior troca "atendido" por "não determinado", o que favorece a tese de que o dado público decide pouco. Por isso a ablação sem margem (seção 12) é publicada ao lado do resultado principal, com essa leitura explícita.

**Marco legal e proxy.** A lei conta os quinze anos da implantação, e o SIPRA público traz a data do ato de criação, anterior à implantação. A data de criação é a proxy declarada. Ela envelhece os projetos e aumenta a classe dos vencidos. A sensibilidade soma um e dois anos à criação.

## 5. Situação legal e registro

**Classes legais**, cada uma com o trecho literal que a define:

| Classe | Definição | Norma |
| --- | --- | --- |
| Antes do prazo legal | Menos de quinze anos da implantação, aproximada pela data de criação (seção 4), na data de referência | Lei 8.629/1993, art. 17, § 6º. IN 106/2021, art. 7º |
| Vencido até 01/06/2017 | Quinze anos ou mais de criação em 01/06/2017, com consolidação devida até 01/06/2020 | Lei 8.629/1993, art. 17, § 7º. Decreto 9.311/2018, art. 47, § 2º, na redação do Decreto 10.166/2019 |
| Vencido depois de 01/06/2017 | Completou quinze anos da implantação, aproximada pela data de criação (seção 4), entre 01/06/2017 e a data de referência | Lei 8.629/1993, art. 17, § 6º. Decreto 9.311/2018, art. 47, caput, na redação do Decreto 10.166/2019. IN 149/2025, art. 2º, XLV |

O nome "antes do prazo legal" substitui o anterior porque a atribuição do INCRA se restringe à estrada vicinal e à água.

**Leitura jurídica fixada no portão 1**, com três entradas explícitas:

1. O inciso V do art. 8º da IN 106/2021 é requisito só da consolidação por ato. Para os vencidos, a verificação do inciso V não muda a situação legal.
2. O fim dos investimentos de atribuição do INCRA nas duas vias tem fundamento literal no art. 2º da IN 106/2021, e o § 1º do art. 8º o reforça na via por ato.
3. A quem se endereça a infraestrutura dos projetos vencidos é ponto que a norma deixa em aberto. O § 4º do art. 8º fala dos investimentos do inciso V na via por ato, e o § 4º do art. 7º só manda enviar a portaria à prefeitura e ao estado. O artigo diz que a evidência pode instruir o endereçamento ou um pedido de afastamento, não que a norma o determina.

**Fase 07.** A fase 07 é tratada como consolidado. Duas evidências públicas e indiretas sustentam isso. O ano mediano de criação cai de fase em fase (03: 2007, 04: 2002, 05: 1999, 06: 1997, 07: 1991). E dois atos conhecidos são coerentes: uma consolidação anulada em 2020 segue na fase 07, e uma revogada em 2018 voltou à fase 06. A sensibilidade trata a fase 07 como não documentada. A fase 10 (4 projetos, sem definição) é publicada à parte e excluída de H2.

**Atos procurados no DOU.** Portaria de consolidação pela via do art. 7º, publicada por providência da Diretoria de Desenvolvimento e Consolidação de Projetos de Assentamento depois da aprovação do Conselho Diretor (§ 3º), de qualquer signatário, resolução do Conselho Diretor, resolução de Comitê de Decisão Regional e portaria de Superintendente que consolide projeto nomeado, e ato de qualquer forma (portaria, resolução ou decisão) que afaste ou anule a consolidação de projeto nomeado. Os regimes antes e depois de 03/11/2021 (entrada em vigor da IN 106/2021, que revogou os arts. 88 e 89 da IN 99/2019) são relatados em separado. A varredura do XML de 07/01/2002 a 26/10/2026 encontrou uma única alteração da IN 106/2021, a IN 145/2024, que muda só o § 2º do art. 8º, e nenhuma revogação.

**Ligação entre ato e projeto.** Pelo código SIPRA quando o ato o traz. Na falta dele, pelo nome do projeto normalizado (sem acentos, caixa e prefixo de modalidade) e pelo município. Um projeto ligado a mais de um candidato fica como ambíguo e sai da contagem principal. Uma amostra de 100 ligações é codificada por duas pessoas, e a precisão e a concordância entre elas são publicadas.

**Conjunto de referência e sensibilidade da busca (portão 2).** Antes da varredura completa, monta-se um conjunto de atos conhecidos de cada tipo, localizados por busca no índice do DOU e em fontes abertas, inclusive as Resoluções CDR SR(27) nº 176/2018 e SR(30) nº 548/2020. A sensibilidade da varredura do XML é a fração desse conjunto que ela recupera e liga ao projeto certo.

## 6. Verificação dos itens

Cada item (acesso, energia, água) recebe, em cada projeto, um intervalo para a fração de domicílios em carência e um de três estados: atendido, não atendido ou não determinado. Os itens não são somados. Para os projetos antes do prazo legal, o estado responde ao requisito do inciso V. Para os vencidos, é evidência para o endereçamento, nos termos da seção 5.

### Água

- **Fonte.** Censo 2022, agregados por setor, forma principal de abastecimento.
- **Adequados.** Rede geral, poço profundo, poço raso e nascente.
- **Carência.** Carro-pipa, rios e açudes, e outra forma.
- **Chuva armazenada.** Entra só no limite superior da carência. A Lei 12.873/2013, art. 11, trata a cisterna como meio de acesso à água "para o consumo humano e animal e para a produção de alimentos", destinado às "famílias rurais de baixa renda atingidas pela seca ou falta regular de água", e a norma de consolidação não define abastecimento.
- **Mistura com os vizinhos.** Num setor com fração de carência p e pureza própria f (fração dos domicílios do setor que pertencem ao projeto, contando os demais assentamentos do setor como vizinhos), a carência dos domicílios do projeto fica entre max(0, (p − 1 + f)/f) e min(1, p/f). São os limites clássicos da inferência ecológica para tabelas 2 por 2, apresentados em Jiang e coautores (2020) e Molinari (2020). O intervalo do projeto é a média dos limites, ponderada pelos domicílios do projeto em cada setor.
- **Incerteza da pureza.** A pureza vem de contagens do CNEFE, que incluem domicílios vagos e de uso ocasional, e p vem dos domicílios ocupados do Censo. Com d_p domicílios particulares do CNEFE no projeto, d_s no setor e o_s ocupados no Censo, os vagos do setor são v_s = max(0, d_s − o_s), e a pureza fica entre f_min = max(0, (d_p − v_s)/o_s), com todos os vagos no projeto, e f_max = min(1, d_p/o_s), sem vagos no projeto. A regra proporcional d_p/d_s fica entre as duas. Os limites da carência são calculados nos dois extremos, e o intervalo do projeto é a união. O intervalo é, portanto, identificado sem supor onde estão os vagos.
- **Sigilo.** Primeiro, a recuperação exata por subtração. O que restar entra pelos limites de 1 e 2 domicílios.

### Energia elétrica

- **Medida.** Fração dos domicílios do CNEFE no perímetro sem unidade consumidora correspondente. Contam as unidades ativas das classes residencial e rural, de baixa e de média tensão e de qualquer sistema, inclusive os sistemas individuais e os microssistemas isolados, uma vez por código de unidade, cujo ponto de conexão cai dentro do perímetro ou a até 100 m da borda.
- **Intervalo.** Faixas de 0 e 500 m na borda. A omissão de unidades consumidoras só infla a carência.
- **Margem do falso "atendido" (portão 3).** Medida contra duas referências oficiais abertas, por município. A principal é o Cadastro Único de agosto de 2026, famílias assentadas da reforma agrária, tipo de iluminação, com "sem energia" para óleo, querosene ou gás, vela e outra forma, e "elétrica sem medidor" relatada à parte, porque tem energia sem unidade consumidora. A sensibilidade é o Censo Agropecuário 2017, estabelecimentos de "concessionário(a) ou assentado(a) aguardando titulação definitiva" sem energia elétrica. Em cada município com ao menos 30 domicílios do CNEFE dentro de perímetros da parte exploratória e 30 famílias assentadas no Cadastro Único, calcula-se a diferença entre a fração sem energia da referência e a fração sem unidade consumidora da BDGD. A margem medida é o percentil 90 das diferenças positivas, ponderado pelas famílias da referência. A margem aplicada é a maior entre 0,10 e a medida, somada ao limite superior da carência antes de declarar "atendido". A medida é feita depois do portão 7, só na parte exploratória, e congelada no portão 6.
- **Destinatário.** Outro ente, porque a energia não é obra do INCRA. O Decreto 11.628/2023, na redação do Decreto 12.964/2026, põe "os assentamentos rurais" entre as prioridades do Programa Luz para Todos (art. 3º, parágrafo único, IV) e prevê a extensão de redes e, nas regiões remotas da Amazônia Legal, os sistemas isolados (art. 2º, I), o que sustenta a inclusão dos sistemas individuais e dos microssistemas isolados na medida.

### Acesso

- **O que se mede.** A ligação dos domicílios do projeto à rede viária externa de tráfego permanente. A obra do INCRA é outra: a estrada vicinal "de terra [...] não pavimentada" (IN 149/2025, art. 2º, XIX), "de acesso e de comunicação interna entre lotes", construída "até as divisas do lote" (art. 3º, I, e § 1º), que o dado público não mede. O critério da norma é funcional, meios de acesso "que permitam o trânsito de pessoas e o escoamento da produção" (IN 106/2021, art. 8º, V), e não o tipo de superfície.
- **Medida.** Fração dos endereços de domicílio do CNEFE no perímetro a mais de 5 km da via de tráfego permanente mais próxima. Os 5 km são confrontados com a distância do Rural Access Index, que é de 2 km de via transitável o ano todo, e os 2 km entram como sensibilidade.
- **Via permanente.** Trecho do SNV com superfície pavimentada ou duplicada, incluídos os trechos em obras de duplicação ou de pavimentação, ou via do OpenStreetMap das classes motorway, trunk, primary, secondary e tertiary, com os acessos dessas classes.
- **Intervalo.** As distâncias de 4 e 6 km dão a largura do intervalo em torno do corte de 5 km. As distâncias de 2 e 10 km são outra coisa: sensibilidade do próprio corte.
- **Margens (portão 3).** A omissão de vias tem fonte aberta, a completude do OpenStreetMap no Brasil, de 0,72 a 1,00 (Barrington-Leigh e Millard-Ball, 2017), e só infla a carência. Para o falso "atendido", via classificada como permanente sem ser, não há taxa publicada. A margem aplicada é 0,10, somada ao limite superior antes de declarar "atendido". Como sensibilidade, as vias "tertiary" do OpenStreetMap sem marca de superfície passam a não permanentes, à maneira da via "exposta" de Iablonovski e coautores (2024), e a diferença de estados é publicada. O falso "atendido" que nenhuma das duas regras capta é limite declarado.
- **Marcações.** Projeto sem nenhuma via mapeada até 5 km é marcado como possível lacuna do mapa. A estrada interna não é medida por dado público.

### Estado de cada item

- **Corte principal.** A maioria: não atendido quando o limite inferior da carência passa de 0,5, atendido quando o limite superior fica abaixo de 0,5, e não determinado nos demais casos. O Anexo I classifica o projeto inteiro sem fixar fração, e a maioria é a leitura mínima de que o projeto como um todo está na condição.
- **Leitura de existência, como sensibilidade.** O texto "viabilização de meios de acesso ... bem como a instalação de energia elétrica e abastecimento de água" admite a leitura de que basta a infraestrutura existir no projeto. Nessa leitura, o item é atendido quando o limite superior da carência é menor que 1, não atendido quando o limite inferior é 1, e não determinado nos demais casos.
- **Grade.** Os cortes de 0,3 e 0,7 entram como sensibilidade, e os intervalos são sempre publicados.

## 7. Distribuição e agregação

**Camada de identificação.** É a camada principal. Para cada item e para cada grupo (classe legal, Superintendência e classe legal dentro de cada Superintendência), o artigo publica:

- as contagens e as frações dos três estados.
- a distribuição das larguras dos intervalos.
- a distribuição da posição do corte dentro do intervalo, (0,5 − limite inferior) / (limite superior − limite inferior), nos projetos não determinados.

**Probabilidade dentro do intervalo.** Sem informação adicional, a classe completa de prioris dentro do intervalo identificado dá probabilidade de carência majoritária de 0 a 1 sempre que o intervalo contém 0,5 no interior, o que reproduz o estado não determinado (Giacomini e Kitagawa, 2021). Com uma priori uniforme de referência, a probabilidade é exatamente 1 menos a posição do corte. O artigo declara as duas propriedades e não publica divergência por projeto, porque ela seria constante. A única probabilidade que acrescenta informação é a do modelo auxiliar da seção 8, quando ele passar no seu critério.

**Agregação.** Por grupo, a taxa ajustada de Alkire e Foster com corte k = 1 e pesos iguais (M0), que é a média das frações de itens não atendidos, publicada com os seus limites. O M0 não é chamado de índice de carência.

**Comparação e leitura das sensibilidades.** Grupos só são comparados quando um domina o outro em toda a grade de cortes e em todo o intervalo. Toda conclusão é relatada com a fração das combinações de sensibilidade da seção 12 em que ela se mantém.

**O que o artigo não faz.** Não ordena projetos, não prioriza demandas e não diz o que o INCRA ou uma Superintendência fazem ou fariam.

**Produto central.** Uma tabela aberta e reprodutível, por projeto, com classe legal, fase no SIPRA, ato localizado no DOU e, para cada item, estado e intervalo. O artigo traz um exemplo de leitura dessa tabela para um município.

## 8. Dependência entre itens e modelo auxiliar

**Projetos de setor puro.** Um projeto é de setor puro quando ao menos 90% dos seus domicílios estão em setores dos quais ele ocupa 90% ou mais. Neles, a carência de água é observada quase sem mistura. O subconjunto não é aleatório: no teste de viabilidade, eram 814 projetos, maiores e um pouco mais antigos que os demais, e só 12 criados depois de 2011. O artigo publica a comparação estrutural entre o subconjunto e o universo.

**H4.** Nos projetos de setor puro da parte confirmatória, as correlações parciais entre as três carências no ponto central, condicionais à distância à cidade e à Superintendência, com intervalos de bootstrap por componente. Com três itens, o modelo de um fator é saturado, e o teste é de dependência, não de fator comum. A correlação entre frações por projeto é ecológica e não diz que o domicílio sem água é o mesmo sem energia.

**Medida composta.** Se H4 se sustentar, o artigo publica uma medida composta descritiva só para o subconjunto em que foi estimada (primeiro componente das carências, com as cargas da parte exploratória). Ela não se estende aos demais projetos. Se H4 não se sustentar, não há medida composta.

**Modelo auxiliar da água.**

- **Ajuste.** Regressão da carência de água sobre energia, acesso e Superintendência nos projetos de setor puro da parte exploratória, ponderada pelo inverso da probabilidade de ser de setor puro, estimada por regressão logística com ano de criação, domicílios, distância à cidade e Superintendência.
- **Critério de uso.** Nos projetos de setor puro da parte confirmatória, o escore de Brier da probabilidade de carência majoritária precisa ser ao menos 10% menor que o da priori uniforme de referência, e a inclinação de calibração precisa ficar entre 0,8 e 1,2.
- **Alcance.** O modelo só é aplicado a projetos misturados cuja probabilidade estimada de ser de setor puro esteja dentro da faixa observada no subconjunto. Por isso não é aplicado aos projetos antes do prazo legal, quase ausentes do subconjunto.
- **Saída.** A probabilidade de carência majoritária com a priori do modelo truncada ao intervalo identificado, rotulada como dependente do modelo. Se o critério de uso não for atingido, o modelo não é usado.

## 9. Quanto custaria saber

**Natureza.** É uma recomendação de desenho. A atualização cadastral da supervisão ocupacional não registra a forma de abastecimento nas categorias do Censo, e o artigo não afirma que haverá levantamento.

**Alvo.** O levantamento mede a carência entre as famílias assentadas, enquanto q do Censo se refere aos domicílios no perímetro, inclusive os de não beneficiários registrados no CNEFE. A diferença é declarada, e a fração de domicílios do CNEFE acima da capacidade do projeto é publicada como indicador dela.

**Duas medidas por projeto não determinado**, com n lotes sorteados ao acaso e verossimilhança binomial (hipergeométrica quando n passar de 10% das famílias):

- **Ganho esperado de informação (Lindley, 1956).** A entropia do estado da água menos a esperança da entropia da posteriori.
- **Valor esperado da informação amostral, com perda de endereçamento errado.** A perda é 1 quando o estado decidido difere do verdadeiro. O risco antes da amostra é min(P, 1 − P), com P = P(q ≥ 0,5), e o valor é esse risco menos a esperança do risco depois da amostra.

A priori de partida é a uniforme no intervalo identificado, com a priori do modelo auxiliar quando ele passar no critério. A amostra observa q diretamente, então o ganho vem do dado.

**Otimização.** Cada projeto não determinado pode receber 0, 5, 10, 20 ou 40 lotes, com custo de um formulário por lote mais um custo fixo por projeto visitado de 0, 10 ou 30 formulários-equivalentes (sensibilidade). A escolha de uma opção por projeto que maximiza a soma das duas medidas dado um teto é a mochila de múltipla escolha, resolvida de forma exata por programação dinâmica com custos inteiros. A alocação de levantamentos sob orçamento já tem implementação aberta (pacote surveyvoi), e a escolha entre dado barato que dá só intervalo e dado caro e exato já foi formulada como problema de decisão estatística (Molinari, 2020, apresenta essa literatura). O que o artigo acrescenta é a aplicação ao estado normativo de cada item.

**Saídas.** As curvas das duas medidas contra o teto (500, 1.000, 2.000 e 4.393 formulários, este último a meta de formulários do plano de trabalho para 2026 e 2027, usado só como escala), por classe legal e por Superintendência, e o número esperado de projetos que passam a ter o estado decidido. Sem limiar. O artigo publica as curvas e faz a leitura técnica delas.

## 10. Higienização, divisão da amostra e inferência

**Higienização coluna a coluna.** Antes de qualquer cálculo de carência, cada variável usada passa por conferência técnica, e cada problema vira regra escrita e justificada, registrada como desvio. O script reporta só métricas de qualidade.

| Fonte | Conferência |
| --- | --- |
| Censo 2022 por setor | Soma das formas de abastecimento contra o total de domicílios particulares permanentes ocupados. Marcadores de sigilo e valores ausentes. Setores sem correspondência na malha |
| CNEFE 2022 | Espécie de endereço, domicílios coletivos, endereços sem coordenada e endereços com código de setor inexistente na malha (resolvidos pela malha). Limites de vacância da pureza, pela diferença entre domicílios particulares do CNEFE e ocupados do Censo no setor (seção 6) |
| SIPRA | Famílias acima da capacidade. Datas faltantes ou futuras. Fases fora do dicionário. Prefixos de modalidade |
| Perímetros do INCRA | Geometria inválida, polígono repetido, código com vários polígonos, perímetro sem projeto no SIPRA, sobreposição |
| BDGD da ANEEL | Unidades duplicadas, situação de atividade, classes, coordenadas fora do município |
| SNV e OpenStreetMap | Classes e superfície, trechos sem geometria, duplicidade entre as fontes |
| XML do DOU | Arquivos íntegros pelo sha256 do manifesto, atos sem órgão, atos repetidos em edições extra |

**Divisão exploratória e confirmatória.** Uma só divisão vale para H2, H3, H4 e o modelo auxiliar. 30% das componentes conexas do grafo entre projetos e setores censitários (dois projetos ficam na mesma componente quando dividem um setor) vão à parte exploratória, estratificada por Superintendência, com semente 20261112. Os 70% restantes formam a parte confirmatória. O que se escolhe na parte exploratória é congelado e registrado como desvio antes de abrir a parte confirmatória.

**H2 exploratória.** Regressão logística da presença na fase 07 entre os vencidos, com idade (spline cúbica natural com quatro graus de liberdade) e, no segundo modelo, idade mais intercepto por Superintendência com penalização ridge, com o parâmetro escolhido por validação cruzada na parte exploratória. A medida é o ganho de perda logarítmica média na parte confirmatória, com intervalo de bootstrap. A penalização evita a perda infinita nas Superintendências sem nenhum projeto na fase 07.

**Bootstrap.** 2.000 reamostras de componentes conexas, estratificadas por Superintendência, intervalo percentil de 95%, semente 20261113. Componente que reúna mais de 5% dos projetos de uma Superintendência é relatada à parte, e a análise é repetida sem ela.

## 11. Portões

| Ordem | Portão | Data | Passa se | Se não passar |
| --- | --- | --- | --- | --- |
| 1 | Leitura jurídica com as três entradas da seção 5, classe legal pelo texto literal e lista de prefixos conferida | 12/11/2026 | Toda classe e toda entrada citam trecho literal vigente | A classe ou a entrada sem trecho sai |
| 2 | Conjunto de referência de atos e sensibilidade da varredura do XML, com dupla codificação da ligação | 12/11/2026 | Sensibilidade de ao menos 0,8 e concordância entre codificadores registrada | H1 não é testada, e a coluna do DOU passa a se chamar "sem ato na varredura" |
| 3 | Margens de erro de energia e acesso nos dois sentidos, com fonte aberta, e simulação com erro de ±0,10 | Regras e simulação até 12/11/2026. Margem de energia medida depois do portão 7, na parte exploratória | Nenhum falso "atendido" na simulação | O item fica só descritivo |
| 4 | Conferência de novidade e de validade externa: Acórdão TCU 959/2021 e relatórios de gestão do INCRA quanto a contagens de consolidação, e agregados publicados de água e energia por lote (Sobrinho e coautores, 2025, para a Superintendência de Marabá, e Durante e coautores, 2020, para Minas Gerais) | Antes da redação da lacuna | Conferência registrada. Onde houver agregado comparável, a medida pública é confrontada com ele por Superintendência | O artigo declara a falta de validação externa como limite |
| 5 | Higienização coluna a coluna concluída e regras registradas | Antes do cálculo de carência | Todas as conferências da seção 10 com regra escrita | Nenhum cálculo de carência começa |
| 6 | Registro do que se fixou na parte exploratória | Antes de abrir a parte confirmatória | Registro com data | H3 e H4 não são testadas, e o modelo auxiliar não é usado |
| 7 | Conferência do código: limites com pureza mínima e máxima, cobertura sob erro na pureza, poder de H4 no tamanho da parte exploratória com 200 réplicas e intervalo de Wilson, e as medidas da seção 9 contra cálculo independente | Antes do cálculo com os dados reais | Cobertura de 95% ou mais sob o erro de pureza simulado e diferença numérica abaixo de 10⁻⁶ | A seção afetada não é calculada |

## 12. Sensibilidades e ablações

**Sensibilidades.** Trocam o valor de um parâmetro e mostram se a conclusão depende dele.

| Dimensão | Regra principal | Alternativas |
| --- | --- | --- |
| Universo | Sem Reconhecimento | Sem os projetos de maioria urbana. Com Reconhecimento só como descrição, fora de qualquer conclusão |
| Tamanho mínimo | 10 domicílios | 30 domicílios |
| Marco da idade | Data de criação | Criação mais um e mais dois anos |
| Data da classe legal | 03/11/2026 | Data de referência do Censo 2022 |
| Fase 07 | Consolidado | Não documentada |
| Corte dos itens | Maioria (0,5) | 0,3 e 0,7. Leitura de existência |
| Pureza | União dos limites de vacância | Só a regra proporcional |
| Água: vacância do projeto | Limitada a 1,48 vez a do restante do setor (degrau 1 de estreitamento) | Sem limite (regra pré-registrada) e k = 0,72, 1 e 2,58 |
| Água: poço raso e nascente | Adequados | Carência |
| Energia: borda | 100 m | 0 e 500 m |
| Acesso: corte | 5 km | 2 e 10 km |
| Acesso: SNV | Pavimentada ou duplicada | Com a implantada (sem pavimento) |
| Acesso: OpenStreetMap tertiary sem marca de superfície | Permanente | Não permanente |
| Energia: referência da margem | Cadastro Único de agosto de 2026 | Censo Agropecuário 2017 |
| Energia: versões da BDGD | Todas as distribuidoras | Só as de versão 31/12/2025 |
| Energia: triagem por distribuidora | Sem triagem | Com a triagem fixada abaixo, como diagnóstico post hoc |
| Setor puro | 90% dos domicílios em setores com 90% ou mais do projeto | 80% e 95% |
| Custo fixo por projeto visitado | 0 | 10 e 30 formulários-equivalentes |

**Mapa entre conclusões e sensibilidades.** Regra fixada em 05/11/2026, antes de qualquer número calculado com ela. Cada conclusão é relatada com a fração das combinações em que se mantém, de dois modos: com uma dimensão variada de cada vez e no fatorial completo das dimensões do mapa. Uma dimensão fora do mapa da conclusão não entra no fatorial dela.

| Conclusão | Critério de que se mantém | Dimensões |
| --- | --- | --- |
| C1. Tese, água: o dado público decide menos a água antes do prazo | A fração de projetos com água decidida antes do prazo fica abaixo da de cada classe vencida | Universo (com e sem os projetos de maioria urbana), tamanho mínimo (10 e 30 domicílios), idade (criação, mais 1 e mais 2 anos), data da classe legal (03/11/2026 e 01/08/2022, referência do Censo), corte (0,3, 0,5 e 0,7, e leitura de existência), pureza (limites de vacância e só proporcional), poço raso e nascente (adequados e carência), vacância (sem limite, k = 0,72, 1, 1,48 e 2,58) |
| C2. Resultado contrário: energia e acesso decididos na maior parte dos projetos de cada classe | A fração decidida passa de 0,5 em cada classe legal, para energia e para acesso | Universo, tamanho mínimo, idade, data da classe legal, corte, versões da BDGD (todas e só as de 31/12/2025), referência da margem de energia (0,10, 0,204 e 0,570), triagem por distribuidora (sem e com), acesso pela SNV (pavimentada e com a implantada), OpenStreetMap tertiary sem marca de superfície (permanente e não permanente), lacuna do mapa (como está e como não determinado) |
| C3. H3: a classe legal não acrescenta à pureza | O intervalo de 95% do ganho contém zero ou fica abaixo dele | Idade, data da classe legal, pureza, corte (0,3, 0,5 e 0,7) |
| C4. H4: dependência entre itens | Ao menos um intervalo de 98,33% exclui zero | Setor puro (80%, 90% e 95%) |

A fase 07 não documentada toca só a descrição do registro e H2, que não entram no mapa. O custo fixo por projeto é relatado na seção 9.

**Triagem da energia por distribuidora.** Regra fixada em 05/11/2026, antes do cálculo.

- **Distribuidora do município.** É a que tem mais unidades consumidoras de baixa tensão com aquele código de município na BDGD, contando todos os registros.
- **Diferença municipal.** Usa os municípios com ao menos 30 domicílios em perímetros e 30 famílias assentadas com resposta no Cadastro Único, o mesmo piso da margem. A diferença é a fração sem unidade consumidora a 100 m, dos domicílios do CNEFE nos perímetros, menos a fração de famílias assentadas sem energia ou com ligação sem medidor no Cadastro Único de agosto de 2026, a referência comparável à medida.
- **Marcação.** Uma distribuidora é marcada quando a média da diferença, ponderada pelos domicílios, passa de 0,20 em ao menos 5 municípios dela. O valor 0,20 é o dobro do piso da margem.
- **Variante de faixa.** Nos municípios de distribuidora marcada, o projeto de energia não atendida passa a não determinado, e os não atendidos são relatados como faixa, no total e por classe legal.
- **Natureza.** É diagnóstico post hoc, declarado como tal, e não exclui nenhum projeto da regra principal.

**Acesso com corte de 2 e 10 km.** Regra fixada em 05/11/2026, antes de qualquer distância recalculada, para fechar a sensibilidade do corte da seção 6.

- **Distâncias.** Por domicílio do CNEFE no perímetro limpo, até a via mais próxima da camada principal (SNV pavimentada ou em obra de pavimentação e OpenStreetMap de tráfego permanente), com teto de busca de 11 km. Distância acima do teto conta como acima de qualquer corte.
- **Intervalo.** Em torno do corte $c$, o intervalo vai da fração a mais de $c + 1$ km à fração a mais de $c - 1$ km, de 3 a 1 km no corte de 2 km e de 11 a 9 km no corte de 10 km. A largura de 1 km de cada lado é a do corte de 5 km. Ela é absoluta, e não proporcional, porque representa o erro de posição do endereço e do traçado da via, que é medido em metros e não cresce com o corte.
- **Lacuna do mapa.** O projeto é marcado quando o domicílio mais próximo de uma via fica a mais de $c$ km dela, a mesma definição do corte de 5 km.
- **Estados e critério.** Margem de 0,10, corte de maioria 0,5, classes legais da tabela da tese, todos os projetos do universo. C2 do acesso se mantém no corte quando a fração decidida passa de 0,5 em cada classe legal, relatada com a lacuna como está e como não determinado, ao lado dos não atendidos por classe.
- **Conferência.** As frações a mais de 4, 5 e 6 km calculadas com as mesmas distâncias precisam reproduzir as colunas gravadas da medida principal. Sem isso, o resultado não é usado.

**Ablações.** Retiram um componente do desenho e medem o que se perde. Na simulação, onde a verdade é conhecida, medem erro, e é isso que justifica cada componente. Nos dados reais, medem quanto o resultado muda, o que mostra o peso prático do componente. Cada ablação retira um componente por vez, com o resto do desenho na regra principal. O efeito é publicado com intervalo de bootstrap por componente conexa, sem limiar de aceitação, e com a leitura técnica.

| Parte | Componente retirado | Versão sem o componente | Contra o que ele protege | Métrica | Onde |
| --- | --- | --- | --- | --- | --- |
| 1 | Ligação por nome e município | Só o código SIPRA | Atos sem código | Recuperação e precisão no conjunto de referência | Dados reais |
| 1 | Filtro por termos | Todos os atos do INCRA na Seção 1 | Atos não pertinentes | Recuperação e precisão no conjunto de referência | Dados reais |
| 2 | Pureza própria | Pureza de qualquer perímetro, com os demais assentamentos do setor contados como de dentro | Assentamentos que dividem setor tratados como iguais | Fração de estados errados contra a carência de cada projeto | Simulação |
| 2 | Faixa da pureza | Só a regra proporcional | Erro de denominador do CNEFE | Cobertura dos limites | Simulação |
| 2 | Intervalo | Ponto central, com a pureza aplicada como se a carência fosse uniforme no setor | Decidir o que o dado não decide | Estados errados na simulação e projetos que mudam de estado nos dados reais | Simulação e dados reais |
| 2 | Chuva só no limite superior | Chuva como carência e chuva como adequada | Classificar a cisterna sem base normativa | Fração determinada e estados errados | Simulação e dados reais |
| 2 | Margens de erro de energia e acesso | Sem margem | Lacunas das bases de vias e de unidades consumidoras | Falso "atendido" na simulação. Projetos que mudam de estado nos dados reais, publicados ao lado do resultado principal | Simulação e dados reais |
| 2 | Recuperação exata do sigilo | Só os limites de 1 e 2 domicílios | Intervalos mais largos que o necessário | Largura média dos intervalos da água | Dados reais |
| 3 | Programação dinâmica | Escolha gulosa pela razão entre ganho e custo | Alocação abaixo do ótimo | Diferença para o ótimo | Simulação e dados reais |
| 3 | Custo fixo por projeto | Só o custo por formulário | Formulários espalhados em projetos demais | Projetos visitados e ganho total | Dados reais |

## 13. Estudo de simulação e teste de viabilidade

Antes do cálculo com os dados reais, as seções 6 a 9 rodam sobre a estrutura real com carência sintética. A simulação confere quatro propriedades:

- Os limites contêm a verdade, com pureza conhecida e com erro na pureza.
- A pureza própria elimina os erros de classe causados por assentamentos que dividem setor.
- As margens de energia e acesso evitam falso "atendido".
- O código faz o que este protocolo diz.

Nenhum corte é ajustado pela simulação.

A simulação das margens de 04/11/2026 (7.135 projetos, 200 réplicas, semente 20261114, erro uniforme de −0,10 a 0,10 e meia largura do intervalo uniforme de 0 a 0,15) deu falso "atendido" com margem abaixo de 0,10 (média de 39,77 por réplica sem margem e de 0,68 com 0,075, no corte 0,5 e carência uniforme) e nenhum com 0,10 ou mais, nos cortes de 0,3, 0,5 e 0,7. O resultado decorre da regra. Seja $c$ a carência verdadeira, $m = c - e$ a medida com $e \le 0{,}10$ e $hi \ge m$ o limite superior. Se o projeto é declarado atendido no corte $k$ com margem $M$, então $hi + M < k$ e $c = m + e \le hi + 0{,}10$. Com $M \ge 0{,}10$, $c < k$, e o falso "atendido" é impossível. Com $M < 0{,}10$, o projeto com $hi = m$, $e = 0{,}10$ e $c = k$ é declarado atendido e é falso "atendido". Daí o piso de 0,10 da seção 6. O custo é a fração declarada atendida, que cai de 0,4253 sem margem para 0,3248 com 0,10, no corte 0,5 e carência uniforme.

O teste de viabilidade de 03/11/2026, numa amostra de 20% das componentes, mostrou que as análises das seções 8 e 9 rodam em segundos. O teste de dependência sob a hipótese nula rejeitou em 3,5% de 200 réplicas. O poder com dependência moderada foi de 17 em 20 réplicas, com intervalo de Wilson de 0,64 a 0,95, e será recalculado no portão 7. Os números são de dado sintético e não antecipam o resultado real.

## 14. Limites declarados

- O SIPRA público traz a criação e não a implantação, e a fase 07 não tem definição publicada.
- A norma não exige publicação no DOU do afastamento da consolidação, e "sem ato localizado" não equivale a "não consolidado".
- De 31/12/2019 a 02/11/2021, a consolidação da classe vencida até 01/06/2017 se fazia no SIPRA, e o DOU não mede essa classe nesse período.
- A quem se endereça a infraestrutura dos projetos vencidos é ponto que a norma deixa em aberto.
- O setor censitário mistura assentados e vizinhos, e a água é conhecida só dentro de um intervalo, condicional à faixa da pureza.
- O Censo mede a forma principal de abastecimento, não a qualidade nem a regularidade da água.
- O ponto de conexão da unidade consumidora não é a casa. A proximidade a uma via ou a uma rede mede proximidade, não trânsito nem ligação.
- O OpenStreetMap tem lacunas, sobretudo na Amazônia. A estrada vicinal interna, que é a obra do INCRA, não é medida, e o item de acesso mede a ligação com a rede externa.
- O falso "atendido" por via classificada como permanente sem ser, ou por unidade consumidora contada para o domicílio errado, não tem taxa publicada. As margens cobrem um erro de até 0,10, e erro maior não é coberto.
- As referências da margem de energia são municipais, autodeclaradas ou de 2017, e não medem o perímetro.
- Os projetos de setor puro não representam o universo, e o modelo auxiliar não alcança os projetos antes do prazo legal.
- A Parte 3 é recomendação de desenho, com alvo de medida diferente do alvo do Censo.
- As fontes têm datas de 2017 a 2026, com a direção do viés possível de cada cruzamento na seção 4.

## 15. O que saiu da versão 1.0

| Saiu | Motivo |
| --- | --- |
| Nota composta de água, energia e acesso | A energia não é obra do INCRA, e a norma trata os itens em separado, com destinatário diferente por tipo de obra |
| Conjunto de pesos e consulta por AHP | Com carência sintética, a indecisão causada pelos pesos ficou entre 0,8% e 1,8%. Sob a hipótese nula sem carência de água, o peso do CRITIC variou com a pureza dos setores de 0,463 a 0,275, o que decorre da própria fórmula do método e é relatado como ilustração |
| Ordem relativa e conjunto prioritário por Superintendência | A indecisão pela composição dos setores deixou de 37% a 72% dos projetos indecididos na simulação |
| Escolha de vistorias pelo pior caso | Sem fonte de levantamento compatível. A otimização volta na seção 9 como recomendação de desenho |

## 16. Desvios e mudanças da versão 2.0

| Data | Regra | O que muda | Motivo |
| --- | --- | --- | --- |
| 03/11/2026 | Busca no DOU (H1 e portão 2) | Varredura do texto completo do XML da Seção 1 de 2002 a 2026, no lugar da busca no índice | A Imprensa Nacional publica o DOU em XML aberto desde 2002, o que elimina o teto de resultados e a falta de índice antes de 2018 |
| 03/11/2026 | H1 | Inclui as duas classes de vencidos, mede atos no DOU em vez da fase, usa o limiar da maioria, separa os regimes antes e depois de 03/11/2021 e ganha regra de ligação e conjunto de referência | A taxa de fase 07 já era conhecida. A classe com prazo de 01/06/2020 tinha ficado fora só por limite do índice. Os controles anteriores eram de outro tipo de ato |
| 03/11/2026 | Fase 07 e portão 4 | A fase 07 é tratada como consolidado, com sensibilidade, e o pedido pela Lei de Acesso à Informação sai | Evidência ordinal e dois casos coerentes. O prazo da frente não comporta depender da resposta |
| 03/11/2026 | H2 | Passa a exploratória declarada, com modelo aninhado e penalização | A fração por Superintendência já tinha sido vista, e a comparação de modelos não aninhados confundia Superintendência com coorte |
| 03/11/2026 | H3 | Passa a testar o que a classe legal acrescenta além da pureza | A indecisão dos projetos jovens era previsível pela geometria dos setores |
| 03/11/2026 | H4 | Passa a teste de dependência condicional, com medida composta restrita ao subconjunto | Com três itens o modelo de um fator é saturado, e o critério de cargas de mesmo sinal saía automático |
| 03/11/2026 | Camada bayesiana | Sai a classe de quatro prioris de forma fixa e a divergência por projeto. Fica a declaração da classe completa e da priori uniforme, e o modelo auxiliar ganha critério de uso e de alcance | Com forma fixa, a probabilidade é função da posição do corte e a divergência é constante (0,2787 bits) |
| 03/11/2026 | Parte 3 | Passa a ganho esperado de informação e valor esperado da informação amostral com perda de endereçamento, com custo fixo por projeto e alvo declarado | O critério anterior era só informação, sem perda, com nome impróprio e sem custo de deslocamento |
| 03/11/2026 | Leitura jurídica | Três entradas explícitas (inciso V só na via por ato, art. 2º nas duas vias, endereçamento dos vencidos em aberto), classe renomeada e leitura de existência como sensibilidade | O modelo aplicava aos vencidos um endereçamento que a norma não determina |
| 03/11/2026 | Pureza e inferência | Limites com pureza mínima e máxima, bootstrap com 2.000 reamostras e regra para componentes grandes | A pureza tem erro de denominador, e a inferência não tinha parâmetros fixados |
| 03/11/2026 | Ablações (seção 12) | Dez ablações, uma por componente do desenho, medidas na simulação e nos dados reais | Responder antes do cálculo se cada componente é necessário, separado da sensibilidade, que só troca valores de parâmetro |
| 04/11/2026 | Conjunto de referência e sensibilidade da busca (portão 2) | O conjunto de referência passa a ser formado por uma extração ampla do XML do DOU, com regra registrada antes da varredura, lida por inteiro por um agente local (modelo de linguagem servido na máquina do projeto, sem custo de API), com o trecho decisivo conferido literalmente no texto, e auditada por leitura humana. A auditoria lê 100 atos sorteados em amostra estratificada pela proximidade entre "consolid" e "assentamento", com peso pelo inverso da probabilidade de inclusão, e todos os atos sem âncora literal. Os leitores são os autores do artigo, exceto o coordenador, por viés de construção. 50 atos são lidos por todos para medir a concordância (kappa de Fleiss e AC1 de Gwet) | A busca no índice do DOU de 2018 a 2026, com 13 frases por ano, encontrou só dois atos de consolidação, e ambos desfazem consolidações de 2001, anteriores ao XML |
| 04/11/2026 | Pureza (seções 6, 10 e 12) | As duas regras de denominador dão lugar aos limites de vacância, e a sensibilidade e a ablação passam a comparar com a regra proporcional | A segunda regra reescalava numerador e denominador pelo mesmo fator e dava a mesma pureza da primeira. Nos setores tocados, a razão entre ocupados do Censo e domicílios do CNEFE tem mediana 0,72, e a incerteza real é onde estão os vagos |
| 04/11/2026 | Via permanente do SNV (seções 6 e 12) | Passa a ser a pavimentada ou duplicada, com os trechos em obras de duplicação ou de pavimentação. A implantada entra como sensibilidade. Ficam fora a planejada, o leito natural, a travessia e o trecho em obras de implantação | 37% da extensão do SNV (48.871,7 km) é planejada e não existe fisicamente, e só 27,6 km estão em obras de implantação, o que tornava o texto anterior inaplicável |
| 04/11/2026 | Unidades consumidoras de energia (seção 6) | Uma unidade por código e distribuidora, valendo o registro ativo, com as unidades de média tensão e os sistemas individuais e microssistemas isolados incluídos | 2.853.694 códigos de baixa tensão se repetem na mesma distribuidora, em geral com um registro ativo e outro desligado, o que inflaria as ligações |
| 04/11/2026 | Universo (seções 4 e 12) | A lista de modalidades passa a ser a da legenda do SIPRA para projeto de reforma agrária criado pelo INCRA, com PCA, PAQ, PAD, PAR, PC e PDAS, e os projetos sem sigla de forma de obtenção Desapropriação entram. Sai o projeto citado em ato de reconhecimento com a cláusula de tão-somente PRONAF (hoje um, registrado no SIPRA como desapropriação). A variante com Reconhecimento passa a ser só descrição. O universo vai de 7.114 para 7.135 projetos | Conferência da lista contra a legenda do dicionário do SIPRA no portão 1. O reconhecimento com a cláusula de tão-somente PRONAF não traz o projeto para a esfera do INCRA |
| 04/11/2026 | H1 (seções 1, 3 e 14) | Fica restrita à classe vencida depois de 01/06/2017. Para a classe vencida até 01/06/2017, a medida é a fase do SIPRA, como descrição | De 31/12/2019 a 02/11/2021, a IN 99/2019 (art. 89, § 2º) mandava consolidar essa classe no SIPRA, sem ato publicado, e a falta de ato no DOU pode ser cumprimento da norma |
| 04/11/2026 | Leitura jurídica (seções 5 e 6) | As classes contam da implantação, aproximada pela criação. A portaria do art. 7º é procurada pela forma do § 3º, de qualquer signatário, e o afastamento e a anulação em qualquer forma de ato. O § 1º do art. 8º entra ao lado do art. 2º. A paráfrase da Lei 12.873/2013 passa ao texto completo | Conferência literal do portão 1. O § 3º do art. 7º não diz quem expede a portaria, e o afastamento não tem forma de ato fixada na IN 106/2021 |
| 04/11/2026 | Acesso (seções 6 e 14) | O item passa a ser descrito como ligação à rede viária externa, e a estrada vicinal interna, obra do INCRA, é limite declarado. Margem de 0,10 para o falso "atendido", com as vias tertiary sem marca de superfície como sensibilidade | A IN 149/2025 define a vicinal como estrada de terra, interna ao projeto, e não há taxa publicada do erro de classificação de via |
| 04/11/2026 | Energia (seções 6 e 12) | Margem do falso "atendido" medida contra o Cadastro Único de agosto de 2026 e, como sensibilidade, contra o Censo Agropecuário 2017, por município, na parte exploratória, depois do portão 7, com piso de 0,10. Sensibilidade só com as distribuidoras de versão 31/12/2025 | Não há taxa publicada do erro de unidade consumidora contada para o domicílio errado, e as duas referências são oficiais e abertas |
| 04/11/2026 | Portão 3 (seções 11 e 13) | Regras e simulação até 12/11/2026, margem de energia depois do portão 7. Piso de 0,10 nas margens | A margem de energia usa dado real. A simulação e a demonstração da seção 13 mostram que, com erro de até 0,10, só margem de 0,10 ou mais evita falso "atendido" |
| 04/11/2026 | Ligação entre ato e projeto (seções 5 e 11) | A amostra de 100 ligações codificada por duas pessoas dá lugar à conferência de todas as ligações contra a data de criação registrada no SIPRA, calibrada pelas ligações por código, com a precisão corrigida pela chance de coincidência de data medida no próprio SIPRA (0,96). As premissas que não se verificam ganham justificativa escrita | O ato descreve o projeto com dados que o SIPRA registra. Área e capacidade mudaram desde os atos e não servem, e a data de criação é estável |
| 04/11/2026 | Regra estreita (seção 5) | Regra de busca registrada antes de qualquer resposta humana e aplicada uma vez: 221 dos 1.633 candidatos | Registro antes da leitura humana |
| 04/11/2026 | H4 e portão 7 (seções 3 e 11) | Critério de H4 com correção de Bonferroni (intervalos de 98,33%). Portão 7 concluído para as seções 6, 7 e 9, com o resultado da conferência na seção 13 | O critério anterior rejeitava em 11% dos casos sem dependência, e com a correção, em 5,5% |
| 04/11/2026 | Água (seções 6, 7 e 14) | Publicar a fração de projetos com pureza mínima zero (39,9%), não determinados por construção, ao lado da regra proporcional, com a declaração de que favorece a tese | Achado de estrutura do portão 7, anterior a qualquer carência |
| 04/11/2026 | Divisão (seção 10) | Divisão registrada: 2.085 projetos e 1.129 componentes na parte exploratória, com 43 componentes relatadas à parte | Seção 10 |
| 05/11/2026 | Energia (seções 6 e 12) | Margem medida na parte exploratória: 0,0926 contra o Cadastro Único, aplicada 0,10 pelo piso. Sensibilidades de 0,2065 com "elétrica sem medidor" e de 0,5747 com o Censo Agropecuário 2017 | Portão 3, segunda parte |
| 05/11/2026 | Portão 6 (seções 10 e 11) | Registro por hash em `registros_hash.md` (PR #91) do que se fixou na parte exploratória: modelos de H2 e H3 ajustados na exploratória e avaliados na confirmatória, penalização de H2 de 0,316, nós dos splines, setor puro pela pureza mínima, modelo auxiliar e cargas da medida composta | Portão 6 |
| 05/11/2026 | Água (seções 6 e 12) | Adoção do degrau 1 de estreitamento: pureza mínima com a vacância do projeto limitada a 1,48 vez a do restante do setor (percentil 95 da calibração), com a regra pré-registrada publicada ao lado, a grade de k nas sensibilidades e H3 mantida na regra pré-registrada | Largura mediana do intervalo da água de 0,566 para 0,139, com cobertura simulada de 0,98. A decisão veio depois da leitura dos intervalos, o que é declarado |
| 05/11/2026 | Higienização da BDGD (seção 10) | Regra E2a: na distribuidora com menos de 50% de unidades AT, só a Equatorial Goiás, a situação não é usada. Energia, margem, estados, H4 e análise causal recalculados, com os resultados anteriores guardados e relatados | Erro de dados encontrado pelo mapa dos estados e confirmado pelo Cadastro Único |
| 05/11/2026 | Tese (seção 3) | Tese restrita à água depois dos resultados: "o registro público não acompanha o prazo legal de consolidação, e o dado público decide pouco sobre a água dos projetos antes do prazo legal, por causa da inserção censitária deles". A formulação registrada, para os três itens, é relatada como contrariada para energia e acesso, decididos em 80% e 85% dos projetos antes do prazo. O teste da tese é feito na regra registrada (água decidida em 26% dos projetos antes do prazo, contra 54% e 39% nas classes vencidas), com o degrau 1 ao lado (57%, 80% e 68%) | Resultado contrário relatado como tal |
| 05/11/2026 | Sensibilidades (seções 7 e 12) | Mapa entre conclusões e dimensões de sensibilidade e triagem da energia por distribuidora, fixados antes do cálculo e descritos na seção 12 | Plano do debate adversarial de 05/11/2026 |
| 05/11/2026 | Acesso (seções 6 e 12) | Corte de 2 e 10 km calculado com intervalo de 1 km de cada lado e lacuna do mapa no mesmo corte, regra fixada antes do cálculo e descrita na seção 12 | Fecha a sensibilidade do corte registrada na seção 6 |
| 05/11/2026 | Amostragem (seção 9) | Tamanho de amostra sem priori pelo teste hipergeométrico exato, unilateral a 5% e com poder de 0,9, e classe de prioris Beta truncadas ao lado da uniforme. Indicador de capacidade relatado | A contagem de decididos depende da priori |
| 05/11/2026 | H3 (seção 11) | Poder de H3 por simulação na estrutura real relatado ao lado do teste | O nulo só exclui efeitos grandes da classe legal |
| 05/11/2026 | Exploratórias (seções 8 e 12) | Teste de independência pela definição, grafo causal e teto do Cadastro Único saem do texto principal e do apêndice e ficam para o material suplementar | Texto principal limitado às três perguntas |
| 06/11/2026 | Universo (seções 4 e 10) | Cada endereço do CNEFE passa a contar uma vez por projeto. A camada de perímetros repete 19 perímetros com o mesmo código, e a contagem somava as cópias. O universo vai de 7.135 para 7.134 projetos, e o projeto que sai deixa a parte confirmatória sem que nenhum outro mude de parte | A unidade da seção 4 é a união dos polígonos de mesmo código, em que cada endereço pertence ao projeto uma vez. Nenhuma conclusão confirmatória muda |
| 04/11/2026 | Datas das bases (seções 4 e 14) | Quadro com a referência de cada base e a direção do viés possível em cada cruzamento | As bases vão de 2017 a 2026, e as duas referências de energia tendem a aumentar a margem, o que favorece a tese |
| 09/11/2026 | Fase 07 (seções 2, 5, 12 e 14) | A leitura da fase 07 como consolidado passa a citar a legenda do relatório 0227 do SIPRA reproduzida pela CNA (RIBEIRO et al., 2016), que define a fase pela concessão de título definitivo a mais da metade das famílias beneficiárias. A sensibilidade que trata a fase 07 como não documentada continua, e nenhum número muda | A definição achada é por titulação e não pelo prazo legal, e vem de fonte secundária que reproduz os relatórios de 2015 e 2016. Ela substitui a afirmação de que a fase 07 não tem definição publicada |
| 16/11/2026 | Universo (seção 4) | O texto da seção 4 passa a dar o universo de 7.134 projetos, fixado na linha de 06/11/2026, e não mais o de 7.135 anterior à contagem única dos endereços | Só texto. Nenhum número da análise muda |
| 23/11/2026 | Portão 2 (seções 5 e 11) | Conjunto de referência fechado: o censo do agente, com a resposta humana no lugar da do agente em todo ato lido por pessoas (247 atos que decidem sobre a consolidação de projeto nomeado). Concordância relatada também pelo alfa de Krippendorff nominal, ao lado do kappa de Fleiss e do AC1 de Gwet: 1,00 entre os quatro leitores nos 50 atos comuns e 0,944 entre o agente e o leitor nos 166 atos lidos por uma só pessoa, fora os atos do piloto. A recuperação da regra estreita é de 0,89 no ato e de 0,72 com a ligação ao projeto, abaixo de 0,8, e pela regra do portão H1 não é testada e a coluna do DOU passa a se chamar "sem ato na varredura". Nenhum dos 2.656 projetos vencidos depois de 01/06/2017 tem ato de consolidação na varredura | Regra registrada do portão 2. O alfa de Krippendorff compara com a mesma estatística a concordância entre leitores e a do agente contra os leitores |
| 18/12/2026 | Citação da IN 149/2025 (seções 5 e 6) | As definições de projeto de assentamento consolidado e de estrada vicinal passam a ser citadas no art. 2º, incisos XLV e XIX | Erro de citação. O art. 1º da IN traz só o objeto, e as definições estão no art. 2º. O método não muda |

## 17. Referências

ALKIRE, S.; FOSTER, J. Counting and multidimensional poverty measurement. *Journal of Public Economics*, v. 95, n. 7-8, p. 476-487, 2011. DOI 10.1016/j.jpubeco.2010.11.006.

BARRINGTON-LEIGH, C.; MILLARD-BALL, A. The world's user-generated road map is more than 80% complete. *PLOS ONE*, v. 12, n. 8, e0180698, 2017. DOI 10.1371/journal.pone.0180698.

BRASIL. Decreto nº 11.628, de 4 de agosto de 2023, com a redação do Decreto nº 12.964, de 8 de maio de 2026. Programa Nacional de Universalização do Acesso e Uso da Energia Elétrica - Luz para Todos.

BRASIL. Lei nº 8.629, de 25 de fevereiro de 1993, com a redação da Lei nº 13.465, de 11 de julho de 2017.

BRASIL. Lei nº 12.873, de 24 de outubro de 2013.

BRASIL. Decreto nº 9.311, de 15 de março de 2018, com a redação do Decreto nº 10.166, de 10 de dezembro de 2019.

DURANTE, L. C. et al. Environmental impacts and infrastructure in Agrarian Reform settlements in Minas Gerais, Brazil. *Sustentabilidade em Debate*, v. 11, n. 3, p. 445-484, 2020. DOI 10.18472/sustdeb.v11n3.2020.26653.

GIACOMINI, R.; KITAGAWA, T. Robust Bayesian inference for set-identified models. *Econometrica*, v. 89, n. 4, p. 1519-1556, 2021. DOI 10.3982/ECTA16773.

IABLONOVSKI, G.; DRUMM, E.; FULLER, G.; LAFORTUNE, G. A global implementation of the rural access index. *Frontiers in Remote Sensing*, v. 5, 1375476, 2024. DOI 10.3389/frsen.2024.1375476.

IBGE. *Censo Agropecuário 2017*: tabela 6778 do SIDRA, estabelecimentos por existência de energia elétrica e condição do produtor em relação às terras. Rio de Janeiro: IBGE.

IBGE. *Censo Demográfico 2022*: agregados por setores censitários, malha de setores e Cadastro Nacional de Endereços para Fins Estatísticos. Rio de Janeiro: IBGE.

INCRA. Instrução Normativa nº 106, de 18 de outubro de 2021, com a alteração da Instrução Normativa nº 145, de 2024.

INCRA. Instrução Normativa nº 149, de 16 de abril de 2025.

INCRA. Instrução Normativa nº 150, de 16 de abril de 2025.

INCRA. Camada de perímetros dos projetos e relação de projetos (SIPRA).

JIANG, W.; KING, G.; SCHMALTZ, A.; TANNER, M. A. Ecological regression with partial identification. *Political Analysis*, v. 28, n. 1, p. 65-86, 2020. DOI 10.1017/pan.2019.19.

LINDLEY, D. V. On a measure of the information provided by an experiment. *The Annals of Mathematical Statistics*, v. 27, n. 4, p. 986-1005, 1956. DOI 10.1214/aoms/1177728069.

MDS. Cadastro Único, TabCad, grupo populacional Família Assentada da Reforma Agrária, tipo de iluminação por município, referência de agosto de 2026. Brasília: Ministério do Desenvolvimento e Assistência Social, Família e Combate à Fome.

MOLINARI, F. Microeconometrics with partial identification. In: DURLAUF, S. N. et al. (org.). *Handbook of Econometrics*, v. 7A. Amsterdam: Elsevier, 2020. p. 355-486. DOI 10.1016/bs.hoe.2020.05.002.

RIBEIRO, C. F. D. de A. et al. Sobram terras para a reforma agrária. Brasília, DF: Confederação da Agricultura e Pecuária do Brasil (CNA), 24 jun. 2016. Disponível em: https://www.cnabrasil.org.br/storage/arquivos/artigo-21_0.47033300201514912077.pdf. Acesso em: 9 nov. 2026.

SOBRINHO, C. A. B. et al. Assentamentos rurais da Superintendência Regional do INCRA de Marabá-PA: diagnóstico da ocupação, infraestrutura e produção. *Contribuciones a las Ciencias Sociales*, v. 18, n. 9, e21049, 2025. DOI 10.55905/revconv.18n.9-279.

THE SURVEYVOI PACKAGE. surveyvoi: survey value of information. CRAN, 2021. DOI 10.32614/CRAN.package.surveyvoi.
