#!/usr/bin/env bash
# Article 3, first part of the analysis chain (protocol 2.1, gates 1, 3 and 5 and sections 4 to 7): data quality rules,
# data audit, passage from census tracts to settlements, territorial cut and the per-project water, energy and access
# measures, up to the project table with the bounded vacancy (k). Run from the repository root with the public data of
# releases v0.1-dados to v0.3-dados in data/raw. TMP_DIR holds the large intermediate files (DuckDB databases, the road
# layer, the perimeters of the universe and the passage by the CNEFE tract code), which are not versioned. OUT_DIR defaults to data/processed/artigo_03.
# The exploratory and confirmatory split (amostra/divisao_amostra.csv) is drawn with a fixed seed and only structure,
# and the draw reproduces byte for byte the split in use since the single count of addresses (06/11/2026).
# DOU may point to the broad DOU extraction of gate 2, otherwise the DOU checks of the quality rules are skipped.
# The passage step skips a state whose piece already exists in auditoria/b_partes_malha, which lets a stopped run resume.
# A full rerun from the raw data starts by deleting that folder.
#
# The DuckDB steps use 22 threads and 30 GB by default. DUCKDB_THREADS and DUCKDB_MEMORY (for example 6 and 16GB)
# lower them on a shared machine, at the cost of time. Whether the outputs stay identical with fewer threads is checked
# by comparing the hashes of a run against the versioned outputs.
#
# Usage: bash scripts/analysis/artigo_03/cadeia_medidas.sh TMP_DIR [OUT_DIR]
set -euo pipefail
T=$1
O=${2:-data/processed/artigo_03}
R=data/raw
S=scripts/analysis/artigo_03
H=$O/higienizacao
A=$O/auditoria
M=$O/medidas
DIV=$O/amostra/divisao_amostra.csv
UFG=data/processed/artigo_03/insumos/uf_geografica.csv
CENSO=$R/ibge_censo2022_setores
CENSO1=$CENSO/Agregados_por_setores_caracteristicas_domicilio1_BR.parquet
MALHA=$R/ibge_malha_setores_2022/BR_setores_CD2022.parquet
CADUNICO=$R/mds_cadunico_municipio/cod_iluminacao_domic_fam_x_cod_abaste_agua_domic_fam.parquet
P="python3 -E -P -W ignore"
mkdir -p "$H" "$A" "$M" "$O/amostra" "$T/vias"

# 1. quality rules (gate 5), universe, passage from census tracts to settlements through the CNEFE addresses and the
#    exploratory and confirmatory split (section 10)
$P $S/higienizacao/regras.py "$H"
$P $S/auditoria/auditoria_a_universo.py $R "$A"
$P $S/higienizacao/h1_sipra_perimetros.py $R "$H"
B_MALHA=1 $P $S/auditoria/auditoria_b_passagem.py $R "$A" "$T"
$P $S/auditoria/auditoria_b2_sigilo.py $R "$A" _malha
$P $S/auditoria/auditoria_b2_massa_suprimida.py $R "$A" _malha
# passage by the tract code carried by the CNEFE, kept only to count the codes missing from the mesh and the aggregates.
# The summary of this passage reads the project list from its own output folder.
mkdir -p "$T/passagem_codigo" && cp "$A/a_sipra_projetos.csv" "$T/passagem_codigo/"
$P $S/auditoria/auditoria_b_passagem.py $R "$T/passagem_codigo" "$T"
$P $S/auditoria/auditoria_b3_codigo_setor.py $R "$T/passagem_codigo" "$A/b3_codigo_setor.json"
$P $S/higienizacao/h2_cnefe_censo.py $R "$A" "$H" "$T"
$P $S/amostra/divisao_amostra.py "$A/a_sipra_projetos.csv" "$A/b_por_assentamento_malha.csv" "$A/b_partes_malha" $DIV
$P $S/auditoria/auditoria_a_fluxo_universo.py "$A/a_sipra_projetos.csv" "$A/b_por_assentamento_malha.csv" $DIV "$A/a_fluxo_universo.json"

# 2. territorial cut, road layer, access audit and energy audit
$P $S/auditoria/auditoria_e_recorte.py $R "$A" $UFG
$P $S/medidas/prepara_vias.py $R "$T/vias"
$P $S/auditoria/auditoria_d_acesso.py $R "$A" "$T"
$P $S/auditoria/auditoria_c_energia.py $R data/processed "$A" "$T"
$P $S/auditoria/auditoria_c2_distribuidoras.py $R "$A/c2_distribuidoras.json"
$P $S/higienizacao/h3_bdgd_vias_dou.py $R "${DOU:--}" "$H" "$T"

# 3. energy and access per project, clean pieces, energy margin (gate 3) and vacancy calibration
$P $S/medidas/executa_medidas.py $R $DIV "$T/vias" "$M/medidas_projeto.parquet" "$T"
$P $S/medidas/pecas_limpas.py $R "$T/perimetros_universo.parquet" "$M/pecas_limpas.parquet" "$T"
$P $S/medidas/margem_energia.py "$M/medidas_projeto.parquet" $DIV "$A/b_partes_malha" $CADUNICO $R/ibge_censo_agro2017 "$M/margem_energia.json"
$P $S/estreitamento/calibra_vacancia.py "$M/pecas_limpas.parquet" "$A/b_por_setor_malha.parquet" $CENSO1 $MALHA "$M/calibracao_vacancia.json"

# 4. water per project and the project table with the bounded vacancy, the independent check of the access measure
#    and the PAE and PAF projects in the access measure
$P $S/medidas/executa_agua.py "$M/pecas_limpas.parquet" "$A/b_por_setor_malha.parquet" $CENSO "$M/medidas_projeto.parquet" $DIV "$M/tabela_projeto.parquet"
$P $S/estreitamento/aplica_k.py "$M/pecas_limpas.parquet" "$A/b_por_setor_malha.parquet" $CENSO "$M/tabela_projeto.parquet" $DIV "$A/a_sipra_projetos.csv" "$M/tabela_projeto_k.parquet" "$M/aplicacao_k.json"
$P $S/medidas/confere_acesso.py "$M/medidas_projeto.parquet" "$T/perimetros_universo.parquet" $R/ibge_cnefe2022 "$T/vias" 30 "$M/confere_acesso.json"
$P $S/medidas/acesso_pae_paf.py "$M/tabela_projeto.parquet" "$A/a_sipra_projetos.csv" $UFG "$M/acesso_pae_paf.json"
echo "cadeia das medidas concluida em $O"
