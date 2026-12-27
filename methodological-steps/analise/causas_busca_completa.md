# Causas do atraso: busca causal completa com dados públicos (06/11/2026)

A camada de sinal e a curva de especificações, em [causas_do_atraso_e_judicializacao.md](causas_do_atraso_e_judicializacao.md), deixaram associações de sinal estável na regressão linear, como a da energia com o tempo de entrada da terra. Antes de dizer o que os dados públicos sustentam sobre as causas do atraso, cada caminho precisava ser percorrido até o fim: com erro robusto, com ajuste flexível, com o poder de cada estimativa conhecido e com regras de decisão fixadas antes de rodar. Este registro descreve essa busca e o que ela permite concluir. Todas as estimativas usam a UF tirada da geometria (seção 3.3 do registro das causas) e o universo de 7.134 projetos, com cada endereço do CNEFE contado uma vez por projeto (desvio de 06/11/2026 do protocolo 2.1). Com o universo anterior, de 7.135 projetos, as classes de todas as estimativas eram as mesmas.

## 1. Três etapas, cada uma com o plano fixado antes de rodar

| Etapa | O que estima | Regra de decisão fixada antes |
| --- | --- | --- |
| Energia por subgrupo (`hte_energia.py`) | Efeito do tempo de entrada sobre a carência de energia na floresta causal (CausalForestDML), médio e por região e tercis de capacidade, ano de criação e distância | Um grupo só difere de outro quando os intervalos de 95% não se sobrepõem e os dois passam no placebo, em três sementes e em quatro de cinco subamostras de 80% |
| Água com ajuste flexível (`hte_agua.py`) | O mesmo para a água, com o efeito do Norte e o de fora do Norte | O sinal oposto entre o Norte e fora dele só se mantém se os intervalos não se sobrepõem, os dois passam nos testes e o sinal se mantém sem a distância e em quatro formas de regressão linear |
| Busca completa (`busca_completa.py`) | Todas as hipóteses, tratamentos e resultados em cinco formas de ajuste | Seção 3 |
| Limites formais (`robustez_formal.py`) | Força máxima de um confundidor não observado relativa a três covariáveis de referência, e o efeito ajustado | Seção 3.4 |
| Mediadores de H2 (`mediadores_por_projeto.py`, `mediadores_h2.py`) | Associação da divergência de área com a certificação do perímetro, a titulação e os lotes medidos | Seção 3.5 |

## 2. Energia e água

Na energia, com 5.325 projetos e carência média de 13,3%, o efeito médio de um ano a mais de entrada é de −0,03 ponto percentual, com intervalo de −0,56 a +0,51. Nenhum par de grupos difere, e a homogeneidade não é rejeitada. Na água, com 3.000 projetos e carência média de 6,7%, o efeito é de +0,05 ponto no Norte (520 projetos, intervalo de −0,37 a +0,47) e de −0,24 fora dele (2.480 projetos, de −0,64 a +0,16). Os sinais se mantêm opostos em todos os testes, mas os intervalos se sobrepõem, e pela regra o sinal oposto é uma associação frágil.

A regressão linear explica a diferença em relação à camada de sinal.

| Estrato | Ajuste | Efeito na água por ano | Intervalo de 95% |
| --- | --- | --- | --- |
| Norte | linear, erro robusto | +0,21 ponto | −0,18 a +0,60 |
| Norte | efeito fixo de ano e de UF | +0,13 ponto | −0,13 a +0,38 |
| Fora do Norte | linear, erro robusto | −0,34 ponto | −0,48 a −0,20 |
| Fora do Norte | efeito fixo do ano | −0,38 ponto | −0,53 a −0,24 |
| Fora do Norte | efeito fixo de ano e de UF | −0,09 ponto | −0,23 a +0,06 |

O intervalo do Norte na camada de sinal vinha do estimador linear do DoWhy, que ajusta mínimos quadrados com a covariância padrão, sem erro robusto. Com erro robusto, ele inclui zero. Fora do Norte, a associação negativa resiste ao erro robusto e ao efeito fixo do ano, mas cai a −0,09 ponto com efeito fixo de UF: a variação que a sustenta está entre unidades da federação, e não entre projetos de uma mesma UF.

O diagnóstico da energia, feito depois do resultado e fora do plano (`diag_energia_forma.py`, saída em `diag_energia_forma.txt`), mostra de onde vinha a associação da energia. Na mesma amostra de 5.325 projetos, com erro robusto, o efeito é de +0,20 ponto por ano (intervalo de +0,03 a +0,38) com ano de criação, capacidade e região lineares, e de +0,22 com a distância. Com efeito fixo do ano de criação ele cai a +0,10 (−0,09 a +0,28), e com efeito fixo de ano e de UF, a +0,06 (−0,12 a +0,23). A associação positiva dependia do ajuste linear do ano de criação, compatível com uma relação não linear entre ano de criação e carência que o termo linear não absorve.

## 3. Busca completa

### 3.1 O que foi estimado

| Hipótese | Tratamento | Resultados | Amostra |
| --- | --- | --- | --- |
| H1 | Tempo de entrada em anos, e acima de 2 anos | Água, energia e acesso, como ponto contínuo e como estado não atendido | Camada de sinal |
| H1b | Desapropriação contra as demais formas de obtenção | Os mesmos | Todos os projetos com forma de obtenção |
| H2 | Divergência de área acima de 10%, e a razão contínua em módulo do log | Registro fora do prazo | Projetos com prazo vencido |
| H4 | Infraestrutura não atendida, e o número de itens não atendidos | Registro fora do prazo | Projetos com prazo vencido |
| H3 | Crédito de instalação | Infraestrutura | Não testável: sem dado público por projeto |

Cada par foi estimado de cinco formas: (1) regressão linear com erro robusto HC1, (2) com erro agrupado por UF, (3) com efeito fixo de ano de criação e de UF e erro agrupado por UF (em H4, a Superintendência no lugar da UF), (4) LinearDML e (5) CausalForestDML, ambos da EconML, com florestas aleatórias nos modelos auxiliares. Para cada estimativa, calcula-se o menor efeito detectável com 80% de poder (2,8 erros padrão) e o valor de robustez de Cinelli e Hazlett (2020, equações 18 a 20), a partir da estatística t da forma 3.

### 3.2 Regras de decisão

- **Apoiado:** mesmo sinal nas cinco formas, intervalo que exclui zero nas formas 2, 3 e 4, e valor de robustez acima do R² parcial da covariável observada mais forte.
- **Nulo preciso:** nenhuma das formas 2, 3 e 4 exclui zero, e o intervalo das formas 2 e 3 exclui efeitos de 20% da média do resultado em 10 anos de entrada, numa mudança de categoria do tratamento binário ou num item a mais.
- **Nulo impreciso:** nenhuma das formas 2, 3 e 4 exclui zero, e o intervalo não exclui efeitos desse tamanho.
- **Instável:** qualquer outro caso.
- Com 22 estimativas principais, relata-se o número de rejeições esperado ao acaso e a correção de Holm sobre a forma 3, e uma estimativa apoiada isolada que não passa em Holm não muda a conclusão.
- Para a razão contínua de área, a escala da regra é um desvio padrão, porque o plano não a fixou.

### 3.3 Resultado

Pela regra da seção 3.2, das 22 estimativas principais, 12 fecham com nulo impreciso, 8 são instáveis, 1 fecha com nulo preciso e 1 é apoiada. Com os limites formais da seção 3.4, a estimativa apoiada passa a instável, e nenhuma das 22 é apoiada. Na forma 3, 3 estimativas rejeitam zero a 5%, para 1,1 esperada ao acaso, e nenhuma sobrevive à correção de Holm.

| Caminho | Classificação | Leitura |
| --- | --- | --- |
| H1, tempo de entrada, nos três itens e nas duas medidas | Nulo impreciso em 9 de 12, instável em 3 | Os sinais mudam com a forma de ajuste, e o efeito fixo de UF tira o que resta |
| H1b, desapropriação, água e energia | Instável | −4 a −6 pontos na regressão simples e no LinearDML, sem precisão com erro agrupado ou efeito fixo de UF: a diferença está entre UFs |
| H1b, acesso | Nulo impreciso | |
| H2, divergência de área acima de 10% | Apoiado pela regra da seção 3.2, sem passar em Holm, e instável pelos limites formais da seção 3.4 | +2,3 a +3,5 pontos de registro fora do prazo nas formas 1 a 4, valor de robustez de 0,035 |
| H2, razão contínua de área | Nulo preciso | Sem relação de dose |
| H4, infraestrutura e número de itens | Instável | Positivo só com efeito fixo de Superintendência |
| H3, crédito | Fechado por falta de dado | |

A estimativa apoiada de H2 tem três ressalvas. O resultado está no teto, com 91,9% dos vencidos fora do prazo. A versão contínua do tratamento é um nulo preciso, o que não combina com um mecanismo em que mais divergência traz mais atraso. E a comparação do valor de robustez com o R² parcial da covariável mais forte é a comparação informal contra a qual Cinelli e Hazlett (2020, p. 14 e 22) advertem, o que levou aos limites formais da seção 3.4. Nos projetos criados a partir de 2008, todas as estimativas de H1 fecham com nulo impreciso ou instável.

### 3.4 Limites formais de robustez

A regra da seção 3.2 comparava o valor de robustez com o R² parcial da covariável observada mais forte, comparação que Cinelli e Hazlett (2020, p. 14 e 22) tratam como informal. O critério foi substituído pelos limites formais do mesmo artigo (equações 21 e 22 e Suplemento B, equações 74 a 84), com o plano fixado antes de rodar (sha256 `9266eca218a649b9af29ce4674fe61135d4279b009d7298072e6cbc0117daf78`). Para cada estimativa, na forma 3 com a variância convencional de mínimos quadrados, calcula-se a força máxima de um confundidor não observado k vezes tão forte quanto cada covariável de referência, com k de 1 a 3, e o efeito e o intervalo ajustados. As referências são o logaritmo do tamanho, o grupo dos efeitos fixos de ano de criação e o grupo dos efeitos fixos de UF (de Superintendência em H4), com o R² parcial do grupo pela soma de quadrados dos modelos aninhados. Uma estimativa só continua apoiada se, com k = 1, o intervalo ajustado ficar do mesmo lado do zero que o efeito original para as três referências. Como o limite é superior, um intervalo que passa para o outro sinal quer dizer que algum confundidor mais fraco que o limite leva o efeito a zero.

A única estimativa apoiada pela regra da seção 3.2 é a divergência de área acima de 10% sobre o registro fora do prazo, com 6.458 projetos vencidos e efeito de +2,3 pontos na forma 3 (erro convencional de 0,8 ponto).

| Referência | R² parcial com o tratamento | R² parcial com o resultado | Efeito ajustado com k = 1 | Intervalo ajustado de 95% |
| --- | --- | --- | --- | --- |
| Logaritmo do tamanho | 0,0008 | 0,0010 | +2,3 pontos | +0,7 a +3,8 |
| Efeitos fixos de ano de criação | 0,0134 | 0,2598 | −2,2 pontos | −3,5 a −0,9 |
| Efeitos fixos de UF | 0,0463 | 0,1307 | −3,6 pontos | −5,1 a −2,1 |

Um confundidor tão forte quanto o tamanho do projeto não muda a conclusão, nem com k = 3. Um confundidor tão forte quanto o conjunto dos anos de criação, ou o das UFs, basta para anular e inverter o efeito. A régua é exigente, porque o ano de criação explica 26% da variância residual do registro fora do prazo, e os dados não permitem saber se existe um confundidor não observado dessa força. As outras 21 estimativas não mudam de classe, porque não cumpriam os critérios de sinal e de intervalo. Com isso, das 22 estimativas, 12 fecham com nulo impreciso, 9 são instáveis, 1 fecha com nulo preciso e nenhuma é apoiada. As fórmulas não incorporam o erro agrupado por UF, o que deixa o intervalo ajustado mais estreito e favorece a estimativa, que cai mesmo assim.

### 3.5 Mediadores da divergência de área

H2 ficou instável na ligação direta. O grafo prevê também um caminho pela porta da frente: a área mal definida atrasaria a certificação do perímetro, a medição dos lotes e a titulação, que a IN Incra 106/2021, art. 8º, encadeia com a consolidação, e a falta delas atrasaria o registro. Testar esse caminho exige o SIGEF, que deixou de ter acesso aberto em 05/11/2026: o download por UF e o Acervo Fundiário saíram do ar, e a plataforma nova exige conta gov.br prata ou ouro para qualquer consulta.

**Base.** A frente adotou a cópia pública `GeoOne/incra-brasil`, publicada no Hugging Face pelos mantenedores do plugin GeoINCRA para QGIS e gerada em 29/10/2026, antes do fechamento, fixada no commit `29b840210b124e0d5294c8d7024bedcd956a83b2`. Ela redistribui os arquivos do download aberto do INCRA em recortes FlatGeobuf, com o sha256 de cada arquivo. Antes do uso, a camada de assentamentos da cópia foi comparada registro a registro com a base oficial do INCRA baixada em 06/10/2026 (`sigef_fidelidade_assentamentos.json`): 8.203 dos 8.211 registros são idênticos nos 14 atributos e na geometria, e as diferenças ficam em 11 projetos, com perímetro redesenhado (0,4 a 2,5 km), área calculada ou presença em só uma das bases. É o padrão de duas extrações do mesmo arquivo em datas diferentes. A data mais recente de aprovação no SIGEF público e no privado é 27/10/2026, e a de submissão nas parcelas sem titulação é 05/01/2026 (`sigef_datas_camadas.json`). As camadas do SIGEF, do SNCI e de parcelas trazem nome de pessoa, então ficam fora do git e os scripts as leem sem as colunas de nome e de profissional.

**Mediadores.** Sobre o perímetro oficial, para cada projeto:

| Mediador | Definição |
| --- | --- |
| Certificação do perímetro | Fração da área coberta por polígono público certificado no SIGEF ou no SNCI |
| Titulação | Lotes privados certificados no SIGEF ou no SNCI, sobre a capacidade, limitado a 1 |
| Lotes medidos | Lotes titulados mais parcelas sem titulação, sobre a capacidade, limitado a 1 |

Um polígono privado conta como lote quando o ponto representativo fica dentro do perímetro, a data não é anterior à criação do projeto e a área não passa do dobro da área média do lote. A medida principal conta só o que foi certificado ou submetido até o prazo legal do projeto, para o mediador vir antes do resultado, com os projetos vencidos de prazo posterior à certificação mais antiga das camadas (05/01/2005). A secundária conta tudo até 27/10/2026. Cada mediador passou pelas cinco formas de ajuste da seção 3.1 e pelos limites formais da seção 3.4, com as regras de decisão fixadas antes de rodar. A família principal (data do prazo, divergência acima de 10%) tem correção de Holm.

| Mediador, na data do prazo (5.973 projetos) | Efeito da divergência na forma 3 | Intervalo de 95% | Classe |
| --- | --- | --- | --- |
| Certificação do perímetro (média 0,17) | +0,013 | −0,031 a +0,057 | Nulo impreciso |
| Titulação (média 0,0003) | ≈ 0 | −0,0004 a +0,0004 | Nulo impreciso |
| Lotes medidos (média 0,014) | +0,007 | −0,003 a +0,016 | Instável |

Nenhum mediador da família principal é apoiado nem passa na correção de Holm, e o caminho pela porta da frente fecha com o dado público. Das 12 estimativas do primeiro elo, 7 fecham com nulo impreciso, 1 com nulo preciso e 4 são instáveis. A única com o sinal previsto e intervalo que exclui zero é a certificação do perímetro em 27/10/2026, com 7,0 pontos a menos de área certificada (média de 52,7%), que cai diante de um confundidor tão forte quanto o grupo das UFs. Ela também não separa a divergência que atrasa a certificação da certificação que revela a divergência, porque a área medida vem do perímetro atual.

Duas ressalvas pesam na leitura. A titulação quase não aparece nas camadas: só 6.302 polígonos privados cumprem a regra do lote em todos os projetos, e os dados não permitem saber se isso reflete titulação rara ou titulação que não passa por essas camadas. E o teto de duas vezes a área média do lote é uma escolha fixada antes de rodar, sem calibração. A cópia é redistribuição de terceiro, sem licença declarada, e o artigo cita o INCRA como produtor do dado e a cópia, com o commit, como via de acesso.

## 4. O que se pode dizer

Com a busca completa, nenhum caminho causal entre as condições de entrada e de implantação e o resultado do projeto se sustenta com dado público. Uma parte do problema era de engenharia de dados, e grave: o campo UF dos cadastros públicos não é a UF em cinco Superintendências, e corrigi-lo mudou os números regionais e enfraqueceu o único sinal regional que restava. Depois da correção, a base continua insuficiente para a pergunta causal, por quatro razões medidas:

1. O tratamento é um intervalo entre duas datas administrativas, e não uma medida do esforço de implantação.
2. A infraestrutura é medida de 2022 a 2025, anos ou décadas depois do prazo de muitos projetos.
3. Os mecanismos de execução (orçamento por projeto e crédito de instalação) não estão em dado público aberto. A certificação e a titulação foram medidas pela cópia pública do SIGEF e do SNCI (seção 3.5), sem associação apoiada com a divergência de área, e a titulação quase não aparece nessas camadas.
4. A variação que existe está entre unidades da federação, onde há só 27 unidades e qualquer política ou geografia estadual não observada se confunde com o tratamento.

Os nulos são, na maior parte, imprecisos: os dados não descartam efeitos da ordem de 20% da média do resultado. Por isso a conclusão não é que a demora não importa, e sim que o dado público não permite saber. Para que a pergunta tenha resposta, seria preciso publicar, por projeto, as datas de cada etapa da implantação, a execução orçamentária, o crédito de instalação concedido e a certificação e titulação dos lotes.

## 5. Como reproduzir

A partir da raiz do repositório, com as versões de dados `v0.1-dados` (perímetros) e `v0.2-dados` (malha municipal). `uf_geografica.py` exige `geopandas`, e os demais scripts, `dowhy`, `econml`, `statsmodels`, `pandas` e `pyarrow`.

```bash
C=scripts/analysis/artigo_03/causas
I=data/processed/artigo_03/insumos
O=data/processed/artigo_03/causas
PER=data/raw/incra_perimetros/Assentamento_Brasil.parquet
python3 $C/uf_geografica.py $PER data/raw/ibge_malha_municipal_2024/BR_Municipios_2024.parquet $I/uf_geografica.csv
A="$I/estados_por_projeto.json $I/sipra_projetos.csv $PER $I/recorte_por_assentamento.csv"
python $C/hte_energia.py $A $O/hte_energia.json
python $C/hte_agua.py $A $O/hte_agua.json
python $C/busca_completa.py $A $O
python $C/robustez_formal.py $A $O/busca_completa.json $O/robustez_formal.json
R=29b840210b124e0d5294c8d7024bedcd956a83b2
bash scripts/import/baixar_sigef_geoone.sh data/raw/sigef_geoone $R sigef_publico sigef_privado parcela_geo_sem_titulacao assentamentos
bash scripts/import/baixar_sigef_geoone.sh data/raw/sigef_geoone_snci $R snci_publico snci_privado
python3 $C/fidelidade_espelho_sigef.py data/raw/sigef_geoone/assentamentos $PER $O/sigef_fidelidade_assentamentos.json
python3 $C/datas_espelho_sigef.py data/raw/sigef_geoone $O/sigef_datas_camadas.json
M=data/raw/sigef_geoone/derivados/mediadores_por_projeto.csv
mkdir -p data/raw/sigef_geoone/derivados
python3 $C/mediadores_por_projeto.py $I/estados_por_projeto.json $PER data/raw/sigef_geoone data/raw/sigef_geoone_snci $M
python $C/mediadores_h2.py $A $M $O/mediadores_h2.json
python $C/diag_energia_forma.py $A > $O/diag_energia_forma.txt
```

Os quatro scripts da seção 3.5 que leem geometria exigem `geopandas`, `pyogrio` e `shapely`, e os mediadores por projeto ficam em `data/raw/`, fora do git, porque derivam de camadas com nome de pessoa. `estima.py`, usado por todos os scripts, lê `uf_geografica.csv` ao lado de `recorte_por_assentamento.csv`. As sementes estão fixadas (20261105).

## Referências

CINELLI, C.; HAZLETT, C. Making sense of sensitivity: extending omitted variable bias. Journal of the Royal Statistical Society, Series B (Statistical Methodology), v. 82, n. 1, p. 39-67, 2020. DOI: 10.1111/rssb.12348. Cópia aberta: preprint dos autores em https://carloscinelli.com/files/Cinelli%20and%20Hazlett%20-%20Making%20Sense%20of%20Sensitivity.pdf.

GEOONE. Base vetorial INCRA (incra-brasil). Hugging Face, 2026. Commit 29b840210b124e0d5294c8d7024bedcd956a83b2. Redistribuição das bases do SIGEF, do SNCI e de projetos de assentamento do Instituto Nacional de Colonização e Reforma Agrária. Disponível em: https://huggingface.co/datasets/GeoOne/incra-brasil. Acesso em: 6 nov. 2026.
