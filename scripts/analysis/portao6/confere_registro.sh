#!/usr/bin/env bash
# Article 3, gate 6: rebuilds the record fixed on the exploratory part on 05/11/2026 and checks it against the SHA-256
# registered in articles/artigo_03_tipologia_indice_modelagem/registros_hash.md.
#
# The record was fitted on the measures of the morning of 05/11/2026. Two corrections registered in the protocol came
# later the same day (rule E2a of the BDGD and the positional index of the road distance), and the single count of the
# addresses came on 06/11/2026. The confirmatory tests read the frozen record by design, so rerunning portao6.py on the
# current measures gives the same H2, setor puro and H4 criterion, H3 up to the last floating digit, and a different
# auxiliary model and composite loadings. The inputs of that morning are kept in
# data/processed/artigo_03/portao6/entradas_2026-11-05/ (projects table, split and cleaned pieces); the other inputs
# did not change.
#
# Usage: bash scripts/analysis/artigo_03/portao6/confere_registro.sh CENSO_DOM1.parquet OUT.json
#   CENSO_DOM1.parquet: Agregados_por_setores_caracteristicas_domicilio1_BR.parquet of the public data release
set -euo pipefail
O=data/processed/artigo_03
E=$O/portao6/entradas_2026-11-05
ESPERADO=a6283d27c8e688a002fbb05b8231f092bec3c5983ba14707c7fbeb40695115ae
python3 -E -P -W ignore scripts/analysis/artigo_03/portao6/portao6.py "$E/tabela_projeto.parquet" "$E/divisao_amostra.csv" \
  $O/auditoria/a_sipra_projetos.csv $O/auditoria/e_recorte_por_assentamento.csv "$E/pecas_limpas.parquet" \
  $O/auditoria/b_por_setor_malha.parquet "$1" "$2" > /dev/null
OBTIDO=$(sha256sum "$2" | cut -d" " -f1)
if [ "$OBTIDO" = "$ESPERADO" ]; then
  echo "registro do portao 6 reproduzido: $OBTIDO"
else
  echo "registro do portao 6 NAO reproduzido: $OBTIDO, esperado $ESPERADO" >&2
  exit 1
fi
