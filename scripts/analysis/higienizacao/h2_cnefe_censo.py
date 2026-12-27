"""Gate 5 of Article 3 protocol 2.1, part 2: column-by-column quality checks of the CNEFE 2022 and the 2022 Census tract
aggregates.

CNEFE: per state, addresses with and without a valid coordinate, and, for the addresses inside the cleaned perimeters
(rules P1 to P4: make_valid, empty and repeated polygons dropped, union per code), counts by address species and by
geocoding level. Census: sigil markers and missing values in the first-level water variables and in the occupied
private permanent dwellings total, consistency of the sum of the water categories with that total, and the ratio of
Census occupied dwellings to CNEFE private dwellings per touched tract (second denominator rule of the purity).
Only quality metrics are written. No category share of water is reported, so no deprivation value is computed.

Usage: python3 h2_cnefe_censo.py DADOS_BRUTOS AUDITORIA_SAIDA OUT_DIR TMP_DIR
"""
import json
import os
import sys
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ESPECIES = {"1": "domicilio_particular", "2": "domicilio_coletivo", "3": "estab_agropecuario", "4": "estab_ensino",
            "5": "estab_saude", "6": "estab_outras_finalidades", "7": "edificacao_em_construcao", "8": "estab_religioso"}
AGUA = [f"V{i:05d}" for i in range(111, 119)]


def perimetros_limpos(brutos, tmp):
    g = gpd.read_parquet(Path(brutos) / "incra_perimetros" / "Assentamento_Brasil.parquet")
    g = g[g.geometry.notna() & ~g.geometry.is_empty].copy()
    g["wkb"] = g.geometry.apply(lambda x: x.wkb)
    g = g.drop_duplicates(["cd_sipra", "wkb"])
    g["geometry"] = g.geometry.make_valid()
    u = g[["cd_sipra", "geometry"]].dissolve("cd_sipra").reset_index()
    caminho = Path(tmp) / "perimetros_limpos.parquet"
    u.to_parquet(caminho)
    return caminho, len(u)


def cnefe(brutos, tmp):
    per, n_per = perimetros_limpos(brutos, tmp)
    c = duckdb.connect()
    for s in (f"SET threads={os.environ.get('DUCKDB_THREADS', 22)}", f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY', '30GB')}'", f"SET temp_directory='{tmp}'", "SET enable_progress_bar=false",
              "SET preserve_insertion_order=false", "INSTALL spatial", "LOAD spatial"):
        c.execute(s)
    c.execute(f"CREATE TABLE per AS SELECT cd_sipra, geometry AS g FROM read_parquet('{per}')")
    tot, dentro = [], []
    for arq in sorted((Path(brutos) / "ibge_cnefe2022").glob("[0-9][0-9]_*.parquet")):
        uf = arq.stem
        r = c.execute(f"""SELECT count(*) AS enderecos,
                  sum((TRY_CAST(LATITUDE AS DOUBLE) IS NULL OR TRY_CAST(LONGITUDE AS DOUBLE) IS NULL)::INT) AS sem_coordenada,
                  sum((COD_ESPECIE NOT IN ('1','2','3','4','5','6','7','8') OR COD_ESPECIE IS NULL)::INT) AS especie_fora_do_dicionario
                  FROM read_parquet('{arq}')""").fetchone()
        tot.append({"uf": uf, "enderecos": r[0], "sem_coordenada": r[1], "especie_fora_do_dicionario": r[2]})
        c.execute(f"""CREATE OR REPLACE TEMP TABLE pts AS SELECT COD_ESPECIE AS esp, NV_GEO_COORD AS nv,
                  ST_Point(TRY_CAST(LONGITUDE AS DOUBLE), TRY_CAST(LATITUDE AS DOUBLE)) AS p
                  FROM read_parquet('{arq}') WHERE TRY_CAST(LATITUDE AS DOUBLE) IS NOT NULL AND TRY_CAST(LONGITUDE AS DOUBLE) IS NOT NULL""")
        d = c.execute("""SELECT pts.esp, pts.nv, count(*) AS n, count(DISTINCT per.cd_sipra) AS projetos
                  FROM pts JOIN per ON ST_Intersects(per.g, pts.p) GROUP BY ALL""").df()
        d["uf"] = uf
        dentro.append(d)
        print(f"{uf}: {r[0]} enderecos, {int(d.n.sum())} pontos dentro de perimetros", flush=True)
    t = pd.DataFrame(tot)
    d = pd.concat(dentro)
    esp = d.groupby("esp").n.sum()
    nv = d[d.esp == "1"].groupby("nv").n.sum()
    return {"perimetros_limpos": n_per, "enderecos_total": int(t.enderecos.sum()), "sem_coordenada": int(t.sem_coordenada.sum()),
            "especie_fora_do_dicionario": int(t.especie_fora_do_dicionario.sum()),
            "dentro_dos_perimetros_por_especie": {ESPECIES.get(k, k): int(v) for k, v in esp.items()},
            "domicilios_particulares_dentro_por_nivel_de_coordenada": {str(k): int(v) for k, v in nv.items()},
            "nota": "pontos sobre a area comum de perimetros sobrepostos contam uma vez por projeto (regra P5)"}


def censo(brutos, aud):
    b = Path(brutos) / "ibge_censo2022_setores"
    st = pd.read_parquet(Path(aud) / "b_por_setor_malha.parquet")
    toc = st[st.dom_dentro > 0].assign(setor15=lambda x: x.setor.str[:15])
    d1 = pq.read_table(b / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet", columns=["CD_setor", "V00001"]).to_pandas()
    d2 = pq.read_table(b / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet", columns=["setor"] + AGUA).to_pandas()
    m = toc[["setor15", "dom"]].merge(d1, left_on="setor15", right_on="CD_setor", how="left").merge(d2, left_on="setor15", right_on="setor", how="left")
    o = {"setores_tocados": len(m), "sem_linha_no_domicilio1": int(m.CD_setor.isna().sum()), "sem_linha_no_domicilio2": int(m.setor.isna().sum())}
    num = lambda s: pd.to_numeric(s, errors="coerce")
    o["total_ocupados_V00001"] = {"X": int((m.V00001 == "X").sum()), "vazio": int(m.V00001.isna().sum()), "zero": int((num(m.V00001) == 0).sum())}
    o["agua_celulas_X_por_variavel"] = {v: int((m[v] == "X").sum()) for v in AGUA}
    o["agua_vazias_por_variavel"] = {v: int(m[v].isna().sum()) for v in AGUA}
    completo = m[AGUA + ["V00001"]].apply(num).notna().all(axis=1)
    soma = m.loc[completo, AGUA].apply(num).sum(axis=1)
    tot = num(m.loc[completo, "V00001"])
    dif = soma - tot
    o["soma_agua_contra_total"] = {"setores_sem_X_nem_vazio": int(completo.sum()), "soma_igual_ao_total": int((dif == 0).sum()),
                                   "soma_menor": int((dif < 0).sum()), "soma_maior": int((dif > 0).sum()),
                                   "maior_diferenca_absoluta": int(dif.abs().max()) if len(dif) else None}
    r = (num(m.V00001) / m.dom.where(m.dom > 0)).dropna()
    o["razao_ocupados_censo_sobre_domicilios_cnefe"] = {"n": int(r.size), "p10": round(float(r.quantile(.1)), 3), "mediana": round(float(r.median()), 3),
                                                       "p90": round(float(r.quantile(.9)), 3), "acima_de_1": int((r > 1).sum())}
    return o


def main(brutos, aud, out, tmp):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    o = {"censo": censo(brutos, aud)}
    print(json.dumps(o, ensure_ascii=False, indent=1), flush=True)
    o["cnefe"] = cnefe(brutos, tmp)
    (out / "h2_cnefe_censo.json").write_text(json.dumps(o, ensure_ascii=False, indent=1))
    print(json.dumps(o["cnefe"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
