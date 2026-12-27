#!/usr/bin/env bash
# Downloads the public raw data of the shared base into data/raw/, with national coverage.
# data/raw is git-ignored except its README and manifests. Files already present are kept.
# Each line of the manifest gets path, source URL, size in bytes, sha256 and download date.
# Items already in the manifest are skipped, since originals are deleted after conversion to Parquet.
# Usage: bash scripts/import/baixar_dados_publicos.sh [pattern]   (pattern: grep -E on the local path)
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
B="$ROOT/data/raw"
MAN="$B/MANIFESTO.tsv"
mkdir -p "$B"
[ -f "$MAN" ] || printf 'arquivo\turl\tbytes\tsha256\tbaixado_em\n' > "$MAN"

IBGE_SET=https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv
IBGE_MALHA=https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/setores/gpkg/UF
IBGE_CNEFE=https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/Arquivos_CNEFE/CSV/UF
SIDRA=https://apisidra.ibge.gov.br/values

ITENS=(
  "incra_perimetros/Assentamento_Brasil.zip|https://certificacao.incra.gov.br/csv_shp/zip/Assentamento%20Brasil.zip"
  "ibge_censo2022_setores/Agregados_por_setores_basico_BR_20260520.zip|$IBGE_SET/Agregados_por_setores_basico_BR_20260520.zip"
  "ibge_censo2022_setores/Agregados_por_setores_caracteristicas_domicilio1_BR.zip|$IBGE_SET/Agregados_por_setores_caracteristicas_domicilio1_BR.zip"
  "ibge_censo2022_setores/Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.zip|$IBGE_SET/Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.zip"
  "ibge_censo2022_setores/Agregados_por_setores_caracteristicas_domicilio3_BR_20250417.zip|$IBGE_SET/Agregados_por_setores_caracteristicas_domicilio3_BR_20250417.zip"
  "ibge_malha_setores_2022/ES_setores_CD2022.gpkg|$IBGE_MALHA/ES/ES_setores_CD2022.gpkg"
  "ibge_malha_setores_2022/MG_setores_CD2022.gpkg|$IBGE_MALHA/MG/MG_setores_CD2022.gpkg"
  "ibge_cnefe2022/32_ES.zip|$IBGE_CNEFE/32_ES.zip"
  "ibge_cnefe2022/31_MG.zip|$IBGE_CNEFE/31_MG.zip"
  "ibge_censo_agro2017/sidra_6778_energia_MG_ES.json|$SIDRA/t/6778/n6/in%20n3%2031,32/v/183/p/2017/c309/all/c218/all"
  # table 6860 split by state: the combined query exceeds the API limit
  # MG also exceeds the API limit in one query, so it goes by producer condition (classification 218)
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_46502.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/46502"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_46503.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/46503"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_46504.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/46504"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_46505.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/46505"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_46506.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/46506"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_46507.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/46507"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_4783.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/4783"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_MG_c218_111518.json|$SIDRA/t/6860/n6/in%20n3%2031/v/2324/p/2017/c12482/all/c218/111518"
  "ibge_censo_agro2017/sidra_6860_recursos_hidricos_ES.json|$SIDRA/t/6860/n6/in%20n3%2032/v/2324/p/2017/c12482/all/c218/all"
  "osm/brazil-latest.osm.pbf|https://download.geofabrik.de/south-america/brazil-latest.osm.pbf"
  "ibge_malha_setores_2022/BR_setores_CD2022.gpkg|https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/setores/gpkg/BR/BR_setores_CD2022.gpkg"
  "ibge_malha_municipal_2024/BR_Municipios_2024.zip|https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2024/Brasil/BR_Municipios_2024.zip"
)

# national coverage: CNEFE and Census of Agriculture tables for every state
UFS="11_RO 12_AC 13_AM 14_RR 15_PA 16_AP 17_TO 21_MA 22_PI 23_CE 24_RN 25_PB 26_PE 27_AL 28_SE 29_BA 31_MG 32_ES 33_RJ 35_SP 41_PR 42_SC 43_RS 50_MS 51_MT 52_GO 53_DF"
for uf in $UFS; do
  cod=${uf%%_*}; sig=${uf#*_}
  ITENS+=("ibge_cnefe2022/$uf.zip|$IBGE_CNEFE/$uf.zip")
  case $cod in 31|32) continue;; esac
  ITENS+=("ibge_censo_agro2017/sidra_6778_energia_$sig.json|$SIDRA/t/6778/n6/in%20n3%20$cod/v/183/p/2017/c309/all/c218/all")
  ITENS+=("ibge_censo_agro2017/sidra_6860_recursos_hidricos_$sig.json|$SIDRA/t/6860/n6/in%20n3%20$cod/v/2324/p/2017/c12482/all/c218/all")
done

PAT=${1:-}
for item in "${ITENS[@]}"; do
  rel=${item%%|*}; url=${item#*|}; dest="$B/$rel"
  [ -n "$PAT" ] && ! grep -qE "$PAT" <<<"$rel" && continue
  mkdir -p "$(dirname "$dest")"
  # awk instead of cut | grep -q: with pipefail, grep -q closing the pipe early makes the test fail
  if [ -s "$dest" ] || awk -F'\t' -v r="$rel" '$1 == r {f = 1} END {exit !f}' "$MAN"; then echo "ja baixado: $rel"; continue; fi
  echo "baixando: $rel"
  if timeout 2400 curl -sSL --fail --connect-timeout 30 --max-time 2300 -o "$dest.part" "$url" </dev/null; then
    mv "$dest.part" "$dest"
    printf '%s\t%s\t%s\t%s\t%s\n' "$rel" "$url" "$(stat -c %s "$dest")" "$(sha256sum "$dest" | cut -d' ' -f1)" "$(date '+%Y-%m-%d')" >> "$MAN"
  else
    rm -f "$dest.part"; echo "FALHA: $rel"
  fi
done
echo "fim"
