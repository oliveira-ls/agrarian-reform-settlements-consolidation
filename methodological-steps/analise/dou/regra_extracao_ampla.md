# Portão 2 do Artigo 3: regra da extração ampla do DOU

Registro feito em 04/11/2026, antes da varredura, junto com o script `extrai_dou_amplo.py`, cujos sha256 estão em `MANIFESTO.sha256` nesta pasta.

## Por que há uma extração ampla

O protocolo 2.1 prevê um conjunto de referência de atos localizados por busca no índice do DOU e em fontes abertas, para medir a sensibilidade da varredura do XML. A busca no índice, com 13 frases por ano de 2018 a 2026 (`busca_indice.py`, resultados em `indice_hits.jsonl`, 982 resultados únicos), encontrou só dois atos de consolidação, a Resolução CDR SR(27) nº 176/2018 e a Resolução CDR SR(30) nº 548/2020, e as duas desfazem consolidações de 2001, anteriores ao XML. Os demais resultados trazem "consolidação" só no nome de unidades do INCRA. Um conjunto de referência independente do XML não chega, portanto, ao tamanho previsto.

O conjunto de referência passa a ser formado em duas etapas. Primeiro, esta extração ampla, desenhada para não perder ato. Depois, a leitura humana, em planilha, de todos os atos da extração ampla que mencionam consolidação fora do nome de unidade, ou de uma amostra aleatória deles se passarem de 300, com semente 20261104. Os atos confirmados pela leitura formam o conjunto de referência, e os dois atos do índice entram como âncoras independentes. A sensibilidade da regra estreita, registrada à parte antes de ser aplicada, é a fração do conjunto de referência que ela recupera e liga ao projeto certo.

## Regra

Cada artigo XML da Seção 1, de 01/2002 ao último mês disponível, tem o texto normalizado: HTML retirado, hifenização de fim de linha desfeita, caixa baixa e acentos retirados. O artigo é mantido se cumprir uma das regras.

- **R1.** O texto contém "consolid" e "assentamento", e o ato é do INCRA, ou seja, o órgão (`artCategory`) ou o texto menciona "colonização e reforma agrária" ou a palavra "incra".
- **R2.** O texto cita a Instrução Normativa nº 106, de 18 de outubro de 2021, para a conferência de vigência do portão 1.

Cada ato mantido recebe a marca `consolid_fora_unidade`, verdadeira quando "consolid" aparece depois de retirados os nomes de unidades ("desenvolvimento e consolidação", "infraestrutura e consolidação", "divisão de consolidação" e semelhantes).

## Saídas e limites

A saída fica em `dados/processados/dou_s01_amplo/`, fora do git: um Parquet com os atos mantidos e um JSON com as contagens por arquivo (XML lidos, mantidos e falhas de leitura), para a auditoria por ano. Nenhum ato é ligado a projeto e nenhuma contagem por projeto é feita nesta etapa. Os atos do DOU podem trazer nomes de pessoas, então nenhum recorte sai da pasta de dados sem a varredura de dado pessoal. A Seção 1 de março a julho de 2015 não existe na coleção aberta, e os atos anteriores a 2002 estão fora do XML.
