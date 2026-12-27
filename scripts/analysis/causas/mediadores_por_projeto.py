#!/usr/bin/env python3
"""Mediators of the area divergence hypothesis (H2) per settlement project, as fixed
before running (analise/causas_busca_completa.md, section 3.5).

From the GeoOne/incra-brasil mirror layers (FlatGeobuf tiles), read without name or professional columns:
  certification of the perimeter: share of the official perimeter area covered by the union of public certified
      polygons (SIGEF public approved, SNCI public certified) up to the reference date
  titling: private certified lots (SIGEF private, SNCI private) up to the reference date, over capacity, capped at 1
  measured lots: titled lots plus untitled parcels submitted up to the reference date, over capacity, capped at 1
A private polygon or untitled parcel counts as a lot of the project when its representative point is inside the
perimeter, its submission or certification date is not before the project creation and (private polygons only) its
area is at most twice the mean lot area (perimeter area over capacity). Reference dates: the legal deadline of each
project and 2026-10-27. Areas in EPSG:5880, with invalid geometries made valid (shapely make_valid) before union and
intersection. The tile reading is cached next to OUT as .publicos.parquet and .lotes.parquet. Output: one row per project with fractions and counts only.

Usage: python mediadores_por_projeto.py UNIDADES.json PERIMETROS.parquet SIGEF_DIR SNCI_DIR OUT.csv
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely

PLANO = "4fb351e195e6ba45bc5e9774bc53ed1dfd6fd7f3560f93009253b18f51261699"
DATA_FINAL = pd.Timestamp("2026-10-27")
METRICO = 5880
# only date and status columns are read, never names or professionals
CAMPOS = {"sigef_publico": ("data_aprov", "data_aprov"), "snci_publico": ("data_certi", "data_certi"),
          "sigef_privado": ("data_aprov", "data_submi"), "snci_privado": ("data_certi", "data_certi"),
          "parcela_geo_sem_titulacao": ("data_submissao", "data_submissao")}
PER = None


def inicia(perimetros):
    global PER
    PER = perimetros


def le_camada(arg):
    """Read one tile and return the polygons that touch a perimeter, with dates, area and containing project."""
    caminho, camada = arg
    data_ref, data_ini = CAMPOS[camada]
    cols = sorted({data_ref, data_ini})
    g = pyogrio.read_dataframe(caminho, columns=cols)
    if g.empty:
        return None
    g = g[g.geometry.notna() & ~g.geometry.is_empty]
    g["geometry"] = shapely.force_2d(g.geometry.values)
    g = g.set_crs(4674, allow_override=True)
    g["data_ref"] = pd.to_datetime(g[data_ref], errors="coerce")
    g["data_ini"] = pd.to_datetime(g[data_ini], errors="coerce")
    if camada.endswith("publico"):
        j = gpd.sjoin(g[["data_ref", "geometry"]], PER[["cd_sipra", "geometry"]], predicate="intersects")
        if j.empty:
            return None
        j = j.to_crs(METRICO)
        return pd.DataFrame({"camada": camada, "cd_sipra": j.cd_sipra.values, "data_ref": j.data_ref.values,
                             "wkb": shapely.to_wkb(j.geometry.values)})
    pts = g.copy()
    pts["geometry"] = g.geometry.representative_point()
    j = gpd.sjoin(pts[["data_ref", "data_ini", "geometry"]], PER[["cd_sipra", "geometry"]], predicate="within")
    if j.empty:
        return None
    area = g.loc[j.index].to_crs(METRICO).area.values / 1e4
    return pd.DataFrame({"camada": camada, "cd_sipra": j.cd_sipra.values, "data_ref": j.data_ref.values,
                         "data_ini": j.data_ini.values, "area_ha": area})


def cobertura(perimetro, pubs, ate):
    sel = pubs[pubs.data_ref <= ate]
    if sel.empty:
        return 0.0
    u = shapely.union_all(shapely.make_valid(shapely.from_wkb(sel.wkb.values)))
    return float(shapely.area(shapely.intersection(perimetro, u)) / shapely.area(perimetro))


def main(unidades, perimetros, sigef_dir, snci_dir, saida):
    u = pd.DataFrame([{"cd_sipra": x["id"], "prazo_legal": x["prazo_legal"], "data_criacao": x["data_criacao"],
                       "capacidade": x["capacidade"], "classe_legal": x["classe_legal"]}
                      for x in json.load(open(unidades, encoding="utf-8"))["unidades"]])
    u["prazo_legal"], u["data_criacao"] = pd.to_datetime(u.prazo_legal), pd.to_datetime(u.data_criacao)
    per = gpd.read_parquet(perimetros, columns=["cd_sipra", "geometry"])
    per = per[per.geometry.notna() & ~per.geometry.is_empty & per.cd_sipra.isin(u.cd_sipra)]
    per = per.dissolve(by="cd_sipra", as_index=False).set_crs(4674, allow_override=True)
    per_m = per.to_crs(METRICO).set_index("cd_sipra")
    per_m["geometry"] = shapely.make_valid(per_m.geometry.values)
    tarefas = [(str(p), c) for c, raiz in [("sigef_publico", sigef_dir), ("sigef_privado", sigef_dir),
                                           ("parcela_geo_sem_titulacao", sigef_dir), ("snci_publico", snci_dir),
                                           ("snci_privado", snci_dir)]
               for p in sorted((Path(raiz) / c).rglob("*.fgb"))]
    cache_pub, cache_lot = Path(saida).with_suffix(".publicos.parquet"), Path(saida).with_suffix(".lotes.parquet")
    if cache_pub.exists() and cache_lot.exists():
        pub, lot = pd.read_parquet(cache_pub), pd.read_parquet(cache_lot)
    else:
        with ProcessPoolExecutor(max_workers=8, initializer=inicia, initargs=(per,)) as ex:
            partes = [p for p in ex.map(le_camada, tarefas, chunksize=4) if p is not None]
        pub = pd.concat([p for p in partes if p.camada.iloc[0].endswith("publico")], ignore_index=True)
        lot = pd.concat([p for p in partes if not p.camada.iloc[0].endswith("publico")], ignore_index=True)
        pub.to_parquet(cache_pub)
        lot.to_parquet(cache_lot)
    primeira = min(pub.data_ref.min(), lot.loc[lot.camada != "parcela_geo_sem_titulacao", "data_ref"].min())

    u = u.set_index("cd_sipra")
    u["area_perimetro_ha"] = per_m.area.reindex(u.index) / 1e4
    u["teto_lote_ha"] = 2 * u.area_perimetro_ha / u.capacidade.where(u.capacidade > 0)
    lot = lot.join(u[["data_criacao", "teto_lote_ha"]], on="cd_sipra")
    privado = lot.camada.isin(["sigef_privado", "snci_privado"])
    ok = (lot.data_ini >= lot.data_criacao) & (~privado | (lot.area_ha <= lot.teto_lote_ha))
    lot = lot[ok].join(u[["prazo_legal"]], on="cd_sipra")

    linhas = []
    pub_por = dict(tuple(pub.groupby("cd_sipra")))
    for cod, r in u.iterrows():
        o = {"cd_sipra": cod, "prazo_legal": r.prazo_legal.date(), "area_perimetro_ha": r.area_perimetro_ha}
        geo = per_m.geometry.get(cod)
        cap = r.capacidade if r.capacidade and r.capacidade > 0 else np.nan
        sub = lot[lot.cd_sipra == cod]
        for rot, ate in (("prazo", r.prazo_legal), ("2026", DATA_FINAL)):
            p = pub_por.get(cod)
            o[f"cert_perimetro_{rot}"] = np.nan if geo is None else (0.0 if p is None else cobertura(geo, p, ate))
            tit = int(((sub.camada != "parcela_geo_sem_titulacao") & (sub.data_ref <= ate)).sum())
            sem = int(((sub.camada == "parcela_geo_sem_titulacao") & (sub.data_ref <= ate)).sum())
            o[f"n_titulados_{rot}"], o[f"n_sem_titulo_{rot}"] = tit, sem
            o[f"titulacao_{rot}"] = min(tit / cap, 1.0) if geo is not None else np.nan
            o[f"lotes_medidos_{rot}"] = min((tit + sem) / cap, 1.0) if geo is not None else np.nan
        linhas.append(o)
    out = pd.DataFrame(linhas)
    out.to_csv(saida, index=False)
    resumo = {"plano_sha256": PLANO, "projetos": len(out), "com_perimetro": int(out.area_perimetro_ha.notna().sum()),
              "primeira_certificacao": str(primeira.date()), "poligonos_publicos_ligados": len(pub),
              "lotes_ligados_por_camada": lot.camada.value_counts().to_dict(),
              "medias": {c: round(float(out[c].mean()), 4) for c in out.columns if c.startswith(("cert_", "titulacao_", "lotes_"))}}
    Path(saida).with_suffix(".resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
