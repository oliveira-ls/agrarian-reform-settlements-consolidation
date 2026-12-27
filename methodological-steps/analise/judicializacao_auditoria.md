# Judicialização: auditoria completa da classificação dos acórdãos do STJ (06/11/2026)

A regra de busca fixada em 05/11/2026, em [judicializacao_regra_de_busca.md](judicializacao_regra_de_busca.md), classificava os acórdãos por termos e previa conferir uma amostra de 60. A conferência da amostra mostrou que a regra punha no universo causas tributárias e casos em que "reforma agrária" só aparecia no nome do INCRA ou de ministério, e que os tópicos além da obtenção da terra casavam termos usados em outro sentido no texto jurídico. Um número que depende de uma regra assim não pode ir ao artigo nem ao painel, e uma amostra não basta quando o conjunto inteiro cabe numa leitura. Por isso a classificação foi refeita por leitura de todos os acórdãos, e as regras por termos passaram a ser medidas contra essa leitura.

## 1. O que mudou em relação à regra de 05/11/2026

A regra de 05/11/2026 (regra 1) continua registrada, e os resultados dela continuam nos arquivos de `data/processed/artigo_03/judicializacao/` que não estão em `auditoria/`. Este documento declara dois desvios.

1. **Regra 2.** Uma segunda regra por termos (`classifica_stj_regra2.py`) tira o nome de órgãos antes de buscar "reforma agrária", separa as causas tributárias e troca os termos genéricos por expressões do contexto agrário (por exemplo, "lote do assentamento" no lugar de "lote", "infraestrutura do assentamento" no lugar de "acesso").
2. **Auditoria completa.** O resultado oficial deixa de ser o de uma regra e passa a ser o da leitura de cada acórdão que a regra 1 ou a regra 2 põe no universo, 1.363 ao todo, sob os critérios da seção 2. As duas regras ficam como aproximações reproduzíveis, com precisão e cobertura medidas contra a leitura.

## 2. Critérios de leitura

Um acórdão pertence ao universo quando trata de reforma agrária: desapropriação por interesse social para reforma agrária ou movida pelo INCRA, títulos da dívida agrária, vistoria de produtividade, terra pública arrecadada ou discriminada para reforma agrária ou colonização, projeto de assentamento, assentados e beneficiários, lotes, títulos dados a assentados, crédito e infraestrutura de assentamento, conflito possessório ligado à reforma agrária. Fica fora, com o motivo registrado, a causa tributária, o caso em que o vínculo é só o nome de órgão, o território quilombola, a terra indígena, a desapropriação ambiental sem reforma agrária, a desapropriação por utilidade pública e qualquer outro assunto.

| Tópico | Conta quando o acórdão decide ou discute | Não conta |
| --- | --- | --- |
| Obtenção da terra | desapropriação e seu processo, indenização, justo preço, TDA, juros da desapropriação, vistoria e produtividade, imissão na posse, arrecadação e discriminação | desapropriação citada só como contexto |
| Posse e conflito | invasão, esbulho, turbação, reintegração ou manutenção de posse, posseiros na área, conflito agrário, ocupação como fator de depreciação | "efetiva ocupação" como termo técnico da desapropriação indireta |
| Seleção e beneficiários | seleção, inclusão, exclusão e direitos de assentados, lotes, ocupante irregular de lote, ordem de preferência do art. 19 da Lei 8.629/1993 | "restou assentado" no sentido de "ficou decidido" |
| Titulação | título de domínio, concessão de uso ou de direito real de uso dados a assentados, cláusulas resolutivas | registro ou domínio do imóvel desapropriado |
| Crédito | crédito de instalação, Pronaf, Procera, fomento a assentados | crédito rural em execução fiscal |
| Infraestrutura | estrada, energia, água, saneamento e habitação do assentamento | "saneamento" de vício processual, "acesso" na avaliação |
| Consolidação | consolidação ou emancipação do projeto | "entendimento consolidado" |
| Ambiental | preservação permanente, reserva legal, cobertura vegetal, desmatamento, licenciamento, com o contexto marcado como avaliação (só no cálculo da indenização ou da produtividade) ou conflito (objeto do litígio) | menção de passagem |

## 3. Como a leitura foi feita

Os 1.363 acórdãos foram divididos em sete lotes por `lotes_auditoria_stj.py`: seis com os 1.124 que a regra 2 mantém e um com os 239 que ela exclui. Cada bloco traz a ementa, o início das informações complementares e, para cada tópico da regra 2, o termo que disparou com o contexto em volta. A leitura foi assistida por modelo de linguagem, com os critérios da seção 2 escritos antes e iguais para todos os lotes, e cada acórdão recebeu um veredicto sem texto copiado e sem nome de pessoa. Três conferências fecham a leitura.

1. **Calibração.** Os 60 acórdãos da amostra prevista na regra de 05/11/2026, lidos antes como referência, estão espalhados pelos lotes. Em 58 o veredicto do lote coincide com o de referência. Nos 2 restantes o lote marcou dúvida onde a referência marcou reforma agrária, porque a finalidade só aparecia na parte das informações complementares que o bloco não trazia.
2. **Dúvidas.** Os 34 acórdãos marcados como dúvida foram relidos com o registro público completo (ementa inteira, informações complementares, legislação citada e termos do tesauro). Dezessete entraram no universo e 17 ficaram indeterminados, porque o registro público não mostra a finalidade nem o assunto de fundo (ementa só processual, execução contra o INCRA sem a ação de origem, desapropriação sem finalidade escrita). Os indeterminados ficam fora de todas as parcelas e são relatados à parte.
3. **Ligação a projeto.** Os acórdãos ligados a projetos por nome e UF foram lidos com o trecho da ligação. Todas as ligações estão corretas, e um acórdão que o lote pôs fora, um processo disciplinar por concessão irregular de lote num projeto de assentamento, voltou ao universo no tópico de beneficiários. A ligação usa a UF de cada projeto tirada da geometria, porque o campo UF do cadastro é o prefixo do código e em cinco Superintendências não é uma unidade da federação. Com a UF corrigida, "PA" deixou de valer como sigla do Pará, porque é também a sigla de projeto de assentamento, e a UF do texto passou a contar pela sigla em forma de endereço, pelo nome do estado ou pelo município do projeto. Esse ajuste, declarado como desvio da regra de 05/11/2026, rejeitou três ligações novas que só a sigla de assentamento sustentava, e as seis ligações conferidas permanecem. Os nomes ambíguos descartados passam de 103 para 184, porque projetos com o mesmo nome passam a disputar a mesma UF.

Os veredictos de cada lote, a revisão das dúvidas e a consolidação estão em `data/processed/artigo_03/judicializacao/auditoria/`, com o campo `decisao` dizendo de qual etapa saiu cada veredicto final.

## 4. Resultado

Dos 1.363 acórdãos lidos, 1.122 tratam de reforma agrária, 224 não tratam e 17 são indeterminados. Os que não tratam são, em sua maioria, causas tributárias (141), seguidas de vínculo só pelo nome de órgão (29), outros assuntos (26), utilidade pública (11), território quilombola (8), desapropriação ambiental (6) e terra indígena (3).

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

O litígio de reforma agrária que chega ao STJ é, quase todo, litígio sobre a entrada da terra. A matéria ambiental aparece em 127 acórdãos, mas em 122 deles só como parte do cálculo da indenização ou da produtividade, e em 5 como objeto do litígio. A implantação do assentamento, que é o que o Artigo 3 mede, quase não chega ao tribunal: 3 acórdãos de infraestrutura, nenhum de crédito e nenhum de consolidação em 1.122. Seis acórdãos se ligam a 3 projetos do universo do artigo: dois sobre o despejo de famílias assentadas, três sobre a expedição de título de domínio a assentado e um sobre a concessão irregular de lote.

## 5. As regras medidas contra a leitura

Precisão é a parcela dos acórdãos atribuídos pela regra que a leitura confirma. Cobertura é a parcela dos acórdãos que a leitura reconhece e que a regra atribuiu. Os indeterminados ficam de fora das duas contas.

| Item | Reais pela leitura | Regra 1, precisão | Regra 1, cobertura | Regra 2, precisão | Regra 2, cobertura |
| --- | --- | --- | --- | --- | --- |
| Universo | 1.122 | 83,4% | 100,0% | 94,6% | 94,2% |
| Obtenção da terra | 1.077 | 98,2% | 98,6% | 99,1% | 94,0% |
| Posse e conflito | 106 | 50,6% | 74,5% | 88,3% | 85,8% |
| Seleção e beneficiários | 30 | 9,3% | 40,0% | 29,4% | 50,0% |
| Titulação | 9 | 8,5% | 66,7% | 42,9% | 66,7% |
| Infraestrutura | 3 | 6,1% | 66,7% | 25,0% | 33,3% |
| Consolidação | 0 | 0 de 25 | sem casos | 0 de 2 | sem casos |
| Ambiental | 127 | 88,9% | 18,9% | 94,2% | 89,0% |

A regra 1 acerta a obtenção e erra os tópicos raros, que eram justamente os que importavam para a pergunta da implantação: das 25 atribuições de consolidação e das 33 de infraestrutura, nenhuma e 2 se confirmam. A regra 2 corrige o universo e os tópicos frequentes, mas perde 65 acórdãos de reforma agrária, em sua maior parte mandados de segurança sobre títulos da dívida agrária e desapropriações em que "reforma agrária" só aparece no nome do INCRA, e continua errando beneficiários pelo verbo "assentar". Uma regra por termos não separa esses sentidos, e por isso nenhuma das duas substitui a leitura.

## 6. Limites

- O espelho resume o julgado. Um tópico tratado só no inteiro teor não aparece aqui, e a leitura julga o que o registro público mostra.
- Os 17 indeterminados podem conter casos de reforma agrária. Mesmo que todos fossem e todos tratassem de implantação, a infraestrutura não passaria de 20 acórdãos em 1.139.
- O resultado do julgamento (provido, desprovido, não conhecido) foi classificado por termos na regra 1 e não foi auditado, por isso não é relatado.
- O STJ recebe só a parte das causas que sobe por recurso. A ausência de litígio sobre implantação no STJ não prova a ausência de litígio sobre implantação nas instâncias de origem.

## 7. Como reproduzir

A partir da raiz do repositório, com a versão de dados `v0.4-dados` e os insumos de `data/processed/artigo_03/insumos/`.

```bash
J=scripts/analysis/artigo_03/judicializacao
A=data/processed/artigo_03/judicializacao/auditoria
I=data/processed/artigo_03/insumos

# Regras 1 e 2 sobre os mesmos registros
python3 $J/classifica_stj_regra2.py data/raw/stj_espelhos $A

# Lotes de leitura, com texto do tribunal, gravados fora do repositorio
python3 $J/lotes_auditoria_stj.py data/raw/stj_espelhos $A/stj_regras.jsonl PASTA_FORA_DO_REPOSITORIO 6

# Consolidacao dos veredictos, agregados, metricas das regras e ligacao a projeto
python3 $J/consolida_auditoria_stj.py $A/leitura $A/stj_veredictos_auditoria.jsonl
python3 $J/resume_auditoria_stj.py data/raw/stj_espelhos $A/stj_veredictos_auditoria.jsonl $A/stj_regras.jsonl $A
python3 $J/liga_projetos_stj.py data/raw/stj_espelhos $A/stj_classificados_auditados.jsonl $I/sipra_projetos.csv \
  $I/estados_por_projeto.json $A/stj_ligacao_auditada.json $A/stj_por_projeto_auditado.csv
```

Os lotes regenerados são idênticos byte a byte aos que foram lidos, e a consolidação, os agregados e a ligação saem idênticos aos versionados.
