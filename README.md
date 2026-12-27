
# Procedimentos para análise da consolidação dos assentamentos da reforma agrária no Brasil

## Apresentação

Este repositório reúne os dados, scripts, documentos metodológicos e materiais suplementares utilizados na pesquisa sobre a consolidação dos projetos de assentamento da reforma agrária no Brasil e sua representação nos registros públicos do Instituto Nacional de Colonização e Reforma Agrária (INCRA).

O estudo investiga a denominada **saída invisível**, caracterizada pela possibilidade de consolidação de projetos de assentamento em razão do decurso do prazo legal, sem que essa condição esteja necessariamente identificada nos registros públicos disponíveis. A pesquisa examina a relação entre o prazo legal de consolidação, as fases registradas no cadastro administrativo e a existência de atos publicados no Diário Oficial da União.

O universo de análise compreende **7.134 projetos federais de assentamento com perímetro público**, selecionados a partir de critérios de modalidade, forma de obtenção e presença de pelo menos dez domicílios do Cadastro Nacional de Endereços para Fins Estatísticos (CNEFE) dentro do perímetro.

A investigação utiliza diferentes fontes de informação, incluindo a legislação aplicável à consolidação dos assentamentos, o cadastro de projetos do INCRA, os perímetros georreferenciados e o texto integral da Seção 1 do Diário Oficial da União, no período de 2002 a 2026.

A identificação dos atos de consolidação combina regras de busca previamente registradas, leitura automatizada por modelo de linguagem e auditoria humana. Também são examinadas as condições de infraestrutura dos projetos, considerando abastecimento de água, fornecimento de energia elétrica e acesso viário, bem como os limites das informações disponíveis em bases públicas.

## Objetivos

- Investigar se a consolidação dos projetos de assentamento pelo decurso do prazo legal está representada nos registros públicos.
- Examinar a correspondência entre os atos publicados no Diário Oficial da União e as fases registradas no cadastro do INCRA.
- Avaliar o que os dados públicos permitem determinar sobre o atendimento das condições de infraestrutura dos projetos.
- Identificar limitações das fontes de dados e situações que dependem de verificação em campo.
- Documentar os procedimentos metodológicos e analíticos para assegurar a rastreabilidade e a reprodutibilidade da pesquisa.

## Universo e fontes de dados

O universo reúne 7.134 projetos de assentamento federais com perímetro público, selecionados a partir da relação inicial de 9.964 projetos.

A seleção considera projetos com forma de obtenção diferente de reconhecimento, pertencentes às modalidades de reforma agrária criadas pelo INCRA e com pelo menos dez domicílios do CNEFE dentro do perímetro.

As principais fontes de dados são:

- **INCRA:** cadastro administrativo dos projetos de assentamento e informações sobre suas fases.
- **INCRA:** perímetros públicos georreferenciados dos projetos de assentamento.
- **IBGE:** informações do Censo Demográfico 2022 e do Cadastro Nacional de Endereços para Fins Estatísticos (CNEFE).
- **Diário Oficial da União:** coleção de arquivos XML da Seção 1, disponibilizada pela Imprensa Nacional, de 2002 a 2026.
- **Legislação:** normas relacionadas à consolidação dos projetos de assentamento, especialmente as Instruções Normativas INCRA nº 106/2021 e nº 149/2025.

## Procedimentos metodológicos

### Identificação dos atos de consolidação

A busca pelos atos percorre o texto integral da Seção 1 do Diário Oficial da União, entre 2002 e 2026. Uma extração ampla identifica atos do INCRA que mencionam consolidação em associação com assentamentos ou com a instrução normativa vigente.

Em seguida, aplica-se uma regra de busca mais restrita, registrada antes da leitura humana, que considera a presença conjunta de referência à consolidação, verbo de efeito e identificação de projeto na parte dispositiva do ato.

A leitura dos documentos combina processamento automatizado por modelo de linguagem e avaliação humana. Os resultados são submetidos a procedimentos de auditoria e verificação de correspondência literal entre os trechos identificados e os documentos originais.

### Avaliação da infraestrutura

A análise considera três dimensões:

- **Água:** avaliação da parcela de domicílios sem abastecimento adequado, considerando os limites de identificação decorrentes da agregação dos dados censitários por setor.
- **Energia elétrica:** estimativa da parcela de domicílios sem unidade consumidora na base da distribuidora.
- **Acesso viário:** proporção de domicílios localizados a mais de cinco quilômetros de uma via de tráfego permanente, com base no Sistema Nacional de Viação e no OpenStreetMap.

Para cada dimensão, são estabelecidos critérios de classificação em atendido, não atendido ou indeterminado, considerando os limites das estimativas, os pontos de corte e as margens de erro adotadas.

## Protocolo de pesquisa

O protocolo metodológico foi registrado em **3 de novembro de 2026**, antes do cálculo das privações e da leitura do texto integral do Diário Oficial da União.

Foram estabelecidas quatro hipóteses:

- **H1:** menos da metade dos projetos com prazo vencido depois de 1º de junho de 2017 possui ato de consolidação no Diário Oficial da União.
- **H2:** a Superintendência Regional melhora a previsão da fase 07 do cadastro, considerando a idade do projeto.
- **H3:** a classe legal do projeto melhora a previsão de um estado indeterminado da água, além do que já é explicado pela pureza dos setores censitários.
- **H4:** nos projetos localizados em setores quase puros, existe associação entre as privações de água, energia elétrica e acesso.

A análise divide os projetos em conjuntos exploratório e confirmatório, com sorteio por grupos de projetos que compartilham setores censitários. As escolhas metodológicas são documentadas, incluindo alterações posteriores ao protocolo e respectivas justificativas.

## Reprodutibilidade e transparência

O repositório tem como finalidade documentar os procedimentos empregados na pesquisa, preservar o histórico das decisões metodológicas e disponibilizar os materiais necessários à compreensão e à reprodução das análises.

São considerados aspectos de rastreabilidade das fontes, critérios de seleção dos projetos, regras de busca documental, procedimentos de leitura automatizada, auditorias humanas, testes estatísticos e análises de sensibilidade.

As limitações das bases públicas são explicitadas, especialmente nos casos em que os registros administrativos ou as informações geoespaciais não permitem determinar integralmente a situação dos projetos.

## Recursos computacionais

As análises foram desenvolvidas em Python 3.12.3, utilizando as seguintes bibliotecas e ferramentas:

- pandas 2.3.3
- NumPy 2.5.4
- SciPy 1.18.1
- GeoPandas 1.1.3
- Shapely 2.1.2
- statsmodels 0.15.0
- scikit-learn 1.8.0
- matplotlib 3.11.2
- krippendorff 0.9.0

Para a leitura automatizada dos atos, foi utilizado o modelo Qwen3.8-27B, quantizado em NVFP4 e executado por meio do vLLM 0.24.0.

## Artigo relacionado

**A saída invisível: consolidação por prazo e registro público nos assentamentos da reforma agrária no Brasil.**

Este artigo apresenta os resultados da pesquisa desenvolvida com base nos dados, procedimentos metodológicos e análises disponibilizados neste repositório.

## Material suplementar

O documento apresenta o detalhamento técnico da pesquisa, incluindo as regras de busca e leitura dos atos oficiais, fórmulas, testes estatísticos, hipóteses, procedimentos metodológicos e análises de sensibilidade.

- [Acessar material suplementar](docs/material_suplementar.pdf)

## Licença e utilização

A utilização, o compartilhamento e a redistribuição dos materiais disponibilizados neste repositório devem observar as condições de licenciamento aplicáveis a cada arquivo e às respectivas fontes de dados.
