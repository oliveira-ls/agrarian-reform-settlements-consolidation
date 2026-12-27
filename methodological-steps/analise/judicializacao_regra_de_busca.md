# Judicialização da reforma agrária: regra de busca e tópicos fixados antes da leitura (05/11/2026)

Esta regra foi fixada antes de baixar e de ler qualquer ementa. Ela vale para a análise exploratória de por que projetos de assentamento não cumprem no prazo o que a norma prevê, a partir das decisões judiciais publicadas. O registro do que foi feito com ela, e dos resultados, está em [causas_do_atraso_e_judicializacao.md](causas_do_atraso_e_judicializacao.md). Em 06/11/2026 a classificação por esta regra foi substituída pela leitura de todos os acórdãos, desvio declarado em [judicializacao_auditoria.md](judicializacao_auditoria.md), e esta regra passou a ser medida contra a leitura.

## Fontes

1. **Panorama quantitativo.** Metadados da API pública do DataJud (CNJ) nos seis Tribunais Regionais Federais e no STJ, com os assuntos 11873 (Política fundiária e da reforma agrária) e 10124 (Desapropriação por Interesse Social para Reforma Agrária). Os metadados não trazem partes, texto nem ligação com o projeto. O município da vara é um código interno do tribunal, e não o código IBGE.
2. **Texto.** Espelhos de acórdãos do STJ publicados no portal de dados abertos do tribunal (licença CC BY), da Primeira Turma, da Segunda Turma e da Primeira Seção, com a base histórica e os arquivos mensais até setembro de 2026. O espelho traz ementa, resultado, informações complementares do inteiro teor, termos do tesauro e legislação citada, sem campo de partes.

## Universo de acórdãos

Um acórdão entra quando a ementa, as informações complementares, os termos auxiliares ou a legislação citada contêm, sem diferenciar maiúsculas nem acentos, ao menos um destes termos:

- "assentamento", no sentido de projeto de reforma agrária. Ficam fora os acórdãos em que o termo só aparece como assentamento contábil, de registro ou de pessoal, identificados pela ausência de "reforma agrária", "INCRA", "rural", "lote" e "parcela" no mesmo acórdão
- "reforma agrária"
- citação da Lei 8.629/1993 ou da Lei Complementar 76/1993

## Tópicos

Os tópicos foram fixados antes da leitura, e um acórdão pode ter mais de um. A classificação é por termos, sem diferenciar maiúsculas nem acentos, buscados na ementa e nas informações complementares.

| Tópico | Termos |
| --- | --- |
| Obtenção da terra | desapropriação, indenização, justo preço, título da dívida agrária, TDA, juros compensatórios, vistoria, produtividade, imóvel produtivo |
| Posse e conflito | esbulho, turbação, reintegração de posse, invasão, ocupação, conflito fundiário |
| Seleção e beneficiários | seleção de beneficiários, beneficiário, cadastro, exclusão, ocupante irregular, lote, parcela, titular |
| Titulação e registro | título de domínio, concessão de direito real de uso, contrato de concessão de uso, georreferenciamento, matrícula, registro |
| Crédito e fomento | crédito de instalação, PRONAF, fomento, financiamento |
| Infraestrutura | infraestrutura, estrada, acesso, energia elétrica, eletrificação, luz para todos, água, poço, abastecimento, saneamento, habitação |
| Consolidação e emancipação | consolidação, consolidado, emancipação, emancipado, 15 anos, quinze anos |
| Ambiental | licenciamento ambiental, área de preservação permanente, reserva legal, desmatamento |

## Conferência e limites

- **Conferência humana.** Uma amostra de 60 acórdãos classificados, com ao menos 5 por tópico quando houver, sorteada com semente fixa, é conferida por leitura humana numa planilha com colunas de veredicto. A precisão por tópico é relatada.
- **Ligação a projeto.** É tentada pelo nome do projeto na relação do SIPRA e pela UF no texto, com nome ambíguo descartado. É relatada à parte e não entra nos tópicos.
- **Dado de pessoa.** O espelho não tem campo de partes, e o único campo de nome é o do ministro relator, em ato oficial. Ainda assim, só saem contagens agregadas por tópico, por ano, por resultado e por projeto. Nenhum texto de acórdão é copiado para documento ou resultado.
- **Alcance.** O STJ recebe só parte das causas, e o espelho resume as teses. A ausência de registro não prova a ausência de conflito, e os resultados são exploratórios.
- **Causalidade.** Nenhuma relação causal é afirmada a partir desta contagem. Qualquer hipótese causal passa antes por um grafo explícito e pelas refutações descritas no registro das causas do atraso.
