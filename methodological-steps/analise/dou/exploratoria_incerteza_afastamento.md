# Análise exploratória da incerteza que o afastamento não publicado gera, antes do cálculo

Registro de 28/11/2026, feito antes de qualquer cálculo das medidas abaixo. A análise é exploratória e não testa hipótese registrada. Ela responde a uma pergunta que a contagem dos projetos sem ato deixa aberta: se a consolidação por prazo opera por força da norma, salvo afastamento, quanto do estado legal dos projetos vencidos o dado público permite ler.

## Pergunta

Sob a IN 106/2021, o projeto que passa do prazo de quinze anos é consolidado por portaria publicada, e o afastamento da consolidação pode ser decidido sem publicação no Diário Oficial. Se o afastamento for raro, a data de criação lê o estado legal de quase todos os projetos e a falta de ato é só falta de registro. Se nada no dado público mostrar quais projetos foram afastados, a fração afastada não é identificada, e o estado legal de cada projeto vencido fica indeterminado entre consolidado e mantido no programa.

## Medidas

1. Afastamentos e reversões publicados por período. Contagem dos atos da regra estreita com efeito de revogação ou anulação de consolidação, e dos projetos a que se ligam, por período de publicação (2002 a 2004, 2005 a 31/05/2017, 01/06/2017 a 03/11/2021, depois de 03/11/2021). As auditorias cegas de falsos negativos já registradas entram como limite do que a regra estreita pode ter perdido depois de 2004.
2. O que o cadastro registra. Distribuição da fase do cadastro (lista pública de 06/03/2026) dos projetos vencidos sem ato ligado, por classe de regime, com a fração na fase 07 e intervalo de Wilson de 95%.
3. Robustez da contagem fora do universo com perímetro. As mesmas classes, sem a exigência de perímetro e de dez domicílios, sobre todos os projetos da lista de 06/03/2026 nas modalidades federais do universo (PA, PAE, PDS, PCA, PIC, PAC, PAQ, PAD, PAR, PAF, PC e PDAS), com forma de obtenção diferente de reconhecimento.
4. Sensibilidade à defasagem entre criação e implantação. As classes recalculadas com o prazo contado da data de criação mais 15 anos mais k anos, para k de 1 a 3.

Os vínculos entre ato e projeto são os da leitura do desvio (veredictos de 27/11/2026), os mesmos de `classes_sem_ato.py`.

## Leitura fixada antes do cálculo

- Se nenhum afastamento ou reversão for publicado depois de 03/11/2021, a fração afastada entre os projetos vencidos nesse regime não é identificada pelo dado público, e o texto passa a declarar o estado legal desses projetos como indeterminado, com limites de zero a todos os projetos da classe.
- Se a fração na fase 07 dos projetos vencidos sem ato depois de 03/11/2021 ficar abaixo de metade, o cadastro não registra a consolidação que a norma implica para a maioria deles, e a invisibilidade passa a ter uma medida própria: a parcela de projetos cujo estado legal nenhum registro público lê. Acima de metade, o cadastro supre em parte a falta de ato, e o texto diz isso.
- A robustez e a sensibilidade mudam a conclusão só se a classe posterior a 03/11/2021 cair abaixo de 500 projetos em alguma delas, caso em que a manchete passa a dar o intervalo.

## Saída

Script `scripts/analysis/artigo_03/dou/incerteza_afastamento.py`, resultado em `data/processed/artigo_03/dou/demonstracao/incerteza_afastamento.json`.

## Complemento da medida 1, acrescentado depois do cálculo

A regra estreita não guarda todos os atos que desfazem consolidação, porque parte deles não traz, no mesmo artigo da parte dispositiva, os três elementos que ela exige. A medida 1 passa a trazer também a contagem sobre a leitura integral da extração ampla pelo modelo (`censo_qwen.jsonl`), atos marcados como decisão com efeito de revogação ou anulação, por período. A contagem da regra estreita continua reportada como registrada. A leitura fixada acima vale para as duas contagens, e o critério é o efeito do ato sobre a consolidação por prazo: um ato que desfaz consolidação feita por ato antes de 2017 não é afastamento da consolidação por prazo.
