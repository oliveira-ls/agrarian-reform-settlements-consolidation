"""Data audit of Article 3, part D: feasibility of an access measure with the SNV and OpenStreetMap.

Measures completeness and mapping coverage only: road classes and surface information in the SNV, OSM
road classes and the share of ways with a surface tag, overall and near the settlements, and how many
settlements have no mapped way inside or around the perimeter (a mapping gap in OSM, where absence of a
way usually means unmapped, not absent). No distance from a settlement to a road is computed, because
that is the access indicator itself and waits for the protocol.

Usage: python3 auditoria_d_acesso.py DADOS_BRUTOS OUT_DIR TMP_DIR
"""
import json
import re
import sys
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio

AREA_CRS = "ESRI:102033"
SUPERFICIE = re.compile(r'"surface"=>"([^"]*)"')
VIAS = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "track",
        "service", "road", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link")


def main(brutos, saida, tmp):
    brutos, saida, tmp = Path(brutos), Path(saida), Path(tmp)
    out = {}
    snv = gpd.read_parquet(brutos / "dnit_snv" / "snv_202607A.parquet")
    out["snv"] = {"trechos": len(snv), "km_total": round(float(snv.vl_extensa.sum()), 1),
                  "km_por_superficie": snv.groupby("ds_superfi").vl_extensa.sum().round(1).sort_values(ascending=False).to_dict(),
                  "km_por_jurisdicao": snv.groupby("ds_jurisdi").vl_extensa.sum().round(1).to_dict()}

    vias = tmp / "osm_vias.parquet"
    if not vias.exists():
        t0 = time.time()
        sql = "SELECT osm_id, highway, other_tags FROM lines WHERE highway IN ({})".format(",".join(f"'{v}'" for v in VIAS))
        g = pyogrio.read_dataframe(brutos / "osm" / "brazil-latest.osm.pbf", sql=sql)
        g.to_parquet(vias)
        print(f"osm: {len(g)} vias extraidas em {time.time() - t0:.0f} s", flush=True)
    g = gpd.read_parquet(vias)
    g["surface"] = g.other_tags.fillna("").str.extract(SUPERFICIE, expand=False)
    out["osm_brasil"] = {"vias": len(g),
                         "por_classe": g.highway.value_counts().to_dict(),
                         "share_com_surface_por_classe": g.groupby("highway").surface.apply(lambda s: round(float(s.notna().mean()), 3)).to_dict()}

    per = gpd.read_parquet(brutos / "incra_perimetros" / "Assentamento_Brasil.parquet")[["cd_sipra", "geometry"]]
    per = per[per.geometry.notna()].to_crs(AREA_CRS)
    per["geometry"] = per.geometry.make_valid()
    gm = g.to_crs(AREA_CRS)
    zona = per.copy()
    zona["geometry"] = per.geometry.buffer(5000)
    perto = gpd.sjoin(gm, zona[["geometry"]], predicate="intersects", how="inner")
    perto = gm.loc[perto.index.unique()]
    out["osm_ate_5km_dos_perimetros"] = {"vias": len(perto),
                                         "por_classe": perto.highway.value_counts().to_dict(),
                                         "share_com_surface": round(float(perto.surface.notna().mean()), 3),
                                         "share_com_surface_por_classe": perto.groupby("highway").surface.apply(lambda s: round(float(s.notna().mean()), 3)).to_dict()}
    dentro = gpd.sjoin(per, gm[["highway", "geometry"]], predicate="intersects", how="left")
    n_dentro = dentro.groupby("cd_sipra").highway.count()
    em_volta = gpd.sjoin(zona, gm[["highway", "geometry"]], predicate="intersects", how="left").groupby("cd_sipra").highway.count()
    out["mapeamento_osm_por_assentamento"] = {"assentamentos": int(n_dentro.size),
                                              "sem_via_mapeada_dentro_do_perimetro": int((n_dentro == 0).sum()),
                                              "sem_via_mapeada_ate_5km": int((em_volta == 0).sum())}
    snv_m = snv.to_crs(AREA_CRS)
    out["snv_ate_5km_dos_perimetros"] = {"trechos": int(gpd.sjoin(snv_m, zona[["geometry"]], predicate="intersects").index.nunique())}
    json.dump(out, open(saida / "d_acesso.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:4])
