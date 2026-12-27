# Conferência dos números do Artigo 3

Cada número do manuscrito do Artigo 3 está ligado aqui à saída versionada que o produz, para que a curadoria confira o texto inteiro com um comando. As linhas citadas no mapa se referem ao `main.tex` do Overleaf na versão de 18/12/2026, que traz o ORCID de Rafael Venturini Trindade, o acesso por rio nos projetos agroextrativistas e florestais e a regra de sigilo do Censo com a nota metodológica do IBGE.

## Como conferir

Na raiz do repositório:

```bash
C=articles/artigo_03_tipologia_indice_modelagem/curadoria
python3 $C/confere_numeros.py $C/mapa_numeros_a3.csv $C/vinculo_a3.csv . relatorio.csv
```

O comando imprime a contagem por resultado e grava em `relatorio.csv` uma linha por número, com o valor impresso, o valor obtido da saída, o arquivo e a chave lida. Na versão de 18/12/2026 o resultado é 810 acertos, nenhum erro, nenhum caso ambíguo e nenhuma lacuna.

## O que cada resultado significa

| Resultado | Significado |
| --- | --- |
| acerto | o valor da saída, arredondado às casas impressas, é o número do texto |
| erro | o valor da saída difere do número do texto. Um dos dois precisa ser corrigido |
| ambiguo | o valor gravado na saída, já arredondado, cai no meio do passo de arredondamento do texto, sem valor exato registrado. Quando o número está em `valores_exatos.csv`, o conferidor julga pelo valor exato e o caso sai como acerto ou erro |
| falha_leitura | a chave ligada não foi encontrada na saída, em geral porque o arquivo ou o campo mudou de nome |
| lacuna | número calculado ainda sem saída ligada |
| citado | número da literatura, conferido na obra citada |
| parametro | constante do protocolo ou do código, como o mínimo de 10 domicílios |
| documental | código ou número de documento, como as fases do dicionário de dados do SIPRA |
| norma | número de lei, artigo ou parágrafo |
| formula | constante dentro de fórmula |

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `mapa_numeros_a3.csv` | todo número do manuscrito, com linha, seção, classe e contexto |
| `vinculo_a3.csv` | para cada número calculado, o arquivo de saída, a chave lida e a transformação (a sintaxe está no cabeçalho de `confere_numeros.py`) |
| `extenso_a3.csv` | números escritos por extenso no texto, como "three" e "nine" |
| `valores_exatos.csv` | valor sem arredondamento dos casos ambíguos, com o script que o produziu |
| `numeros_a3.csv` | extração bruta do manuscrito usada para manter o mapa em dia |
| `confere_numeros.py` | o conferidor |
| `extrai_numeros.py` e `remapeia_ids.py` | atualização do mapa depois de mudança no texto |
| `sem_arredondar.py` | roda um script da cadeia sem o arredondamento final, para obter o valor exato de um caso ambíguo. Desativa o arredondamento de 4 casas ou mais, e a opção `--casas N` muda esse limite |

A mesma tabela, com o resultado da conferência de 14/12/2026 e duas colunas vazias para o veredicto e a observação da curadoria, está na pasta do Artigo 3 no Drive da frente, como planilha "Mapa dos números do Artigo 3 para a curadoria (14-12-2026)".

O conferidor procura `extenso_a3.csv` e `valores_exatos.csv` na mesma pasta do mapa, então os nomes dos arquivos não devem mudar.

## Quando o texto mudar

Baixe o `main.tex` atual do Overleaf e rode, na raiz do repositório:

```bash
python3 $C/extrai_numeros.py A3 main.tex novo.csv
python3 $C/remapeia_ids.py $C/numeros_a3.csv novo.csv $C/mapa_numeros_a3.csv $C/vinculo_a3.csv
mv novo.csv $C/numeros_a3.csv
```

O remapeamento mantém o vínculo de todo número que ficou no lugar e lista os números novos e os que saíram do texto. Número novo calculado ganha uma linha em `vinculo_a3.csv`. Número cujo valor mudou perde o vínculo e volta a ser ligado à saída correspondente. O remapeamento não muda os ids de `valores_exatos.csv`, que precisam ser trocados pelos ids novos dos mesmos números antes de rodar o conferidor. Depois disso, o conferidor roda de novo como acima.

## Reprodução das saídas

As saídas lidas pelo conferidor são refeitas a partir dos dados públicos pelas duas cadeias em `scripts/analysis/artigo_03/`, primeiro `cadeia_medidas.sh` e depois `cadeia_resultados.sh`, com as versões de pacote em `requirements.txt` e `requirements_causal.txt` da mesma pasta. O cabeçalho de cada cadeia traz o uso, os dados de entrada e os limites de memória e de núcleos.
