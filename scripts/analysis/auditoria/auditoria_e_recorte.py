"""Data audit of Article 3, part E: territorial cut. Structure only, no deprivation variable is read.

Per settlement: dwellings inside the perimeter by tract situation and type of the 2022 mesh, urban tracts that the
PNSR density rule would treat as rural, distance from the perimeter to the nearest urban area of a city or village
(the 2010 IBGE rule placed a rural agglomerate under 1 km of it as urban extension), and tracts on the perimeter
border with no dwelling inside any perimeter (candidate surroundings), split by occupation form.

Reads only tract situation, type, area and total population (V0001), plus the CNEFE counts of part B.

Region comes from the state of the municipality that contains an interior point of each perimeter (uf_geografica.py),
because the state field of the SIPRA list and of the perimeter layer is the prefix of the project code, which in five
regional offices (MB, SM, AT, MF, DF) is not the state.

Usage: python3 auditoria_e_recorte.py DADOS_BRUTOS OUT_DIR UF_GEOGRAFICA.csv
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

CRS = 5880  # SIRGAS 2000 / Brazil Polyconic, metres
FEDERAIS = {"PA", "PAE", "PDS", "RESEX", "RDS", "FLONA", "FLOE", "PAF", "PIC", "PAC"}
REGIAO = {**dict.fromkeys(["RO", "AC", "AM", "RR", "PA", "AP", "TO"], "Norte"),
          **dict.fromkeys(["MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"], "Nordeste"),
          **dict.fromkeys(["MG", "ES", "RJ", "SP"], "Sudeste"), **dict.fromkeys(["PR", "SC", "RS"], "Sul"),
          **dict.fromkeys(["MS", "MT", "GO", "DF"], "Centro-Oeste")}
FORMA = {"1": "urb_alta", "2": "urb_baixa", "3": "nucleo_urb", "5": "aglom_rural", "6": "aglom_rural",
         "7": "aglom_rural", "8": "disperso", "9": "agua"}
PNSR_DENS = 605  # hab/km2, first quartile of the densest rural tracts (Funasa, 2021, p. 87)
BORDA_M = 100
ANEIS_KM = (2, 5, 10)


def carregar(brutos, saida):
    malha = gpd.read_parquet(brutos / "ibge_malha_setores_2022" / "BR_setores_CD2022.parquet",
                             columns=["CD_SETOR", "CD_SIT", "CD_TIPO", "AREA_KM2", "geometry"])
    malha = malha[malha.geometry.notna()].to_crs(CRS)
    pop = pd.read_parquet(brutos / "ibge_censo2022_setores" / "Agregados_por_setores_basico_BR_20260520.parquet")
    pop.columns = [c.upper() for c in pop.columns]
    pop = pop[["CD_SETOR", "V0001"]].assign(V0001=lambda d: pd.to_numeric(d.V0001, errors="coerce"))
    malha = malha.merge(pop, on="CD_SETOR", how="left")
    malha["dens"] = malha.V0001 / malha.AREA_KM2.where(malha.AREA_KM2 > 0)
    malha["forma"] = malha.CD_SIT.map(FORMA)
    st = pd.read_parquet(saida / "b_por_setor_malha.parquet", columns=["setor", "dom", "dom_dentro"])
    malha = malha.merge(st.rename(columns={"setor": "CD_SETOR", "dom": "dom_setor"}), on="CD_SETOR", how="left")
    malha[["dom_setor", "dom_dentro"]] = malha[["dom_setor", "dom_dentro"]].fillna(0)
    per = gpd.read_parquet(brutos / "incra_perimetros" / "Assentamento_Brasil.parquet", columns=["cd_sipra", "uf", "geometry"])
    per = per[per.geometry.notna()]
    per["geometry"] = per.geometry.make_valid()
    per = per.dissolve("cd_sipra", aggfunc="first").reset_index().to_crs(CRS)
    ass = pd.concat(pd.read_parquet(p, columns=["cd_sipra", "setor", "dom"])
                    for p in (saida / "b_partes_malha").glob("*_assent_setor.parquet"))
    ass = ass.groupby(["cd_sipra", "setor"], as_index=False).dom.sum()
    return malha, per, ass


def pnsr_rural(malha, setores):
    """Urban tracts among `setores` with density under the PNSR line that touch at least one rural tract."""
    urb = malha[malha.CD_SETOR.isin(setores) & malha.CD_SIT.isin(["1", "2", "3"]) & (malha.dens < PNSR_DENS)]
    rur = malha[malha.CD_SIT.isin(["5", "6", "7", "8"])][["geometry"]]
    toca = gpd.sjoin(urb[["CD_SETOR", "geometry"]], rur, predicate="intersects")
    return set(toca.CD_SETOR)


def main(brutos, saida, uf_geo):
    brutos, saida = Path(brutos), Path(saida)
    malha, per, ass = carregar(brutos, saida)
    # the 2022 mesh stores 914 multi-part tracts as several rows with identical attributes: one row per tract
    attr = malha.drop(columns="geometry").drop_duplicates("CD_SETOR")

    # inside: dwellings of each settlement by tract situation and type
    dentro = ass.merge(attr[["CD_SETOR", "CD_SIT", "CD_TIPO", "forma"]], left_on="setor", right_on="CD_SETOR", how="left")
    rural_pnsr = pnsr_rural(malha, set(dentro.setor))
    dentro["urb_pnsr_rural"] = dentro.setor.isin(rural_pnsr)
    por = dentro.pivot_table(index="cd_sipra", columns="forma", values="dom", aggfunc="sum", fill_value=0).add_prefix("dom_")
    por["dom"] = dentro.groupby("cd_sipra").dom.sum()
    por["dom_agrovila"] = dentro[dentro.CD_TIPO == "8"].groupby("cd_sipra").dom.sum()
    por["dom_urb_pnsr_rural"] = dentro[dentro.urb_pnsr_rural].groupby("cd_sipra").dom.sum()
    por["setores_urbanos"] = dentro[dentro.CD_SIT.isin(["1", "2", "3"])].groupby("cd_sipra").setor.nunique()

    # distance from the perimeter to the nearest urban area of a city or village (situations 1 and 2)
    cid = malha[malha.CD_SIT.isin(["1", "2"])][["geometry"]]
    near = gpd.sjoin_nearest(per, cid, distance_col="d_cidade_m").drop_duplicates("cd_sipra").set_index("cd_sipra")
    nuc = malha[malha.CD_SIT == "3"][["geometry"]]
    near3 = gpd.sjoin_nearest(per, nuc, distance_col="d_nucleo_m").drop_duplicates("cd_sipra").set_index("cd_sipra")

    # border: tracts crossing a 100 m band on the perimeter line, with no dwelling inside any perimeter
    borda = per[["cd_sipra"]].copy()
    borda["geometry"] = per.geometry.boundary.simplify(20).buffer(BORDA_M)
    borda = gpd.GeoDataFrame(borda, geometry="geometry", crs=CRS)
    viz = gpd.sjoin(borda, malha[["CD_SETOR", "CD_SIT", "CD_TIPO", "forma", "dom_setor", "dom_dentro", "geometry"]],
                    predicate="intersects")
    viz = viz[viz.dom_setor > 0].drop_duplicates(["cd_sipra", "CD_SETOR"])
    viz["comum"] = viz.CD_TIPO == "0"
    # strict: no dwelling inside any perimeter (minimal rule of the Article 2 protocol); relaxed: up to 5% inside
    for nome, v in (("", viz[viz.dom_dentro == 0]), ("_5pct", viz[viz.dom_dentro <= 0.05 * viz.dom_setor])):
        g = v.groupby("cd_sipra")
        por = por.join(pd.DataFrame({
            f"viz_setores{nome}": g.CD_SETOR.nunique(),
            f"viz_urbanos{nome}": v[v.CD_SIT.isin(["1", "2", "3"])].groupby("cd_sipra").CD_SETOR.nunique(),
            f"viz_dom_aglom{nome}": v[v.comum & (v.forma == "aglom_rural")].groupby("cd_sipra").dom_setor.sum(),
            f"viz_dom_disperso{nome}": v[v.comum & (v.forma == "disperso")].groupby("cd_sipra").dom_setor.sum()}), how="outer")

    # rings of 2, 5 and 10 km (sensitivity of the Article 2 protocol): common rural tracts with no dwelling inside any
    # perimeter, whole-tract dwelling counts
    cand = malha[(malha.dom_setor > 0) & (malha.dom_dentro == 0) & (malha.CD_TIPO == "0")
                 & malha.forma.isin(["aglom_rural", "disperso"])][["CD_SETOR", "forma", "dom_setor", "geometry"]]
    simp = per.geometry.simplify(50)
    for km in ANEIS_KM:
        zona = gpd.GeoDataFrame(per[["cd_sipra"]], geometry=simp.buffer(km * 1000), crs=CRS)
        v = gpd.sjoin(zona, cand, predicate="intersects").drop_duplicates(["cd_sipra", "CD_SETOR"])
        por = por.join(v.pivot_table(index="cd_sipra", columns="forma", values="dom_setor", aggfunc="sum")
                       .add_prefix(f"anel{km}_dom_"), how="outer")

    sip = pd.read_csv(saida / "a_sipra_projetos.csv", usecols=["cd_sipra", "prefixo", "forma_obtencao"])
    base = sip[sip.cd_sipra.isin(per.cd_sipra)].drop_duplicates("cd_sipra").set_index("cd_sipra")
    base = base.join(per.set_index("cd_sipra")[["uf"]])
    geo = pd.read_csv(uf_geo, usecols=["cd_sipra", "uf"], dtype=str).set_index("cd_sipra").uf
    base["regiao"] = base.index.to_series().map(geo).map(REGIAO)
    base["conjunto_a3"] = base.prefixo.isin(FEDERAIS) & (base.forma_obtencao != "Reconhecimento")
    out = base.join(por).join(near[["d_cidade_m"]]).join(near3[["d_nucleo_m"]])
    num = [c for c in out.columns if c.startswith(("dom", "viz", "setores_", "anel"))]
    out[num] = out[num].fillna(0)
    out["d_cidade_km"] = out.pop("d_cidade_m") / 1000
    out["d_nucleo_km"] = out.pop("d_nucleo_m") / 1000
    out.to_csv(saida / "e_recorte_por_assentamento.csv")
    resumo = resumir(out)
    json.dump(resumo, open(saida / "e_recorte.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(resumo, ensure_ascii=False, indent=1))


def resumir(out):
    a = out[out.conjunto_a3 & (out.dom > 0)].copy()
    urb = a[["dom_urb_alta", "dom_urb_baixa", "dom_nucleo_urb"]].sum(axis=1) if "dom_urb_alta" in a else 0
    a["sh_urb"] = urb / a.dom
    a["sh_urb_efetivo"] = (urb - a.dom_urb_pnsr_rural) / a.dom
    a["sh_aglom"] = (a.get("dom_aglom_rural", 0) + 0) / a.dom
    a["sh_disperso"] = a.get("dom_disperso", 0) / a.dom
    faixa = pd.cut(a.d_cidade_km, [-0.001, 0, 1, 2, 5, 10, np.inf], labels=["toca", "ate1", "1a2", "2a5", "5a10", "mais10"])
    q = lambda s: {str(k): round(float(v), 3) for k, v in s.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).items()}
    tem_aglom, tem_disp = a.get("dom_aglom_rural", 0) > 0, a.get("dom_disperso", 0) > 0
    reg = a.groupby("regiao").agg(n=("dom", "size"), dom=("dom", "sum"), sh_urb_mediana=("sh_urb", "median"),
                                  com_urb_10pct=("sh_urb", lambda s: int((s >= 0.1).sum())),
                                  d_cidade_mediana_km=("d_cidade_km", "median"))
    return {
        "conjunto_a3_com_domicilio": len(a),
        "conjunto_a3_sem_domicilio": int((out.conjunto_a3 & (out.dom == 0)).sum()),
        "domicilios": int(a.dom.sum()),
        "domicilios_por_forma": {c[4:]: int(a[c].sum()) for c in a.columns
                                 if c.startswith("dom_") and c not in ("dom_urb_pnsr_rural",)},
        "assentamentos_com_algum_domicilio_em_setor_urbano": int((a.sh_urb > 0).sum()),
        "assentamentos_com_10pct_ou_mais_em_setor_urbano": int((a.sh_urb >= 0.1).sum()),
        "assentamentos_com_50pct_ou_mais_em_setor_urbano": int((a.sh_urb >= 0.5).sum()),
        "idem_10pct_depois_da_regra_pnsr": int((a.sh_urb_efetivo >= 0.1).sum()),
        "idem_50pct_depois_da_regra_pnsr": int((a.sh_urb_efetivo >= 0.5).sum()),
        "assentamentos_com_agrovila": int((a.dom_agrovila > 0).sum()),
        "assentamentos_so_disperso": int((a.sh_disperso == 1).sum()),
        "assentamentos_com_aglom_e_disperso": int((tem_aglom & tem_disp).sum()),
        "distancia_cidade_ou_vila_km_quantis": q(a.d_cidade_km),
        "distancia_cidade_ou_vila_faixas": {str(k): int(v) for k, v in faixa.value_counts().sort_index().items()},
        "distancia_nucleo_urbano_km_quantis": q(a.d_nucleo_km.dropna()),
        **{f"entorno{n}": {
            "vizinhos_por_assentamento_quantis": q(a[f"viz_setores{n}"]),
            "assentamentos_com_vizinho_urbano": int((a[f"viz_urbanos{n}"] > 0).sum()),
            "assentamentos_sem_vizinho_rural_comum": int(((a[f"viz_dom_aglom{n}"] + a[f"viz_dom_disperso{n}"]) == 0).sum()),
            "com_parte_aglomerada_dentro": int(tem_aglom.sum()),
            "destes_com_30_dom_aglomerados_no_entorno": int((tem_aglom & (a[f"viz_dom_aglom{n}"] >= 30)).sum()),
            "com_parte_dispersa_dentro": int(tem_disp.sum()),
            "destes_com_30_dom_dispersos_no_entorno": int((tem_disp & (a[f"viz_dom_disperso{n}"] >= 30)).sum())}
           for n in ("", "_5pct")},
        **{f"anel_{km}km": {
            "com_parte_aglomerada_e_30_dom_aglomerados": int((tem_aglom & (a.get(f"anel{km}_dom_aglom_rural", 0) >= 30)).sum()),
            "com_parte_dispersa_e_30_dom_dispersos": int((tem_disp & (a.get(f"anel{km}_dom_disperso", 0) >= 30)).sum())}
           for km in ANEIS_KM},
        "por_regiao": reg.round(3).to_dict("index"),
    }


if __name__ == "__main__":
    main(*sys.argv[1:4])
