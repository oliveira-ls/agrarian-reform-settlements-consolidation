"""Neighbouring census tracts of each settlement, in long format, for the surroundings of Article 2.

One row per settlement, tract and neighbourhood type, keyed by the 2022 tract code (CD_SETOR). The filtering rules are
the ones of the Article 3 territorial cut, and they are documented in data/processed/artigo_03/vizinhanca/README.md:

- mesmo_setor: tracts holding at least one CNEFE dwelling address of the settlement
- fronteira: tracts with dwellings that intersect a 100 m band on the perimeter line (line simplified at 20 m) and have
  at most 5% of their dwellings inside any perimeter. Kept for every tract situation and type, so the user can apply the
  strict rule (no dwelling inside any perimeter, common tract, rural situation) or the 5% variant
- anel_2km, anel_5km, anel_10km: common rural tracts (type 0, situation 5 to 8) with dwellings and none inside any
  perimeter that intersect a buffer of 2, 5 or 10 km around the perimeter (perimeter simplified at 50 m). Rings are
  cumulative

Geometry runs in SIRGAS 2000 / Brazil Polyconic (EPSG 5880). Perimeters sharing a SIPRA code are dissolved into one.
The 2022 mesh stores multi-part tracts as several rows with identical attributes, so each tract is kept once per
settlement and type.

Usage, from the repository root:
python3 scripts/analysis/artigo_03/vizinhanca/vizinhanca_por_projeto_setor.py [OUT_DIR]
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

RAW = Path("data/raw")
PROC = Path("data/processed/artigo_03")
CRS = 5880
BORDA_M, SIMPLIFICA_BORDA_M, SIMPLIFICA_ANEL_M = 100, 20, 50
ANEIS_KM = (2, 5, 10)
FRONTEIRA_MAX_DENTRO = 0.05
OCUPACAO = {"1": "urbana_alta_densidade", "2": "urbana_baixa_densidade", "3": "nucleo_urbano",
            "5": "aglomerado_rural", "6": "aglomerado_rural", "7": "aglomerado_rural", "8": "rural_disperso",
            "9": "massa_dagua"}
COLS = ["cd_sipra", "data_criacao", "setor", "tipo_vizinhanca", "situacao_setor", "tipo_setor", "forma_ocupacao",
        "dom_setor", "dom_em_perimetro", "dom_projeto_no_setor"]


def carregar():
    unidades = json.load(open(PROC / "insumos/estados_por_projeto.json", encoding="utf-8"))["unidades"]
    uni = pd.DataFrame([{"cd_sipra": u["id"], "data_criacao": u["data_criacao"]} for u in unidades])
    malha = gpd.read_parquet(RAW / "ibge_malha_setores_2022/BR_setores_CD2022.parquet",
                             columns=["CD_SETOR", "CD_SIT", "CD_TIPO", "geometry"])
    malha = malha[malha.geometry.notna()].to_crs(CRS)
    dom = pd.read_parquet(PROC / "vizinhanca/insumos/domicilios_por_setor.parquet")
    malha = malha.merge(dom.rename(columns={"setor": "CD_SETOR", "dom": "dom_setor"}), on="CD_SETOR", how="left")
    malha[["dom_setor", "dom_dentro"]] = malha[["dom_setor", "dom_dentro"]].fillna(0)
    per = gpd.read_parquet(RAW / "incra_perimetros/Assentamento_Brasil.parquet", columns=["cd_sipra", "geometry"])
    per = per[per.geometry.notna() & per.cd_sipra.isin(uni.cd_sipra)]
    per["geometry"] = per.geometry.make_valid()
    per = per.dissolve("cd_sipra").reset_index().to_crs(CRS)
    ass = pd.read_parquet(PROC / "vizinhanca/insumos/domicilios_projeto_setor.parquet")
    return uni, malha, per, ass[ass.cd_sipra.isin(uni.cd_sipra)]


def main(out):
    uni, malha, per, ass = carregar()
    attr = (malha[["CD_SETOR", "CD_SIT", "CD_TIPO", "dom_setor", "dom_dentro"]].drop_duplicates("CD_SETOR")
            .rename(columns={"CD_SETOR": "setor"}))
    partes = [ass.rename(columns={"dom": "dom_projeto_no_setor"}).assign(tipo_vizinhanca="mesmo_setor")]

    faixa = per.geometry.boundary.simplify(SIMPLIFICA_BORDA_M).buffer(BORDA_M)
    v = gpd.sjoin(gpd.GeoDataFrame(per[["cd_sipra"]], geometry=faixa, crs=CRS),
                  malha[["CD_SETOR", "dom_setor", "dom_dentro", "geometry"]], predicate="intersects")
    v = v[(v.dom_setor > 0) & (v.dom_dentro <= FRONTEIRA_MAX_DENTRO * v.dom_setor)]
    partes.append(v[["cd_sipra", "CD_SETOR"]].drop_duplicates().rename(columns={"CD_SETOR": "setor"})
                  .assign(tipo_vizinhanca="fronteira"))

    cand = malha[(malha.dom_setor > 0) & (malha.dom_dentro == 0) & (malha.CD_TIPO == "0")
                 & malha.CD_SIT.isin(["5", "6", "7", "8"])][["CD_SETOR", "geometry"]]
    simp = per.geometry.simplify(SIMPLIFICA_ANEL_M)
    for km in ANEIS_KM:
        a = gpd.sjoin(gpd.GeoDataFrame(per[["cd_sipra"]], geometry=simp.buffer(km * 1000), crs=CRS), cand,
                      predicate="intersects")
        partes.append(a[["cd_sipra", "CD_SETOR"]].drop_duplicates().rename(columns={"CD_SETOR": "setor"})
                      .assign(tipo_vizinhanca=f"anel_{km}km"))

    t = (pd.concat(partes, ignore_index=True).merge(attr, on="setor", how="left").merge(uni, on="cd_sipra", how="left")
         .rename(columns={"CD_SIT": "situacao_setor", "CD_TIPO": "tipo_setor", "dom_dentro": "dom_em_perimetro"}))
    t["forma_ocupacao"] = t.situacao_setor.map(OCUPACAO)
    t[["dom_setor", "dom_em_perimetro"]] = t[["dom_setor", "dom_em_perimetro"]].astype("int64")
    t["dom_projeto_no_setor"] = t.dom_projeto_no_setor.astype("Int64")
    t["tipo_vizinhanca"] = pd.Categorical(t.tipo_vizinhanca, ["mesmo_setor", "fronteira"] + [f"anel_{k}km" for k in ANEIS_KM])
    t = t[COLS].sort_values(["cd_sipra", "tipo_vizinhanca", "setor"]).reset_index(drop=True)

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t.to_parquet(out / "vizinhanca_por_projeto_setor.parquet", index=False)
    resumo = {"linhas": len(t), "projetos": int(t.cd_sipra.nunique()),
              "linhas_por_tipo": {str(k): int(n) for k, n in t.tipo_vizinhanca.value_counts(sort=False).items()},
              "projetos_por_tipo": {str(k): int(n) for k, n in
                                    t.groupby("tipo_vizinhanca", observed=True).cd_sipra.nunique().items()},
              "fronteira_regra_minima": int(((t.tipo_vizinhanca == "fronteira") & (t.dom_em_perimetro == 0)
                                             & (t.tipo_setor == "0")
                                             & t.forma_ocupacao.isin(["aglomerado_rural", "rural_disperso"])).sum())}
    json.dump(resumo, open(out / "vizinhanca_resumo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(resumo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else PROC / "vizinhanca")
