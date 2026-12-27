# Artigo 3, tipologia, índice ou modelagem quantitativa de apoio à priorização

| Campo | Valor |
| --- | --- |
| Líder | Pedro Carvalho Brom |
| Equipe de apoio | Daniel Soares de Souza (elicitação de pesos, monitoramento e avaliação); Lucas Santos de Oliveira (multicritério e robustez); Rafael Venturini Trindade (dados territoriais e recorte) |
| Itens no quadro | A3-F0 a A3-F6 |
| Referências e fichamentos | Pasta `02_Artigos/Artigo_03_Tipologia_Indice_Modelagem/Referencias_e_Fichamentos/` no Drive da frente |
| Manuscrito | Projeto Overleaf do artigo, ligado ao repositório do manuscrito (submódulo em `manuscrito/`) |
| Status | Ver o quadro do GitHub Projects |

## Conteúdo da pasta

- O concept note do artigo, no modelo da coordenação, está na pasta do Artigo 3 no Drive da frente.
- `previsao_trabalho.md`: ficha de previsão de trabalho por fase.
- `protocolo_metodologico_A3-F2_v2.1.md`: protocolo metodológico vigente, de 03/11/2026, em três partes: conformidade entre lei, SIPRA e DOU, verificação dos itens do inciso V do art. 8º da IN 106/2021 com identificação parcial e custo de levantamento de campo pelo ganho de informação e pelo valor da informação amostral. A seção 16 registra o que mudou da versão 2.0.
- `protocolo_metodologico_A3-F2_v2.0.md` e `protocolo_metodologico_A3-F2_v1.0.md`: versões anteriores, mantidas como histórico.
- `regras_higienizacao_A3-F2_parte1.md`: regras de higienização coluna a coluna (portão 5) do SIPRA, dos perímetros, do CNEFE e do Censo, aprovadas em 04/11/2026, com nota sobre as bases compartilhadas com o Artigo 2.
- `regras_higienizacao_A3-F2_parte2.md`: regras de higienização coluna a coluna (portão 5) da BDGD, do SNV, do OpenStreetMap e do DOU, aprovadas em 04/11/2026, com nota sobre as vias usadas também pelo Artigo 2.
- `registros_hash.md`: SHA-256, com data, dos registros feitos antes de cada etapa da análise, para conferência posterior.
- `referencias.bib`: só entradas com DOI ou fonte conferida, gerado a partir das fichas da pasta de referências do artigo no Drive.
- `analise/`: registros metodológicos das análises do artigo, com os scripts em `scripts/analysis/artigo_03/` e as saídas em `data/processed/artigo_03/`. `judicializacao_regra_de_busca.md` fixa, antes da leitura, a regra de busca e os tópicos da judicialização, `judicializacao_auditoria.md` registra a leitura de todos os acórdãos que substituiu a classificação por termos, com as regras medidas contra ela, `causas_busca_completa.md` registra a busca causal completa, com cinco formas de ajuste, poder e sensibilidade, e a correção da UF pela geometria, e `causas_do_atraso_e_judicializacao.md` registra a judicialização, as hipóteses causais, a auditoria de sinal, as estimativas exploratórias e como reproduzir tudo. A subpasta `dou/` guarda os registros da busca de atos no Diário Oficial, da leitura pelo agente e pelos quatro leitores e da hipótese sobre atos publicados, com o README de como reproduzir.
- `manuscrito/`: submódulo com o texto do artigo no template de preprint.
