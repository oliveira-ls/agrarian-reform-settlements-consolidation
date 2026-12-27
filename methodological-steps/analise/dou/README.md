# Artigo 3: atos do Diário Oficial (portão 2 e hipótese sobre atos publicados)

Esta pasta guarda os registros da busca de atos de consolidação no Diário Oficial da União (DOU), da leitura desses atos por um agente local e por quatro leitores e do cálculo da hipótese sobre atos publicados (H1 do protocolo 2.1). Os scripts estão em `scripts/analysis/artigo_03/dou/`, as leituras gravadas e os resultados em `data/processed/artigo_03/dou/`, e a cadeia que reconstrói tudo é a seção 5 de `scripts/analysis/artigo_03/cadeia_resultados.sh`.

## O problema, em uma frase

O artigo quer saber se os projetos que passaram do prazo legal de consolidação têm o ato de consolidação publicado. Para isso, todos os textos da Seção 1 do DOU de 2002 a 2026, mais de 2,1 milhões, foram varridos, e os atos candidatos foram lidos para decidir quais consolidam, afastam, anulam ou revogam a consolidação de um projeto nomeado e a que projeto do SIPRA cada um se liga.

## Registros, na ordem em que foram feitos

Todos são de 04/11/2026, antes da etapa que cada um governa. Os textos estão nesta pasta, sem alteração, e o SHA-256 de cada um está em `registros_hash.md` do artigo.

| Registro | O que fixa | Antes de |
| --- | --- | --- |
| `regra_extracao_ampla.md` | A extração ampla do XML do DOU, feita para não perder ato (regras R1 e R2) | A varredura |
| `auditoria_extracao_ampla.md` | A integridade da varredura (2.105.173 XML, nenhuma falha) e a composição dos 1.633 candidatos | A leitura |
| `desvio_amostra_estratificada.md` | A amostra estratificada de 300 atos para leitura humana, com semente | O sorteio |
| `desvio_leitura_agente.md` | A leitura de todos os candidatos por um agente local, com âncora literal, a auditoria humana, o instrumento único de leitura e os quatro leitores | O piloto e qualquer resposta humana |
| `regra_estreita.md` | A regra estreita de busca, cuja recuperação o portão 2 mede | Qualquer resposta humana e a aplicação da regra |
| `ligacao.md` | A ligação entre ato e projeto pelo código SIPRA ou por nome e município, e a conferência empírica das ligações | A contagem de H1 |
| `ligacao.md`, seção do desvio de 27/11/2026 | A investigação exaustiva dos 44 atos de referência que a regra estreita mantém e que a ligação deixou sem projeto, com o critério de aceite e a forma de relatar ao lado do resultado registrado | A geração de qualquer candidato |

O fechamento do portão 2, em 23/11/2026, está na seção 16 do protocolo 2.1: o conjunto de referência é o censo do agente com a resposta humana no lugar da do agente em todo ato lido por pessoas.

O desvio de 27/11/2026 está registrado na própria `ligacao.md`, às 08h34, antes de gerar qualquer candidato. Cada um dos 44 atos foi lido por inteiro e conferido contra o SIPRA pela data da portaria de criação, área, capacidade e município que o ato traz. O resultado está em `data/processed/artigo_03/dou/investigacao/`: os veredictos com o motivo de cada um (41 ligados e 3 não ligados), os candidatos da triagem (`investigacao_ligacao.json`, de `investiga_ligacao.py`) e a recuperação e a H1 com as ligações da leitura (`recuperacao_desvio.json`, de `recuperacao_desvio.py`). A recuperação registrada continua 0,717 (0,657 a 0,769). Com a leitura ela vai a 0,883 (0,837 a 0,917), e a H1 passa a ser testada pelo desvio, com nenhum ato de consolidação entre os 2.656 projetos vencidos depois de 01/06/2017. Os dois projetos marcados como suspeitos em 04/11 se ligam pela leitura, com área medida a menos de 0,1% do cadastro e mesma capacidade e município. A planilha de conferência e a tabela de candidatos trazem trechos dos atos e ficam no diretório temporário da cadeia.

## Demonstração da saída invisível (27 e 28/11/2026)

Depois do portão 2, a ausência de atos de consolidação foi posta à prova por quatro caminhos, cada um registrado nesta pasta antes do cálculo que governa. Os scripts estão em `scripts/analysis/artigo_03/dou/`, os resultados em `data/processed/artigo_03/dou/demonstracao/` e `data/processed/artigo_03/dou/auditorias/`, e a cadeia que os refaz é a seção 6 de `cadeia_resultados.sh`.

| Registro | O que fixa | Resultado |
| --- | --- | --- |
| `desvio_vocabulario_emancipacao.md` | A varredura dos mesmos 2.105.173 artigos da Seção 1 por atos do INCRA que mencionam emancipação e assentamento | 135 atos, nenhum decide a emancipação ou a consolidação de projeto nomeado depois de 2004 (`dou_s01_emancipacao_contagens.json`) |
| `auditoria_falso_negativo.md` | Duas auditorias cegas de 60 atos cada, entre os 615 atos posteriores a 2004 que só o modelo leu e não marcou como decisão, a segunda estratificada por órgão e período | Nenhum decide consolidação ou emancipação de projeto nomeado, limite de 13 falsos negativos (2,1%) entre os 615, calculado por `limite_falso_negativo.py` em `limite_falso_negativo.json`, sobre a população gravada por `populacao_falso_negativo.py` |
| `auditoria_falso_positivo.md` | Auditoria cega de 40 dos 203 atos que o modelo marcou como decisão e nenhuma pessoa leu | Taxa de falsa descoberta de 0,05 (0,006 a 0,169) na leitura principal e 0,10 (0,028 a 0,237) na estrita, sem mudar nenhuma conclusão (`recuperacao_com_auditoria_fp.json`) |
| `exploratoria_mecanismo_visibilidade.md` | A comparação da fase 07 do cadastro entre projetos com e sem ato, na classe vencida até 01/06/2017 | 86 de 182 com ato na fase 07, contra 424 de 3.847 sem ato (`mecanismo_visibilidade.json`) |
| `exploratoria_desfecho_material.md` | A comparação da falta de infraestrutura entre projetos com e sem ato, na mesma classe, com ajuste e refutações | 20 de 182 com ato sem ao menos um item, contra 475 de 3.847 sem ato, diferença ajustada de -0,032 (-0,080 a 0,017) (`desfecho_material.json`) |
| `exploratoria_incerteza_afastamento.md` | Quanto do estado legal dos projetos vencidos o dado público lê, quando o afastamento da consolidação não precisa ser publicado, com a robustez fora do universo com perímetro e a defasagem entre criação e implantação | Dos 1.104 projetos vencidos depois de 03/11/2021 sem ato, 2 na fase 07 (0,18%, de 0,05% a 0,66%) e nenhum afastamento de consolidação por prazo publicado; na lista federal sem perímetro, 1.248 projetos e 127.958 famílias; com defasagem de 1 a 3 anos, de 1.528 a 1.845 projetos (`incerteza_afastamento.json`) |

A contagem dos projetos vencidos sem ato está em `familias_sem_ato.json` (6.503 projetos e 739.593 famílias pela leitura do desvio) e, separada pelo regime de publicação em vigor quando o prazo venceu, em `classes_sem_ato.json`: 3.847 até 01/06/2017, 1.552 entre 01/06/2017 e 03/11/2021 e 1.104 depois de 03/11/2021, já sob a IN 106/2021, que exige portaria publicada. `consequencia_saida.json` cruza esses projetos com os estados dos itens. A matriz de confusão do modelo contra a resposta humana está em `leitura/conferencia/matriz_confusao.json`: concordância em 210 de 213 atos fora do piloto, sem nenhum ato marcado como decisão por leitor que o modelo tenha deixado de marcar. Na mesma data, `concordancia_krippendorff.py` passou a excluir do piloto também os atos lidos à parte, o que leva os atos de leitor único de 166 a 165, com alfa de 0,944 (0,874 a 1,000).

As chaves das auditorias em `auditorias/` vêm sem a coluna com o trecho do ato, que a cadeia reconstrói no diretório temporário a partir da coleção pública.

## Como reproduzir

1. Baixar a coleção aberta da Seção 1 do DOU com `bash scripts/import/baixar_dou.sh`, que lê `data/raw/MANIFESTO_DOU.tsv` (298 arquivos, cerca de 25,4 GB) e confere tamanho e SHA-256 de cada arquivo.
2. Rodar `cadeia_medidas.sh` e depois `cadeia_resultados.sh`, com o mesmo diretório temporário, como descrevem os cabeçalhos dos dois scripts. A seção 5 da segunda cadeia faz a extração ampla, a regra estreita, a ligação, a conferência das ligações, a conferência da leitura humana, a concordância e H1.

A extração grava os atos na ordem em que os processos paralelos terminam, e a posição da linha é a chave que liga o censo do agente, as chaves da leitura humana e H1. Por isso a cadeia reordena a extração refeita pela ordem gravada em `ordem_extracao.csv` (`ordena_extracao.py`), pelo par arquivo e XML, que é único, e para se o conjunto de atos não for o mesmo. A extração completa refeita em 26/11/2026 a partir dos 298 arquivos leu os mesmos 2.105.173 XML e manteve os mesmos 2.260 atos, com as mesmas contagens por arquivo, em outra ordem, e a reordenação devolve o arquivo de 04/11/2026 linha a linha.

## O que é insumo gravado e não se refaz na cadeia

- **Censo do agente** (`agente/censo_qwen.jsonl`, com o piloto em `agente/piloto_qwen.jsonl`). Refazer exige o modelo local descrito em `desvio_leitura_agente.md` e `leitura_agente.py`, e o censo gravado é o que o artigo usa.
- **Leitura humana** (`leitura/respostas_leitura_humana_2026-11-23.xlsx`), com uma aba por leitor, e as chaves que ligam cada ato lido à linha da extração (`leitura/chave_*.csv`).
- **Busca no índice do DOU** (`busca_indice/indice_hits.jsonl`, de `busca_indice.py`), registro da busca anterior à varredura do XML, citada como âncora em `auditoria_extracao_ampla.md`.

## Dado pessoal

Parte dos atos traz listas de pessoas com CPF. O texto dos atos, que se reconstrói a partir da coleção pública, não entra no repositório: a extração, a regra estreita e as ligações ficam no diretório temporário da cadeia. Nas leituras gravadas, CPF, RG, Siape e matrícula estão mascarados com a mesma máscara da planilha de leitura (`mascara` de `sorteia_leitura.py`), e a coluna com o texto do ato foi esvaziada na planilha de respostas. Os quatro leitores aparecem por código (Leitor 1 a Leitor 4) nas abas da planilha de respostas, nas chaves da leitura, nas conferências e em `conferencia_leitura.py`. Nenhum número muda com isso. A cadeia, rodada sobre essas leituras e sobre a extração em ordem embaralhada, reproduz H1, a lista de atos ligados, a conferência e a concordância da leitura e as tabelas da regra estreita e das ligações, iguais às do artigo.

## Notas sobre os registros

- Os registros citam caminhos da pasta de trabalho do coordenador do artigo: `dados/processados/dou_s01_amplo/` corresponde a `data/processed/artigo_03/dou/` (e, para o que tem texto de ato, ao diretório temporário da cadeia), "nesta pasta" corresponde às três pastas acima, e o commit `849a700` é o do registro da extração no repositório de trabalho, cujo SHA-256 está em `MANIFESTO.sha256`.
- `MANIFESTO.sha256` traz o SHA-256 de 16 arquivos no momento do registro. Doze conferem com os arquivos publicados. `desvio_leitura_agente.md`, `extras_humanos.py` e `planilha_unica.py` foram alterados no mesmo dia, às 15h13, pela decisão datada no próprio desvio como anterior a qualquer resposta humana (chave única dos atos e texto integral na planilha). Em `forms_leitura.py`, a pasta das credenciais do Google Forms passou a vir da variável `GOOGLE_FORMS_DIR`, no lugar de um caminho local, sem outra mudança. O desvio entra em `registros_hash.md` com o SHA-256 da versão publicada.
- A conferência das ligações por nome e município (`ligacao.md`, seção do desvio) passou a script em `precisao_ligacao.py`, que grava `leitura/conferencia/precisao_ligacao.json`. A chance de dois projetos do mesmo estado terem duas das três partes da data de criação iguais sai 0,0261 com a semente fixada no script, contra 0,0264 do registro, pela diferença do sorteio dos 20.000 pares por estado. A precisão fica em 0,96, com intervalo de bootstrap de 0,90 a 1,00, e em 0,92 com a data exata, como no registro.
- `dupla_codificacao.py` e `regra_estreita_planilha.py` ficam como registro do que foi substituído ou usado só para aprovação: a dupla codificação deu lugar à conferência empírica (`ligacao.md`), e a planilha da regra estreita serviu à aprovação da regra antes da aplicação.
