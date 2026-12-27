#!/usr/bin/env bash
# Article 3, second part of the analysis chain (protocol 2.1, gates 3, 6 and 7 and sections 7 to 13): the states per
# project, the confirmatory tests on the registered split, the dependence between items, the cost of knowing (section 9),
# the sensitivities and ablations (section 12), the checks of the bounded vacancy, the independent check of the code
# (gate 7), the simulation and viability study (section 13) and the published acts of the Official Gazette (gate 2
# and H1). Run from the repository root after cadeia_medidas.sh,
# with the same TMP_DIR (road layer, perimeters of the universe and the CNEFE database of the measures) and the public
# data of releases v0.1-dados to v0.3-dados in data/raw. OUT_DIR defaults to data/processed/artigo_03, where the
# outputs of the measures chain are read and the results are written under resultados/.
# The tests of gate 6 read the record fixed on the exploratory part (portao6/registro_portao6.json, SHA-256 registered
# on 05/11/2026 in articles/artigo_03_tipologia_indice_modelagem/registros_hash.md), never a refit. Every random step
# has a fixed seed in its script. PY_DOWHY may point to a Python with DoWhy for the exploratory causal assessment,
# otherwise python3 is used.
#
# Usage: bash scripts/analysis/artigo_03/cadeia_resultados.sh TMP_DIR [OUT_DIR]
set -euo pipefail
T=$1
O=${2:-data/processed/artigo_03}
R=data/raw
S=scripts/analysis/artigo_03
A=$O/auditoria
M=$O/medidas
X=$O/resultados
DIV=$O/amostra/divisao_amostra.csv
SIP=$A/a_sipra_projetos.csv
REC=$A/e_recorte_por_assentamento.csv
SET=$A/b_por_setor_malha.parquet
PEC=$M/pecas_limpas.parquet
TAB=$M/tabela_projeto.parquet
TK=$M/tabela_projeto_k.parquet
CAL=$M/calibracao_vacancia_m.csv
REG=$O/portao6/registro_portao6.json
CENSO=$R/ibge_censo2022_setores
CENSO1=$CENSO/Agregados_por_setores_caracteristicas_domicilio1_BR.parquet
MALHA=$R/ibge_malha_setores_2022/BR_setores_CD2022.parquet
CADUNICO=$R/mds_cadunico_municipio/cod_iluminacao_domic_fam_x_cod_abaste_agua_domic_fam.parquet
P="python3 -E -P -W ignore"
# scripts that import a module from their own folder run without -P, which would drop that folder from the import path
PI="python3 -E -W ignore"
mkdir -p "$X"/{portao3,portao7,dependencia,descritivos,secao9,secao9_k148,sensibilidades,estreitamento,ablacoes,simulacao}

# 1. states per project, margin simulation of gate 3 and the confirmatory tests of gate 6 (sections 3, 7 and 8)
$P $S/insumos/estados_por_projeto.py $O/insumos/sipra_projetos.csv $TK $O/insumos/uf_geografica.csv $O/insumos/estados_por_projeto.json
$P $S/portao3/simulacao_margem.py "$X/portao3/simulacao_margem.json" 7134
$P $S/portao6/confirmatoria.py $TAB $DIV $SIP $REC $PEC $SET $CENSO1 $REG "$X/confirmatoria.json"
$P $S/portao6/h3_poder.py $TAB $DIV $SIP $REG "$X/h3_poder.json" 1000
$P $S/portao6/descritivos.py $TK $DIV $SIP "$X/descritivos"
$P $S/dependencia/independencia.py $TAB $DIV $SIP $REC $PEC $SET $CENSO1 "$X/dependencia"
${PY_DOWHY:-python3} -E -W ignore $S/dependencia/causal.py "$X/dependencia/projetos_puros.parquet" "$X/dependencia/causal.json"

# 2. cost of knowing (section 9) under the registered water rule and under the adopted vacancy bound (k = 1.48)
$P $S/secao9/curvas_custo.py $TAB $DIV $SIP "$X/secao9"
$P $S/secao9/alocacao_por_projeto.py $TAB $DIV $SIP "$X/secao9/curvas_custo.json" "$X/secao9/alocacao_por_projeto.parquet"
$P $S/secao9/tabela_k148.py $TK "$T/tabela_k148.parquet"
$P $S/secao9/curvas_custo.py "$T/tabela_k148.parquet" $DIV $SIP "$X/secao9_k148"
$P $S/secao9/alocacao_por_projeto.py "$T/tabela_k148.parquet" $DIV $SIP "$X/secao9_k148/curvas_custo.json" "$X/secao9_k148/alocacao_por_projeto.parquet"
$P $S/secao9/sem_priori.py $TK $SIP $A/b_por_assentamento_malha.csv "$X/secao9_k148/sem_priori.json"

# 3. sensitivities and ablations (section 12) and the checks of the bounded vacancy
$P $S/sensibilidades/sensibilidades.py $TK $PEC $SET $CENSO $DIV $SIP $REC $R/aneel_bdgd $CADUNICO "$X/sensibilidades"
$P $S/sensibilidades/acesso_cortes.py $R "$T/perimetros_universo.parquet" "$T/vias" $TK $SIP "$T/domicilios_perimetro.parquet" "$T" "$X/sensibilidades"
$P $S/estreitamento/viabilidade_cadunico.py $TK $PEC $SET $CENSO1 $CADUNICO $DIV "$X/estreitamento/viabilidade_cadunico.json"
$P $S/estreitamento/validacao_mistura.py $PEC $SET $CENSO $MALHA $DIV "$X/estreitamento/validacao_mistura.json"
$P $S/estreitamento/cobertura_k.py $A $DIV $CENSO1 $CAL "$X/estreitamento/cobertura_k.json"
$P $S/ablacoes/ablacoes_reais.py $PEC $SET $CENSO $TK $DIV $SIP "$X/secao9_k148/curvas_custo.json" "$X/ablacoes/ablacoes_reais.json"
$P $S/ablacoes/ablacoes_simulacao.py $A $DIV $CENSO1 $CAL "$X/ablacoes/ablacoes_simulacao.json"

# 4. independent check of the code (gate 7), with the power of H4 at 200 and at 1,000 replicates, and the simulation and
#    viability study on the real structure with synthetic deprivation (section 13)
$P $S/portao7/conferencia_portao7.py $A $DIV $CENSO1 "$X/portao7/conferencia_portao7.json"
$P $S/portao7/conferencia_portao7.py $A $DIV $CENSO1 "$X/portao7/h4_1000.json" 1000 so_h4
$PI $S/simulacao/viabilidade.py $A "$X/simulacao/viabilidade.json"
$PI $S/simulacao/simulacao.py $A "$X/simulacao/simulacao.json"
# 5. published acts in the Official Gazette (gate 2 and H1, sections 3, 5 and 11), from the open XML collection of
#    Section 1 in data/raw/imprensa_nacional_dou (scripts/import/baixar_dou.sh, about 25.4 GB). The broad extraction is put
#    in the row order of 04/11/2026, the key of the recorded readings of the agent and of the four readers, which are
#    inputs in data/processed/artigo_03/dou and are not rerun here (leitura_agente.py needs the local model). The texts of
#    the acts stay in TMP_DIR, since some acts carry lists of people.
DOU=$O/dou
TD=$T/dou
RESP=$DOU/leitura/respostas_leitura_humana_2026-11-23.xlsx
mkdir -p "$TD/estreita" "$DOU/leitura/conferencia" "$DOU/demonstracao"
$P $S/dou/extrai_dou_amplo.py $R/imprensa_nacional_dou/S01 "$TD/extracao"
$P $S/dou/ordena_extracao.py "$TD/extracao/dou_s01_amplo.parquet" $DOU/ordem_extracao.csv "$TD/dou_s01_amplo.parquet"
cp "$TD/extracao/dou_s01_amplo_contagens.json" $DOU/
ln -sfn "$(realpath $DOU/agente)" "$TD/agente"
ln -sfn "$(realpath $DOU/leitura)" "$TD/leitura"
$P $S/dou/regra_estreita.py "$TD/dou_s01_amplo.parquet" "$TD/estreita/regra_estreita.parquet"
$P $S/dou/ligacao.py "$TD/estreita/regra_estreita.parquet" "$TD/dou_s01_amplo.parquet" $SIP "$TD/estreita/ligacoes.parquet"
$P $S/dou/verifica_ligacao.py "$TD/estreita/ligacoes.parquet" $SIP "$TD/estreita/verificacao_ligacoes.parquet"
$P $S/dou/precisao_ligacao.py "$TD/estreita/verificacao_ligacoes.parquet" $SIP $O/insumos/estados_por_projeto.json "$TD/estreita/verificacao_ligacoes.parquet" "$DOU/leitura/conferencia/precisao_ligacao.json"
$P $S/dou/rastreabilidade_codigo.py "$TD/estreita/ligacoes.parquet" "$TD/dou_s01_amplo.parquet" $DOU/demonstracao/rastreabilidade_codigo.json
$P $S/dou/clausula_pronaf.py "$TD/dou_s01_amplo.parquet" $DOU/agente/censo_qwen.jsonl $DOU/demonstracao/clausula_pronaf.json
$P $S/dou/conferencia_leitura.py $RESP $DOU/leitura $DOU/agente/censo_qwen.jsonl $DOU/agente/piloto_lista.csv "$DOU/leitura/conferencia" "$TD/revisao_leitura.xlsx"
$P $S/dou/concordancia_krippendorff.py $RESP $DOU/leitura $DOU/agente/censo_qwen.jsonl "$DOU/leitura/conferencia/concordancia_krippendorff.json"
$P $S/dou/h1_publicacao.py "$TD" $O/insumos/estados_por_projeto.json "$TD/h1_publicacao.json"
cp "$TD/h1_publicacao.json" "$TD/atos_ligados.csv" $DOU/
# exhaustive reading of the reference acts kept and left without a link (deviation of 27/11/2026 in ligacao.md):
# candidates and review sheet, then recall and H1 with the recorded reading verdicts, next to the registered result
$P $S/dou/investiga_ligacao.py "$TD" $SIP "$TD/investigacao"
cp "$TD/investigacao/investigacao_ligacao.json" $DOU/investigacao/
$P $S/dou/recuperacao_desvio.py "$TD" $O/insumos/estados_por_projeto.json $DOU/investigacao/veredictos_leitura_2026-11-27.csv $DOU/investigacao/recuperacao_desvio.json
# 6. demonstration of the invisible exit (27 and 28/11/2026): scan of the emancipation vocabulary, blind audits of false
#    negatives and false positives of the model reader (sheets with act text go to TMP_DIR, the recorded keys without
#    text and the verdicts are inputs in $DOU/auditorias), projects and families without an act by publication regime,
#    the two exploratory comparisons registered before computing (visibility in the register and material outcome) and
#    the confusion matrix of the model reader. desfecho_material.py needs DoWhy: set PYTHON_CAUSAL to an environment
#    that has it.
DM=$DOU/demonstracao
AU=$DOU/auditorias
VER=$DOU/investigacao/veredictos_leitura_2026-11-27.csv
UNI=$T/perimetros_universo.parquet
SIPC=$O/insumos/sipra_projetos.csv
PC=${PYTHON_CAUSAL:-python3}
mkdir -p "$DM" "$AU"
$PI $S/dou/extrai_dou_emancipacao.py $R/imprensa_nacional_dou/S01 "$TD/emancipacao"
cp "$TD/emancipacao/dou_s01_emancipacao_contagens.json" $DM/
$P $S/dou/resumo_emancipacao.py "$TD/emancipacao" "$TD/dou_s01_amplo.parquet" $DM/resumo_emancipacao.json
$P $S/dou/prorrogacoes_consolidacao.py "$TD/dou_s01_amplo.parquet" $DM/prorrogacoes_consolidacao.json
$P $S/dou/planilha_falso_negativo.py "$TD" "$TD/auditoria_falso_negativo.xlsx" "$TD/auditoria_falso_negativo_chave.csv"
$P $S/dou/planilha_falso_negativo_confirmatoria.py "$TD" "$TD/auditoria_falso_negativo_chave.csv" "$TD/auditoria_falso_negativo_confirmatoria.xlsx" "$TD/auditoria_falso_negativo_confirmatoria_chave.csv"
# exact upper bound of the false negatives from the two blind audits, over the recorded population and verdicts
$P $S/dou/populacao_falso_negativo.py "$TD" "$AU/auditoria_falso_negativo_populacao.csv"
$P $S/dou/limite_falso_negativo.py "$AU/auditoria_falso_negativo_populacao.csv" "$AU/auditoria_falso_negativo_chave.csv" "$AU/auditoria_falso_negativo_veredictos.csv" "$AU/auditoria_falso_negativo_confirmatoria_chave.csv" "$AU/auditoria_falso_negativo_confirmatoria_veredictos.csv" "$AU/limite_falso_negativo.json"
$PI $S/dou/planilha_falso_positivo.py "$TD" "$TD/auditoria_falso_positivo.xlsx" "$TD/auditoria_falso_positivo_chave.csv"
$PI $S/dou/recuperacao_com_auditoria_fp.py "$TD" $VER $AU/auditoria_falso_positivo_chave.csv > $AU/recuperacao_com_auditoria_fp.json
$PI $S/dou/familias_sem_ato.py "$TD" $UNI $SIPC $VER > $DM/familias_sem_ato.json
$PI $S/dou/classes_sem_ato.py "$TD" $UNI $SIPC $VER > $DM/classes_sem_ato.json
$PI $S/dou/mecanismo_visibilidade.py "$TD" $UNI $SIPC $VER > $DM/mecanismo_visibilidade.json
$PI $S/dou/consequencia_saida.py "$TD" $O/insumos/estados_por_projeto.json $SIPC $VER > $DM/consequencia_saida.json
$P $S/dou/desfecho_material.py ligacoes "$TD" $VER $DM/ligacoes_consolidacao.json
$PC $S/dou/desfecho_material.py $DM/ligacoes_consolidacao.json $O/insumos/estados_por_projeto.json $SIPC $R/incra_perimetros/Assentamento_Brasil.parquet $O/insumos/recorte_por_assentamento.csv $DM/desfecho_material.json > /dev/null
$P $S/dou/matriz_confusao.py $RESP $DOU/leitura $DOU/agente/censo_qwen.jsonl $DOU/leitura/conferencia/matriz_confusao.json > /dev/null
$PI $S/dou/incerteza_afastamento.py "$TD" $UNI $SIPC $VER $DOU/agente/censo_qwen.jsonl > $DM/incerteza_afastamento.json
# 7. figures of the article (PDF and PNG in TMP_DIR/figuras) and the aggregates that a figure computes and the text
#    cites, in resultados/figuras/agregados_figuras.json; the causal graphs are drawn by Graphviz with the DoWhy Python
$P $S/figuras/figuras_a3.py $R "$T" "$T/figuras"
${PY_DOWHY:-python3} -E -W ignore $S/causas/figura_dag_en.py "$T/figuras"
echo "cadeia dos resultados concluida em $X"
