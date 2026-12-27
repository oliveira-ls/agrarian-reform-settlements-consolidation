"""Article 3, protocol 2.1, section 6: access with the cutoffs of 2 and 10 km, by the sensitivity map of protocol
2.1 (section 12), fixed before computing.

Distances from each CNEFE private dwelling in the cleaned perimeter to the nearest road of the main layer (paved SNV
and permanent OpenStreetMap), searched up to 11 km. For a cutoff c the interval runs from the share beyond c + 1 km to
the share beyond c - 1 km, and the map gap flag marks a project whose nearest dwelling lies beyond c km. The shares
beyond 4, 5 and 6 km computed from the same distances must reproduce the stored main measure, otherwise the run fails.
The dwellings per project are cached, since the CNEFE spatial join is the slow step.

Usage: python3 acesso_cortes.py DADOS_BRUTOS PERIMETROS.parquet VIAS_DIR TABELA_K.parquet SIPRA.csv CACHE_DOM.parquet
       TMP_DIR OUT_DIR
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
for sub in ("medidas", "portao7"):
    sys.path.insert(0, str(BASE / sub))
import medidas as me
import nucleo21 as nu
from executa_medidas import conecta, domicilios

TETO_M, MARGEM = 11_000, 0.10
CORTES_KM = (2, 5, 10)
REF = pd.Timestamp(2026, 11, 3)
CLASSES = ("antes_do_prazo", "vencido_ate_2017", "vencido_depois_2017")


def distancias(brutos, per_path, vias_dir, cache, tmp):
    per = gpd.read_parquet(per_path)
    c = per.geometry.representative_point()
    per["epsg"] = [me.epsg_utm(p.x, p.y) for p in c]
    if Path(cache).exists():
        dom = gpd.read_parquet(cache)
    else:
        dom = domicilios(conecta(tmp), brutos, per_path)
        dom.to_parquet(cache)
    snv = gpd.read_parquet(Path(vias_dir) / "snv_permanente.parquet")
    osm = gpd.read_parquet(Path(vias_dir) / "osm_permanente.parquet")
    partes = []
    for epsg, pz in per.groupby("epsg"):
        dz = dom[dom.cd_sipra.isin(pz.cd_sipra)].to_crs(epsg)
        if dz.empty:
            continue
        caixa = pz.to_crs(epsg).total_bounds + np.array([-TETO_M - 1000, -TETO_M - 1000, TETO_M + 1000, TETO_M + 1000])
        s = snv.to_crs(epsg).cx[caixa[0]:caixa[2], caixa[1]:caixa[3]]
        o = osm.to_crs(epsg).cx[caixa[0]:caixa[2], caixa[1]:caixa[3]]
        vias = gpd.GeoDataFrame(geometry=pd.concat([s[s.principal].geometry, o.geometry]).to_numpy(), crs=epsg)
        km = me.distancia_via(dz, vias, teto_m=TETO_M).to_numpy() / 1000 if len(vias) else np.full(len(dz), np.nan)
        partes.append(pd.DataFrame({"cd_sipra": dz.cd_sipra.to_numpy(), "km": km}))
        print(f"EPSG {epsg}: {pz.cd_sipra.nunique()} projetos, {len(dz)} domicilios", flush=True)
    return pd.concat(partes, ignore_index=True).fillna({"km": np.inf})


def por_corte(d, c):
    g = d.groupby("cd_sipra").km
    return pd.DataFrame({"lo": g.apply(lambda x: float((x > c + 1).mean())), "ponto": g.apply(lambda x: float((x > c).mean())),
                         "hi": g.apply(lambda x: float((x > c - 1).mean())), "lacuna": g.min() > c})


def main(brutos, per_path, vias_dir, tabela, sipra, cache, tmp, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    d = distancias(brutos, per_path, vias_dir, cache, tmp)
    t = pd.read_parquet(tabela).merge(pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao"]), on="cd_sipra").set_index("cd_sipra")
    v = pd.to_datetime(t.data_criacao, dayfirst=True) + pd.DateOffset(years=15)
    cl = pd.Series(np.where(v <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v <= REF, "vencido_depois_2017", "antes_do_prazo")), index=t.index)
    cinco = por_corte(d, 5).reindex(t.index)
    dif = {"acesso_lo": cinco.lo, "acesso": cinco.ponto, "acesso_hi": cinco.hi, "lacuna_mapa": cinco.lacuna}
    conf = {k: float(np.nanmax(np.abs(v_.astype(float) - t[k].astype(float)))) for k, v_ in dif.items()}
    sem_dom = int(cinco.lo.isna().sum())
    print("conferencia 4, 5 e 6 km contra a medida gravada (maior diferenca):", conf, "| projetos sem domicilio:", sem_dom, flush=True)
    assert max(conf.values()) == 0.0, "as distancias nao reproduzem a medida principal"
    res = {"conferencia_4_5_6_km": conf, "projetos": len(t), "projetos_sem_domicilio": sem_dom, "por_corte": {}}
    linhas = []
    for c in CORTES_KM:
        p = por_corte(d, c).reindex(t.index)
        e = nu.estados(p.lo, p.hi, margem=MARGEM)
        for lacuna in ("como_esta", "nao_determinado"):
            ee = np.where((e == 2) & p.lacuna.fillna(False).astype(bool).to_numpy(), 1, e) if lacuna == "nao_determinado" else e
            reg = {"corte_km": c, "lacuna": lacuna}
            for k in CLASSES:
                m = (cl == k).to_numpy()
                reg[f"decidido_{k}"] = round(float(np.mean(ee[m] != 1)), 4)
                reg[f"nao_atendidos_{k}"] = int(((ee == 2) & m).sum())
                reg[f"atendidos_{k}"] = int(((ee == 0) & m).sum())
            reg["mantem_C2"] = bool(min(reg[f"decidido_{k}"] for k in CLASSES) > 0.5)
            linhas.append(reg)
        res["por_corte"][str(c)] = {"largura_mediana": round(float(np.nanmedian(p.hi - p.lo)), 4), "lacuna_mapa": int(p.lacuna.sum()),
                                    "estados_0_1_2": [int((e == k).sum()) for k in (0, 1, 2)]}
    tab = pd.DataFrame(linhas)
    tab.to_csv(out / "acesso_cortes.csv", index=False)
    res["tabela"] = tab.to_dict(orient="records")
    (out / "acesso_cortes.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(tab.to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:9])
