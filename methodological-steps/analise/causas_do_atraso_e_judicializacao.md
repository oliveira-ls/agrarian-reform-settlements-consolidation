# Causas do atraso e judicialização: registro metodológico (05/11/2026)

Os projetos de assentamento passam do prazo legal sem a infraestrutura que a IN 106/2021, art. 8º, exige para a consolidação, e quem lê o Artigo 3 vai perguntar por quê. Antes de responder, é preciso saber o que os dados públicos conseguem sustentar. Este registro descreve duas investigações exploratórias com esse fim. A primeira levanta quanto da reforma agrária chega aos tribunais e sobre quais temas. A segunda testa, com grafo causal explícito e refutações, se as condições de entrada da terra explicam a carência que o artigo mede. Tudo aqui é exploratório. Nenhum resultado entra no artigo como causa sem passar pelas refutações descritas na seção 3 e sem fonte aberta fichada para cada seta do grafo.

## 1. Dados e insumos

| Insumo | Onde está | O que é |
| --- | --- | --- |
| Espelhos de acórdãos do STJ | `data/raw/stj_espelhos/`, versão `v0.4-dados` | 298.432 registros da Primeira Turma, da Segunda Turma e da Primeira Seção, licença CC BY, um Parquet por pacote, com dicionário em `data/dicionario/stj_espelhos.md` |
| Metadados do DataJud | Consulta à API pública do CNJ, sem cópia local | Contagens por tribunal, ano, classe e assunto. A chave pública da API é publicada pelo CNJ e lida de arquivo local, fora do repositório |
| Perímetros dos assentamentos | `data/raw/incra_perimetros/`, versão `v0.1-dados` | Forma de obtenção, data de obtenção e área |
| `sipra_projetos.csv` | `data/processed/artigo_03/insumos/` | Relação do SIPRA com as colunas usadas: nome, município, área, famílias, capacidade, fase, data de criação, forma de obtenção, superintendência e UF |
| `recorte_por_assentamento.csv` | `data/processed/artigo_03/insumos/` | Recorte do Artigo 3 por projeto: região (pela UF geográfica desde 06/11/2026), pertença ao conjunto do artigo e contagens de domicílios do Censo 2022 dentro e no entorno do perímetro |
| `estados_por_projeto.json` | `data/processed/artigo_03/insumos/` | Estado de cada item (água, energia e acesso) por projeto, com os intervalos da identificação parcial da água nas variantes de sensibilidade e a marca de lacuna do mapa viário |

Os três arquivos de `insumos/` são saídas da análise principal do Artigo 3, guardadas aqui como cópia congelada para que as análises deste registro se reproduzam sem ela. O sha256 de cada um está em `data/processed/README.md`.

## 2. Judicialização

### 2.1 Método

A regra de busca, o universo e os tópicos foram fixados antes da leitura, em [judicializacao_regra_de_busca.md](judicializacao_regra_de_busca.md). O panorama do DataJud conta processos dos assuntos 11873 e 10124 nos seis TRFs e no STJ, por ano de ajuizamento, pela classe ação civil pública e pelo cruzamento com assuntos de posse, crédito e infraestrutura. A data de ajuizamento aparece em duas codificações na API (data ISO e número no formato AAAAMMDDhhmmss indexado como milissegundos), por isso o ano é contado por faixas numéricas de cada ano civil nas duas formas. Os espelhos do STJ passam pelo filtro de universo, cada acórdão recebe os tópicos cujos termos aparecem na ementa ou nas informações complementares, e a ligação a projeto procura o nome do projeto e a UF no texto do acórdão e descarta nome ambíguo. A classificação por termos foi depois substituída pela leitura de todos os acórdãos, conforme a seção 2.2.

### 2.2 Resultados

O DataJud registra 15.176 processos nos dois assuntos, 14.941 com data, com crescimento contínuo desde os anos 1990 e pico em 2025 (1.351). As ações civis públicas somam 295, das quais 188 no TRF1. Os assuntos de infraestrutura quase não aparecem: saneamento 4, água e esgoto 3, fornecimento de energia elétrica 2. Os cruzamentos mais frequentes são esbulho, turbação ou ameaça (281) e obrigação de fazer ou não fazer (161).

Dos 298.432 espelhos lidos, a regra de 05/11/2026 punha 1.363 acórdãos no universo da reforma agrária. A conferência da amostra mostrou que essa regra misturava causas tributárias e casos ligados só pelo nome do INCRA e que seus tópicos além da obtenção casavam termos usados em outro sentido. Por isso todos os 1.363 acórdãos foram lidos, sob critérios escritos, e o resultado abaixo é o da leitura, descrita em [judicializacao_auditoria.md](judicializacao_auditoria.md), que também mede as regras por termos contra ela. A tabela publicada antes com a regra de 05/11/2026 fica superada.

Dos 1.363 acórdãos, 1.122 tratam de reforma agrária, 224 não tratam (141 deles tributários) e 17 são indeterminados, porque o registro público não mostra o assunto. A distribuição por tópico, com mais de um tópico por acórdão, é a seguinte.

| Tópico | Acórdãos | Parcela do universo |
| --- | --- | --- |
| Obtenção da terra | 1.077 | 96,0% |
| Ambiental | 127 | 11,3% |
| Posse e conflito | 106 | 9,4% |
| Seleção e beneficiários | 30 | 2,7% |
| Titulação | 9 | 0,8% |
| Infraestrutura | 3 | 0,3% |
| Crédito | 0 | 0% |
| Consolidação | 0 | 0% |

O litígio que chega ao STJ é quase todo sobre a entrada da terra (indenização, justo preço, juros, produtividade, títulos da dívida agrária). A matéria ambiental aparece, em 122 dos 127 casos, só no cálculo da indenização ou da produtividade. A implantação do assentamento quase não chega ao tribunal: 3 acórdãos de infraestrutura e nenhum de crédito ou de consolidação em 1.122. Seis acórdãos se ligam a 3 projetos do universo do artigo, ligação conferida por leitura, e 103 nomes ambíguos foram descartados. Por isso a judicialização entra como contexto agregado e não como variável por projeto.

### 2.3 Limites

O STJ recebe só a parte das causas que sobe por recurso, e o espelho resume as teses, de modo que a ausência de litígio sobre implantação no STJ não prova a ausência dele nas instâncias de origem. O resultado do julgamento não foi auditado e não é relatado. O DataJud não liga processo a projeto nem a município IBGE.

## 3. Causas do atraso

### 3.1 Hipóteses e grafos

Quatro hipóteses foram escritas como grafos causais antes de qualquer estimativa, um grafo por hipótese, com o papel de cada variável e a origem de cada seta. Para cada cenário de observação, o DoWhy informa se o efeito é identificável e lista os conjuntos mínimos de ajuste. A figura está em `outputs/figures/artigo_03/hipoteses_causais.png`, e as tabelas por hipótese em `data/processed/artigo_03/causas/grafos/`.

| Hipótese | Tratamento | Resultado | Identificação |
| --- | --- | --- | --- |
| H1 | Tempo entre obter a terra e criar o projeto | Infraestrutura não atendida | Porta dos fundos, ajustando região, ano de criação e tamanho |
| H2 | Divergência entre área declarada e área medida | Registro fora do prazo legal | Porta dos fundos com o mesmo ajuste, e porta da frente por certificação e titulação, se observadas |
| H3 | Crédito de instalação | Infraestrutura não atendida | Identificável, mas sem dado público de crédito por projeto, portanto não testada |
| H4 | Infraestrutura não atendida | Registro fora do prazo legal | Ajustando região, ano de criação e superintendência |

Só duas setas têm fonte conferida, ambas em norma: a desapropriação segue rito judicial próprio (Lei Complementar 76/1993, art. 1º), e a Superintendência Regional pode afastar a consolidação por decisão fundamentada (IN 106/2021, art. 7º, § 5º). As demais setas estão marcadas como proposta de trabalho, a fundamentar em literatura.

### 3.2 Estimador e refutações

O efeito é estimado por regressão linear com ajuste pela porta dos fundos (DoWhy), com efeito lido como variação na probabilidade. Um efeito só é tratado como sobrevivente quando passa nas três refutações básicas: o tratamento placebo fica perto de zero, e a causa comum aleatória e os subconjuntos dos dados mantêm o sinal e ficam a menos de 20% da estimativa. Os sobreviventes passam ainda pela simulação de uma causa comum não observada, numa grade de forças relativas ao desvio padrão do tratamento e do resultado, até 0,2.

### 3.3 UF tirada da geometria

O campo chamado UF na relação do SIPRA e na camada de perímetros é o prefixo do código do projeto, e em cinco Superintendências ele não é uma unidade da federação: MB (Sul do Pará), SM (Santarém), AT (Altamira), MF (Médio São Francisco) e DF (Distrito Federal e Entorno). Em 1.188 dos 8.096 perímetros o prefixo difere da UF real, e no universo de 7.135 projetos 882 ficavam sem região. Todas as estimativas desta seção usam a UF tirada da geometria por `uf_geografica.py`: a UF do município da malha de 2024 do IBGE que contém um ponto interno de cada perímetro, gravada em `data/processed/artigo_03/insumos/uf_geografica.csv`. As saídas publicadas antes desta correção ficam no histórico do repositório e são substituídas pelas de agora.

### 3.4 Primeira estimativa

Na definição original, H1 é nula: um ano a mais de entrada muda a infraestrutura não atendida em −0,03 ponto percentual, com intervalo que inclui zero, em 6.988 projetos. Os efeitos que aparecem dependem de como o resultado é medido: +0,22 ponto por ano com a lacuna do mapa contada como não atendido, +0,20 no acesso isolado e −0,48 na água isolada. H2 dá 3,5 pontos a mais de registro fora do prazo nos projetos com área medida divergente da declarada em mais de 10%, sobre um resultado no teto (92% dos vencidos estão fora do prazo). H4 não sobrevive às refutações.

### 3.5 Auditoria de sinal

A auditoria (`auditoria_sinal.json`) mostrou três problemas de medida que bastam para apagar ou inventar um efeito.

1. **O tempo de entrada mistura dois processos.** A mediana é de 12,9 anos na arrecadação e de 0,86 ano na desapropriação, porque terra pública antiga e aquisição contestada não medem a mesma coisa. Há 579 registros com zero dia e 717 com até 30 dias, o que indica data preenchida por padrão, além de 130 com criação anterior à obtenção.
2. **O acesso não atendido é, na maior parte, falta de mapa.** 73,4% dos projetos com acesso não atendido são lacuna do mapa viário, e não ausência medida de estrada.
3. **A carência se concentra no Norte.** A infraestrutura não atendida é de 34,4% no Norte e de 4,9% a 12,5% nas demais regiões, e a água não atendida é de 13,4% no Norte contra no máximo 6,3% fora dele.

### 3.6 Camada de sinal e curva de especificações

A estimativa foi refeita (`estimativas_camada_sinal.json`) só onde a medida carrega sinal: tempo de entrada só para aquisição contestada, sem os registros de até 30 dias, negativos ou acima de 25 anos, com resultados contínuos (energia no ponto de 100 m, acesso no ponto de 5 km sem lacuna do mapa, água como ponto médio do intervalo de largura até 0,2). A curva de especificações (`curva_especificacoes.csv`, 432 estimativas) varreu as escolhas de limpeza. Nessa camada, a regressão linear mostra efeitos de sinal estável, como a energia no Brasil (+0,39 ponto por ano em mediana, mesmo sinal em 100% das especificações) e a água fora do Norte (−0,31 ponto por ano, mesmo sinal em 100%). Esses efeitos usam o intervalo do estimador linear do DoWhy, sem erro robusto, e o ajuste linear do ano de criação, e por isso foram submetidos à busca completa da seção 3.7 antes de qualquer leitura.

### 3.7 Busca completa

A busca completa, com as cinco formas de ajuste, o poder de cada estimativa, a sensibilidade a causa não observada e as regras de decisão fixadas antes de rodar, está em [causas_busca_completa.md](causas_busca_completa.md). Nenhum caminho causal entre as condições de entrada e implantação e o resultado do projeto se sustenta com dado público: H1 e a comparação por forma de obtenção não resistem ao efeito fixo de UF, H2 tem uma associação no corte binário sem relação de dose e sem sobreviver à correção para múltiplas comparações, H4 é instável e H3 não é testável. Os efeitos da camada de sinal da seção 3.6 não resistem ao ajuste flexível.

### 3.8 Próximos passos

- Os mediadores de H2 (certificação, lotes medidos e titulação) foram medidos pela cópia pública do SIGEF e do SNCI, depois do fim do acesso aberto ao SIGEF em 05/11/2026. Nenhum é apoiado, como registra a seção 3.5 de [causas_busca_completa.md](causas_busca_completa.md).
- Fonte aberta fichada para cada seta proposta.

## 4. Como reproduzir

A partir da raiz do repositório, com as versões de dados `v0.1-dados` e `v0.4-dados` baixadas. As análises causais exigem `dowhy`, `networkx`, `Pillow`, `pandas`, `pyarrow` e o Graphviz.

```bash
# Espelhos do STJ: download, manifesto e conversao (ou baixar a v0.4-dados)
python3 scripts/import/baixar_stj_espelhos.py
python3 scripts/import/converter_stj_espelhos_parquet.py

J=scripts/analysis/artigo_03/judicializacao
P=data/processed/artigo_03
I=$P/insumos

# Panorama do DataJud (chave publica do CNJ em arquivo local)
python3 $J/panorama_datajud.py CAMINHO_DA_CHAVE $P/judicializacao/datajud_panorama.json

# Classificacao e ligacao a projeto
python3 $J/classifica_stj.py data/raw/stj_espelhos $P/judicializacao
python3 $J/liga_projetos_stj.py data/raw/stj_espelhos $P/judicializacao/stj_classificados.jsonl $I/sipra_projetos.csv \
  $I/estados_por_projeto.json $P/judicializacao/stj_ligacao_agregados.json $P/judicializacao/stj_por_projeto.csv

# Causas do atraso (a UF geografica exige geopandas e as versoes v0.1-dados e v0.2-dados)
C=scripts/analysis/artigo_03/causas
python3 $C/uf_geografica.py data/raw/incra_perimetros/Assentamento_Brasil.parquet data/raw/ibge_malha_municipal_2024/BR_Municipios_2024.parquet $I/uf_geografica.csv
ARGS="$I/estados_por_projeto.json $I/sipra_projetos.csv data/raw/incra_perimetros/Assentamento_Brasil.parquet $I/recorte_por_assentamento.csv"
(cd $C && python hipoteses.py ../../../../$P/causas/grafos)
python $C/auditoria_sinal.py $ARGS $P/causas/auditoria_sinal.json
python $C/estima.py $ARGS $P/causas/estimativas_exploratorias.json
python $C/sensibilidade_nao_observada.py $ARGS $P/causas/sensibilidade_nao_observada.json
python $C/estima_sinal.py $ARGS $P/causas/estimativas_camada_sinal.json
python $C/curva_especificacoes.py $ARGS $P/causas
```

A auditoria da classificação dos acórdãos, que substitui os tópicos da regra de busca, se reproduz pelos comandos da seção 7 de [judicializacao_auditoria.md](judicializacao_auditoria.md).

As sementes aleatórias estão fixadas nos scripts (20261105), e os arquivos de `data/processed/artigo_03/` devem sair idênticos byte a byte. O panorama do DataJud é a exceção, porque a API é atualizada continuamente.
