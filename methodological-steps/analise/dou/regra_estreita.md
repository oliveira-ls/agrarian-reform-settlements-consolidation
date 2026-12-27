# Portão 2 do Artigo 3: regra estreita de busca no DOU

Proposta de 04/11/2026, registrada antes de qualquer resposta da leitura humana e antes de ser aplicada aos candidatos da extração ampla. O script é `regra_estreita.py`, e o sha256 dos dois arquivos entra em `MANIFESTO.sha256` no momento da aprovação.

## Para que serve

A extração ampla (`regra_extracao_ampla.md`) foi desenhada para não perder ato e traz 1.633 candidatos, a maior parte ruído. A regra estreita é a que o artigo usa para contar os projetos com ato de consolidação publicado (H1). A sensibilidade dela é a fração do conjunto de referência, formado pelos atos confirmados na leitura humana, que ela recupera e liga ao projeto certo. O portão passa com sensibilidade de ao menos 0,8 (protocolo 2.1, seção 11).

## De onde vem cada termo

A regra deriva da leitura jurídica fixada no portão 1 e dos dois atos âncora localizados no índice do DOU, independentes do XML. Ela não foi ajustada sobre os candidatos da extração ampla nem sobre a leitura humana, que ainda não tem resposta. O autor da regra conhece as contagens agregadas do censo feito pelo modelo local (248 respostas Sim) e os 50 atos do piloto, e isso fica declarado. Os testes foram feitos só com as normas (IN 99/2019, IN 106/2021, IN 145/2024, IN 149/2025), com os dois atos âncora e com frases construídas.

| Termo da regra | Origem |
| --- | --- |
| "declarar consolidado" | IN 106/2021, art. 2º: "Consolidação é o ato que declara [...]" |
| "considerar consolidado" | Lei 8.629/1993, art. 17, § 6º: "considera-se consolidado o projeto de assentamento [...]" |
| "aprovar a consolidação" | IN 106/2021, art. 13: "Aprovada a consolidação pelo CDR [...]" |
| "portaria de consolidação" | IN 106/2021, art. 7º, § 3º, e art. 13 |
| "consolidar", "consolida-se" | IN 99/2019, art. 89, § 2º: "deverão ser consolidados no SIPRA" |
| "fica consolidado" | Fórmula usual de ato dispositivo, sem trecho literal nas normas. Declarada como suposição |
| "afastar" | IN 106/2021, art. 7º, § 5º: "poderá afastar a consolidação" |
| "anular" | Resolução CDR SR(30) nº 548/2020, art. 1º: "Anular o ato administrativo [...] que declarou consolidado o Projeto de Assentamento Novo Horizonte" |
| "revogar", "tornar sem efeito" | Resolução CDR SR(27) nº 176/2018, art. 1º: "proposta de revogação da Resolução [...] declarando consolidado o Projeto de Assentamento Palmeiras". "Tornar sem efeito" é fórmula usual de revogação, declarada como suposição |
| Parte que decide | O ato dispõe depois de "resolve", "decide" ou "determina", o que o modelo de portaria e de resolução dos Anexos VI e VIII da IN 106/2021 segue |

## Regra

O texto do ato é normalizado (caixa baixa e sem acento, com uma letra de saída por letra de entrada, para que as posições casem com o original). O ato é mantido quando cumpre as quatro condições.

- **E1, órgão e menção.** O ato é do INCRA e menciona "consolid" fora do nome de unidade (marcas `r1` e `consolid_fora_unidade` da extração ampla).
- **E2, parte que decide.** A busca começa depois da primeira ocorrência de "resolve", "resolvem", "decide", "decidem" ou "determina". Sem essas palavras, o texto inteiro.
- **E3, efeito.** Em torno de uma ocorrência de "consolid" fora do nome de unidade, numa janela de 250 caracteres antes e 150 depois, limitada ao artigo (Art. n) ou ao anexo que contém a ocorrência, aparece um verbo de efeito da tabela acima. O efeito é a primeira classe encontrada na ordem anulação, revogação, afastamento, consolidação, porque o ato que desfaz uma consolidação também cita a consolidação desfeita.
- **E4, projeto nomeado.** A mesma janela traz um código SIPRA (duas letras e sete dígitos) ou "Projeto de Assentamento", "P.A." ou "PA", seguido de nome próprio que não seja palavra genérica (como "Federal", "Rural", "Processo" ou "Relatório"), com "denominado" admitido entre os dois.

## Como é medida e o que fica fora

A regra é aplicada aos 1.633 candidatos uma única vez, depois da aprovação, e a saída guarda, para cada ato, o resultado, o efeito e a janela que decidiu. A sensibilidade e a precisão são calculadas contra a leitura humana, com os pesos da amostra estratificada. O ato que nomeia o projeto fora da janela (por exemplo, numa lista anexa) não é recuperado pela regra, e isso aparece como perda de sensibilidade, não como ajuste. Nenhum termo é acrescentado depois de ver a leitura humana. Se a sensibilidade ficar abaixo de 0,8, H1 não é testada, como manda o protocolo.
