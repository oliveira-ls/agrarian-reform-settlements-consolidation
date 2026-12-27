# Protocolo metodológico do Artigo 3 · versão 1.0

03/11/2026 · Pedro Carvalho Brom (líder do Artigo 3)

## 1. Para que serve e regra de registro

Este protocolo fixa, antes de qualquer cálculo de carência, de nota ou de ordem entre assentamentos, todas as regras que o Artigo 3 vai seguir. Ele substitui o esqueleto de 20/10/2026 e incorpora as decisões do ponto de controle de 29/10/2026, o corte de água comum com o protocolo do Artigo 2 (versão 0.2, de 28/10/2026) e o relatório do recorte territorial de 28/10/2026.

**Regra de registro.**

1. O protocolo é versionado no repositório da frente antes de qualquer cálculo de carência, de nota ou de ordem. O commit, com data, é a evidência do material e métodos do Artigo 3.
2. Até o registro, os dados só serviram para engenharia e auditoria de estrutura: chaves, contagens, cobertura, pureza dos setores, situação dos setores e distâncias. Nenhuma variável de água, energia ou acesso foi lida por assentamento. As duas auditorias feitas estão na seção 15.
3. Os limiares abaixo são fixos. Os valores alternativos entram só como sensibilidade (seção 12).
4. Todo resultado previsto é publicado, inclusive os que refutam a tese.
5. Mudança depois do registro entra na tabela de desvios (seção 15), com data, regra alterada e motivo, antes de qualquer cálculo afetado.

## 2. O problema, a pergunta e a tese

O INCRA mantém milhares de assentamentos sem estrada, energia ou água adequadas, e a verba de obras não alcança todos ao mesmo tempo. Ordenar os assentamentos por uma nota de carência dá uma resposta, mas esconde duas incertezas: a dos dados, porque a nota vem de dado público que mistura assentados e vizinhos, e a dos pesos, porque ninguém fixou quanto cada carência vale na prioridade de obra.

**Pergunta.** Quais assentamentos têm prioridade de investimento em infraestrutura que resiste às escolhas justificáveis de pesos e à incerteza dos dados, e que juízos e que vistorias resolvem os casos duvidosos ao menor custo?

**Tese.** A indecisão sobre o conjunto prioritário se concentra em poucas comparações entre dimensões e em poucos assentamentos de estimativa incerta, e resolvê-las custa menos que vistoriar pela regra metodológica ou ordenar pela regra de contagem.

**Hipóteses.**

- **H1, juízos.** Fixar uma só comparação entre dimensões (por exemplo, se a água pesa mais que a energia) reduz a indecisão causada pelos pesos a até 10% dos assentamentos de cada Superintendência.
- **H2, vistorias.** Vistoriar os assentamentos escolhidos pelo valor da informação reduz a indecisão causada pelos dados a até 10% dentro do teto de 4.393 formulários, e resolve pelo menos 5 pontos percentuais a mais de indecididos que a regra metodológica de mesmo custo.
- **H3, utilidade.** O conjunto prioritário seguro difere do conjunto da regra de contagem em pelo menos 10% dos assentamentos.

**O que refuta a tese** (seção 10). A indecisão inicial já é de até 10%, ou chegar a 10% exige mais de uma comparação ou mais de 4.393 formulários, ou o método não supera a regra metodológica pela margem de 5 pontos.

## 3. Universo e unidade

**Unidade.** O projeto de assentamento, representado pela união dos polígonos de mesmo código na camada pública de perímetros do INCRA de 06/10/2026.

**Universo principal.** Projetos federais com perímetro, das modalidades PA, PAE, PDS, RESEX, RDS, Flona, Floe, PAF, PIC e PAC, com forma de obtenção diferente de Reconhecimento, e com ao menos um domicílio do CNEFE dentro do perímetro. Pela auditoria de estrutura, são 7.375 projetos e 1.246.176 domicílios.

**Ficam de fora, e o artigo declara.** Projetos estaduais, territórios quilombolas, Fundo de Pasto, reassentamentos de barragem e quase todos os projetos criados a partir de 2019, que não têm perímetro público. Projetos com forma de obtenção Reconhecimento entram só na sensibilidade, em comum com o Artigo 2.

**Limpeza da camada.** Geometria inválida é corrigida. Polígono repetido idêntico é descartado. Código com vários polígonos vira um projeto, pela união. Perímetro sem projeto na relação do SIPRA sai. Par de projetos com sobreposição acima de metade da área do menor é listado, e o endereço da área comum conta para os dois.

**Tamanho mínimo.** Projeto com menos de 10 domicílios do CNEFE no perímetro não recebe nota e fica fora do conjunto, com marcação. O valor de 30 domicílios entra na sensibilidade.

**Recorte urbano.** Domicílio dentro do perímetro em setor de situação urbana (códigos 1 a 3 da malha de 2022) é sinalizado. Projeto com a maioria dos domicílios em setor urbano, depois da regra de densidade do Programa Nacional de Saneamento Rural (setor urbano com menos de 605 habitantes por km² encostado em setor rural conta como rural), sai da análise principal e entra na sensibilidade.

## 4. Dimensões e indicadores

As três dimensões vêm da exigência de consolidação (IN 106/2021, art. 8º, V): água, energia elétrica e acesso. Cada dimensão é medida por um indicador, a fração de domicílios do assentamento em carência, entre 0 e 1.

| Dimensão | Indicador | Fonte |
| --- | --- | --- |
| Água para consumo humano | Fração dos domicílios particulares permanentes ocupados cuja forma principal de abastecimento é água da chuva armazenada, carro-pipa, rios e açudes, ou outra | Censo 2022 por setor (V00111 a V00118) |
| Energia elétrica | Fração dos domicílios do CNEFE no perímetro sem unidade consumidora correspondente | BDGD da ANEEL, 2025, e CNEFE 2022 |
| Acesso | Fração dos endereços de domicílio do CNEFE no perímetro a mais de 5 km da via de tráfego permanente mais próxima | CNEFE 2022, SNV de julho de 2026 e OpenStreetMap de outubro de 2026 |

**Água.** O corte é o comum com o Artigo 2. Rede geral, poço profundo, poço raso e nascente são adequados. A chuva também é reportada em linha própria, por causa do semiárido.

**Energia.** Contam as unidades consumidoras ativas (`SIT_ATIV` igual a AT) das classes residencial e rural, de qualquer tipo de sistema, cujo ponto de conexão cai dentro do perímetro ou a até 100 m da sua borda. O indicador é o maior entre zero e 1 menos a razão entre essas unidades e os domicílios do CNEFE no perímetro. O ponto de conexão é o da rede, e não o da casa, por isso a faixa de 100 m.

**Acesso.** Via de tráfego permanente é trecho do SNV com superfície pavimentada ou em implantação, ou via do OpenStreetMap das classes motorway, trunk, primary, secondary e tertiary, com os acessos dessas classes. Projeto sem nenhuma via mapeada até 5 km é marcado como possível lacuna do mapa.

## 5. Do setor ao assentamento

**Atribuição.** Cada endereço do CNEFE entra no perímetro que contém a sua coordenada e no setor da malha final de 2022 que contém o seu ponto. O código de setor que vem no CNEFE não é usado, porque, para 17% dos domicílios dentro dos perímetros, ele não existe na malha nem nos agregados.

**Ponderação.** Cada setor entra no assentamento com o peso dos seus domicílios que caem dentro do perímetro.

**Sigilo.** Primeiro, a recuperação exata por subtração do protocolo do Artigo 2: com um só valor suprimido no grupo, ele é o total do setor menos as demais células. O que restar entra pelos limites de 1 e 2 domicílios.

## 6. Incerteza dos dados

Cada indicador do assentamento é um intervalo, e não um ponto.

**Mistura de setores.** Num setor com fração de carência p e pureza f (a fração dos seus domicílios que cai dentro de algum perímetro), a carência dos domicílios de dentro, q, obedece a p = f·q + (1 − f)·r, em que r é a carência dos de fora, entre 0 e 1. Daí q fica no intervalo de max(0, (p − 1 + f)/f) a min(1, p/f). Setor inteiro dentro do perímetro tem intervalo de largura zero, e setor quase todo fora tem intervalo próximo de 0 a 1. O intervalo do assentamento é a média ponderada dos intervalos dos seus setores. O ponto central é a suposição de carência uniforme no setor, q = p.

**Sigilo.** Os limites de 1 e 2 domicílios alargam o intervalo do setor.

**Energia e acesso.** Medidos por endereço, não têm mistura de setor. A energia recebe o intervalo dado pelas faixas de 0 e 500 m na borda. O acesso recebe o intervalo dado pelas distâncias de 4 e 6 km.

## 7. Nota de carência

A nota do assentamento i é a soma ponderada das três frações: N(i) = w₁·água(i) + w₂·energia(i) + w₃·acesso(i), com pesos não negativos que somam 1.

Com dado só por setor, não se sabe quem acumula carências no mesmo domicílio. Nesse caso, a soma ponderada das frações é exatamente o número médio ponderado de carências por domicílio, que é a medida de Alkire e Foster sem o corte de pobreza multidimensional. O corte da maioria (fração acima de 0,5) é usado só na regra de contagem (seção 9). A nota contínua evita os empates em massa que uma contagem de três itens produziria.

## 8. Pesos

### Plano B, base da análise

Os pesos aceitáveis são todos os vetores entre os menores e os maiores valores de cada peso nestes três vetores com justificativa pública:

- **pesos iguais**, de um terço, pela convenção de Alkire e Foster do Índice de Pobreza Multidimensional global (PNUD e Universidade de Oxford)
- **pesos do CRITIC** (Diakoulaki, Mavrotas e Papayannakis, 1995), calculados sobre os pontos centrais dos três indicadores, no universo principal inteiro
- **pesos do AHP Gaussiano** (Santos, Costa e Gomes, 2021), o coeficiente de variação de cada indicador no universo principal, normalizado.

Os pesos são nacionais e valem para todas as Superintendências. A sensibilidade calcula os pesos de cada Superintendência, porque os métodos objetivos dependem do conjunto de alternativas (Pires et al., 2026).

**Os pesos objetivos medem informação, e não importância.** Eles dão mais peso ao indicador que mais varia ou que menos se correlaciona com os outros. Por isso servem para marcar a fronteira do que é justificável, e não como resposta.

### Valor de cada juízo

Para cada uma das três comparações (água contra energia, água contra acesso, energia contra acesso), e para cada um dos dois sentidos, o conjunto de pesos aceitáveis é cortado ao meio pela restrição correspondente (por exemplo, peso da água maior ou igual ao da energia), e conta-se quantos indecididos se resolvem. O resultado é a lista das comparações em ordem de valor.

### Plano A, extensão

Se o servidor do INCRA indicado pela coordenação responder até 13/11/2026, ele faz as três comparações do AHP na escala de 1 a 9, cada uma com o valor e a faixa em que ainda o aceitaria. Os pesos compatíveis com as faixas formam um segundo conjunto, por programação linear, e o artigo mostra onde ele cai dentro do conjunto do plano B e quantos indecididos ele resolve. A razão de consistência deve ficar abaixo de 0,1. Resposta depois da data entra como análise complementar declarada.

## 9. Classificação

**Conjunto prioritário.** Em cada Superintendência, os 20% de assentamentos com maior nota, arredondados para cima. Os valores de 10% e 30%, e o conjunto nacional, entram na sensibilidade.

**Situação de cada assentamento.** Como a nota é linear nos pesos e nos indicadores, a comparação entre dois assentamentos em todo o conjunto de pesos se decide nos vértices desse conjunto, com os extremos dos intervalos.

- j **pode superar** i quando, em algum vértice, a nota máxima de j passa a nota mínima de i
- j **certamente supera** i quando, em todos os vértices, a nota mínima de j passa a nota máxima de i.

O assentamento i é **prioritário seguro** quando menos de K assentamentos podem superá-lo, sendo K o tamanho do conjunto da sua Superintendência. É **fora seguro** quando pelo menos K o superam certamente. Nos demais casos, é **indecidido**. A indecisão é separada por origem: normativa (some quando os pesos são fixados no ponto central) ou informacional (some quando os intervalos são reduzidos ao ponto central).

## 10. Critérios decisórios

| Critério | Valor |
| --- | --- |
| Proporção aceitável de indecididos | Até 10% dos assentamentos, na mediana das Superintendências |
| Juízos que uma reunião fecha | Uma comparação entre dimensões |
| Teto de vistoria | 4.393 formulários, a meta 2 do plano de trabalho para 2026 e 2027 |
| Margem sobre a regra de referência | 5 pontos percentuais de indecididos resolvidos a mais, com o mesmo custo |

## 11. Vistorias e regras de referência

**Vistoria.** Vistoriar um assentamento troca o intervalo dos seus indicadores pelo valor observado. O custo é a capacidade de famílias do projeto na relação do SIPRA, um formulário por lote.

**Escolha pelo método.** Em cada passo, vistoria-se o assentamento que mais reduz o número de indecididos por formulário, considerando o pior caso dentro do intervalo, até o teto.

**Regras de referência**, com o mesmo teto:

- **regra metodológica**: vistoria os assentamentos de nota central mais próxima do limiar do conjunto da sua Superintendência e, nos pesos, fixa primeiro a comparação em que os três vetores mais divergem
- **regra de contagem**: ordena pelo número de dimensões com fração acima de 0,5, com empate desfeito pela soma das frações e, persistindo, por sorteio com semente 20261103
- **escolha de um juízo por vez**: fixa a cada passo a comparação que mais reduz os indecididos naquele passo.

## 12. Sensibilidades

| Dimensão | Regra principal | Alternativas |
| --- | --- | --- |
| Universo | Federal, sem Reconhecimento | Com Reconhecimento. Sem os projetos de maioria urbana. Sem os projetos com lacuna de via |
| Tamanho mínimo | 10 domicílios | 30 domicílios |
| Água: chuva | Carência | Adequada |
| Água: poço raso e nascente | Adequados | Carência |
| Energia: borda | 100 m | 0 e 500 m |
| Energia: `SEMRED` | Todas as unidades ativas | Sem as unidades marcadas em `SEMRED` |
| Acesso: distância | 5 km | 2 e 10 km |
| Pesos | Nacionais, entre os três vetores | Por Superintendência. Cada vetor isolado |
| Método | Nota contínua | CRITIC-GRA-3N, CRITIC-MOORA-3N e CRITIC-5N-PROVAN, do grupo do professor Marcos dos Santos, com 0,01 somado às frações nas normalizações logarítmica e não linear |
| Conjunto prioritário | 20% por Superintendência | 10% e 30%. Conjunto nacional |
| Teto de vistoria | 4.393 formulários | 2.000 e 10.000 |

## 13. Estudo de simulação

Antes do cálculo com os dados reais, o procedimento das seções 6 a 11 roda sobre assentamentos artificiais, com a distribuição de pureza dos setores e de domicílios por assentamento medida na auditoria de estrutura, e com indicadores sorteados. A simulação confere se o código faz o que este protocolo diz, se o método distingue indecisão concentrada de indecisão espalhada e se as regras de referência funcionam. Nenhum limiar deste protocolo é ajustado pela simulação ou pelos dados reais.

## 14. Limites declarados

- O artigo ordena carências e mede o quanto a ordem está decidida. Não mede o efeito do investimento, e a decisão de alocação é do INCRA.
- O setor censitário mistura assentados e vizinhos, e o intervalo da seção 6 é largo nos setores de pureza baixa.
- O Censo mede a forma principal de abastecimento, não a qualidade da água.
- O ponto de conexão da unidade consumidora não é a casa, e o significado do campo `SEMRED` não foi confirmado no manual da BDGD, por isso as duas sensibilidades.
- O OpenStreetMap tem lacunas, sobretudo na Amazônia, e a estrada interna do assentamento, que é a obra do INCRA, não é medida por dado público.
- Os pesos objetivos medem informação, e não importância. O juízo do plano A, se houver, é de uma pessoa.
- As fontes têm datas de 2022 a 2026.

## 15. Auditorias anteriores e desvios

As auditorias feitas antes deste registro olharam só a estrutura dos dados, e nenhuma calculou carência.

| Data | O que foi feito | Uso |
| --- | --- | --- |
| 20/10/2026 | Auditoria das bases: cobertura dos perímetros, passagem do setor ao assentamento, pureza dos setores, sigilo agregado, localização das unidades consumidoras e cobertura viária | Universo, regra de atribuição e de sigilo, faixa de borda da energia |
| 28/10/2026 | Recorte territorial: situação e tipo dos setores, setores de divisa, anéis e distância à cidade, sem variável de carência | Regra do recorte urbano e conjunto por Superintendência |

Nenhum desvio registrado até esta versão.

## 16. Referências

ALKIRE, S.; FOSTER, J. Counting and multidimensional poverty measurement. *Journal of Public Economics*, v. 95, n. 7-8, p. 476-487, 2011. DOI 10.1016/j.jpubeco.2010.11.006.

ALMEIDA, I. D. P. et al. Proposta do método CRITIC-GRA-3N e desenvolvimento de uma plataforma computacional em Python. In: SIMPÓSIO BRASILEIRO DE PESQUISA OPERACIONAL, 54., 2022. Anais. DOI 10.59254/sbpo-2022-157380.

BRASIL. Lei nº 8.629, de 25 de fevereiro de 1993.

DE PAULA, N. O. B. et al. CRITIC-MOORA-3N application on a selection of AHTS ships for offshore operations. *Procedia Computer Science*, v. 214, p. 187-194, 2022.

DIAKOULAKI, D.; MAVROTAS, G.; PAPAYANNAKIS, L. Determining objective weights in multiple criteria problems: the CRITIC method. *Computers & Operations Research*, v. 22, n. 7, p. 763-770, 1995.

FUNDAÇÃO NACIONAL DE SAÚDE. *Aspectos conceituais da ruralidade no Brasil e interfaces com o saneamento básico*. Brasília: Funasa, 2021. (Série Subsídios ao Programa Nacional de Saneamento Rural, v. 1).

IBGE. *Censo Demográfico 2022*: agregados por setores censitários, malha de setores e Cadastro Nacional de Endereços para Fins Estatísticos. Rio de Janeiro: IBGE.

INCRA. Instruções Normativas nº 106/2021, 149/2025 e 150/2025. Camada de perímetros dos projetos e relação de projetos (SIPRA).

PIRES, T. et al. Selection of unmanned surface vehicles (USVs): a multicriteria approach utilizing the novel CRITIC-5N-PROVAN method. *IEEE Access*, v. 14, 2026. DOI 10.1109/ACCESS.2026.3737014.

SANTOS, M. dos; COSTA, I. P. A.; GOMES, C. F. S. Multicriteria decision-making in the selection of warships: a new approach to the AHP method. *International Journal of the Analytic Hierarchy Process*, v. 13, n. 1, 2021.

VENTURINI TRINDADE, R. Protocolo metodológico do Artigo 2, versão 0.2. Repositório da frente de pesquisa, 28/10/2026.
