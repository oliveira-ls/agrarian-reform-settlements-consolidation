# Portão 2 do Artigo 3: ligação entre ato e projeto

Registro de 04/11/2026. A regra é a da seção 5 do protocolo 2.1: pelo código SIPRA quando o ato o traz e, na falta dele, pelo nome do projeto normalizado (sem acentos, caixa, pontuação e prefixo de modalidade) e pelo município. Um projeto com mais de um candidato fica como ambíguo e sai da contagem principal. O script é `ligacao.py`, aplicado aos 221 atos mantidos pela regra estreita (`regra_estreita.md`), aprovada e aplicada uma única vez em 04/11/2026.

## Leitura do texto

Na parte que decide do ato, cada menção a projeto é lida como código SIPRA (duas letras e sete dígitos, com espaço opcional, como "BA 0013000") ou como "Projeto de Assentamento", "P.A." ou "PA" seguido do nome. O nome termina antes de palavras como "localizado", "criado", "situado", "no município" ou "encontra-se". O município vem de "município de X" nos 400 caracteres seguintes, sem o complemento "Estado de ..." e, quando o ato cita dois municípios ("X e Y"), cada um é tentado. Os ajustes de leitura foram feitos sobre o texto dos atos, antes de qualquer codificação humana, e a precisão final é medida pela dupla codificação.

## Resultado

| Método | Menções |
| --- | --- |
| Código SIPRA | 57 |
| Nome e município, com um único candidato | 127 |
| Nome e município sem candidato no SIPRA | 46 |
| Nome sem município no texto | 13 |
| Ambíguo (mais de um candidato) | 1 |

São 179 dos 221 atos com ao menos uma ligação, e 173 projetos distintos ligados. Como sensibilidade, fora da contagem principal, 28 menções sem ligação têm nome único em toda a relação do SIPRA (coluna `cd_sipra_nome_unico`).

## Desvio: conferência empírica no lugar da dupla codificação

Decisão do coordenador do artigo em 04/11/2026, antes de qualquer codificação humana. A seção 5 do protocolo 2.1 prevê uma amostra de 100 ligações codificada por duas pessoas. Ela dá lugar à conferência de todas as 184 ligações contra o próprio SIPRA (`verifica_ligacao.py`), porque o ato costuma descrever o projeto com dados que o SIPRA também registra. A amostra de 100 e a planilha de dupla codificação (`dupla_codificacao.py`, semente 20261115) ficam como registro e não são usadas.

**O que se compara.** Nos 700 caracteres depois da menção ao projeto, o ato é lido para a data da portaria de criação, a área em hectares e a capacidade (unidades agrícolas, famílias, lotes ou parcelas). Nas ligações por código, também o município.

**Quais atributos servem.** As 57 ligações por código são a referência, porque o código é o identificador único do projeto, e o município do ato bate com o do SIPRA em 48 de 50 delas. Nelas, a área concorda em 33 de 56 (até 1%) e a capacidade em 31 de 56, e a data de criação concorda exatamente em 52 de 57. Área e capacidade mudam entre o ato, de 2002 a 2004, e o SIPRA de 2026, por remedição e revisão de capacidade, e não servem para conferir ligação. A data de criação é estável. Nas discordâncias de data das ligações por código, quatro de cinco têm duas das três partes iguais (dia e mês com ano trocado, por exemplo 1998 e 1988), o que é erro de digitação no ato ou no cadastro. Por isso a conferência usa a data com duas das três partes iguais, e a data exata fica como sensibilidade.

**Precisão das ligações por nome e município.** Com a data de duas partes iguais, a concordância é de 56 em 57 nas ligações por código e de 84 em 89 nas ligações por nome e município. Uma ligação errada só concorda na data por acaso. A chance de dois projetos quaisquer do mesmo estado terem duas das três partes da data de criação iguais, medida no próprio SIPRA com 20.000 pares por estado, é de 0,0264 em média (máxima de 0,0788, em Roraima). Com essa correção, a precisão estimada é (0,9438 − 0,0264)/(0,9825 − 0,0264) = 0,96. Sem a correção, 0,96, com intervalo de bootstrap de 95% de 0,90 a 1,00. Com a data exata, 0,92, de 0,82 a 1,00. As ligações por código entram com precisão tomada como 1, pelo argumento abaixo.

**Ligações suspeitas.** Seis ligações têm a data longe da do SIPRA. Em três delas a área concorda (ES0009000, MG0018000 e TO0038000), o que é compatível com ligação certa e data de outro ato no cadastro. As outras três (PE0241000, GO0158000 e GO0105000) ficam marcadas como suspeitas e são relatadas, sem entrar na contagem principal de H1 como ato confirmado.

## O que não se verifica empiricamente e por que se aceita

- **Ligações por código corretas.** O código SIPRA identifica um único projeto, e uma ligação errada exigiria um erro de digitação no ato que caísse exatamente em outro código existente. O município confirma 48 das 50 ligações por código com município no ato. Das duas discordâncias, TO0020000 é a mesma localidade com grafia diferente ("Chapada de Natividade" e "Chapada da Natividade"), e em MA0034000 o ato cita Senador La Rocque e o SIPRA, Buritirana. Não dá para saber a partir daqui se a diferença vem de desmembramento municipal, de projeto que atravessa os dois municípios ou de erro no ato, e a ligação é mantida porque código e data concordam.
- **Ligações sem data no ato.** São 38 ligações por nome e município, 23 com área ou capacidade e 15 sem nenhum atributo. Para elas vale a precisão estimada nas ligações com data, sob a premissa de que o ato trazer ou não a data depende da redação adotada pela Superintendência e pelo ano, e não de o programa ter ligado o projeto certo. A premissa se apoia em dois fatos do método: a ligação só existe quando há um único projeto com o mesmo nome normalizado no mesmo município, e o mesmo leitor de texto é aplicado aos atos com e sem data.
- **Menções não ligadas.** As 46 menções com nome sem par no SIPRA, as 13 sem município e a ambígua não entram na contagem e são perda de sensibilidade, medida contra o conjunto de referência da leitura humana. Não se tenta recuperá-las depois de ver a leitura.
- **Concordância entre codificadores.** Sem codificação humana, essa medida deixa de existir. O papel dela, mostrar que a tarefa é clara, passa à calibração pelas ligações por código, que é medida.

## Desvio de 27/11/2026: investigação exaustiva dos atos sem ligação

Registro de 27/11/2026, 08h34, antes de gerar qualquer candidato de ligação. Decisão do coordenador do artigo, que substitui, para estes atos, a frase de 04/11 de que as menções não ligadas não se tentam recuperar depois de ver a leitura.

**O que se investiga.** Os 44 atos que o conjunto de referência marca como decisão sobre a consolidação de projeto nomeado, que a regra estreita mantém e que a regra de ligação deixou sem projeto: 34 com nome sem par no SIPRA, 8 com nome sem município no texto e 2 ligados só a projetos marcados como suspeitos. Os 26 atos de referência que a regra estreita não mantém ficam fora, porque a perda deles é da busca, e não da ligação.

**Como se investiga.** Cada ato é lido por inteiro. Para cada projeto citado, os candidatos do SIPRA saem de três vias, todas registradas: nome normalizado com variante de grafia ou sem complemento de fase, gleba ou lote; município do texto, com grafia variante, município vizinho ou desmembrado; e data da portaria de criação citada no ato, com duas das três partes iguais, como na conferência de 04/11. Uma ligação é aceita quando há um único candidato que casa pelo nome e por ao menos uma das outras duas vias, e cada aceite traz o motivo. Caso com dois candidatos ou sem atributo que desempate fica como não ligado.

**Como se relata.** A recuperação registrada (0,72) continua sendo o resultado do portão 2, e a hipótese sobre atos publicados continua relatada como descrição por ela. A recuperação com as ligações da investigação é relatada ao lado, identificada como resultado deste desvio, com o mesmo intervalo de Wilson. A contagem de projetos com ato e o teto da classe vencida depois de 01/06/2017 são refeitos com as ligações novas e relatados também ao lado. A conferência humana dos aceites sai em planilha com colunas de veredicto.
