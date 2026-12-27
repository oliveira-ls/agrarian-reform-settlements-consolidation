"""Data audit of Article 3, part B: passage from census tracts to settlements through CNEFE addresses.

Per settlement: addresses and private dwellings inside the perimeter, number of census tracts they come
from, tract purity (share of a tract's dwellings that fall inside some perimeter), geocoding precision and
dwellings against the family capacity. No census variable is read, so no deprivation value is computed.

Usage: python3 auditoria_b_passagem.py DADOS_BRUTOS OUT_DIR TMP_DIR [UF ...]
"""
import json
import os
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


def conectar(tmp):
    c = duckdb.connect()
    for s in (f"SET threads={os.environ.get('DUCKDB_THREADS', 22)}", f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY', '30GB')}'", f"SET temp_directory='{tmp}'",
              "SET enable_progress_bar=false", "SET preserve_insertion_order=false"):
        c.execute(s)
    c.execute("INSTALL spatial; LOAD spatial;")
    return c


def main(brutos, saida, tmp, *ufs):
    """With the environment variable B_MALHA=1, each address gets the tract of the final 2022 tract mesh
    that contains its point, instead of the tract code carried by the CNEFE, which for part of the rural
    tracts does not exist in the mesh nor in the census aggregates."""
    brutos, saida = Path(brutos), Path(saida)
    malha = os.environ.get("B_MALHA") == "1"
    partes = saida / ("b_partes_malha" if malha else "b_partes")
    partes.mkdir(parents=True, exist_ok=True)
    c = conectar(tmp)
    c.execute(f"""CREATE TABLE per AS SELECT cd_sipra, ST_MakeValid(geometry) AS g
                  FROM read_parquet('{brutos}/incra_perimetros/Assentamento_Brasil.parquet') WHERE geometry IS NOT NULL""")
    if malha:
        c.execute(f"""CREATE TABLE malha AS SELECT CD_SETOR, CD_UF, geometry AS g
                      FROM read_parquet('{brutos}/ibge_malha_setores_2022/BR_setores_CD2022.parquet') WHERE geometry IS NOT NULL""")
    arquivos = sorted((brutos / "ibge_cnefe2022").glob("[0-9][0-9]_*.parquet"))
    if ufs:
        arquivos = [a for a in arquivos if a.stem.split("_")[1] in ufs]
    sem_setor = {}
    for arq in arquivos:
        uf = arq.stem
        if (partes / f"{uf}_porsetor.parquet").exists():
            continue
        t0 = time.time()
        c.execute(f"""CREATE OR REPLACE TEMP TABLE pts AS
            SELECT COD_UNICO_ENDERECO AS id, COD_SETOR AS setor, COD_ESPECIE AS esp, NV_GEO_COORD AS nv,
                   ST_Point(TRY_CAST(LONGITUDE AS DOUBLE), TRY_CAST(LATITUDE AS DOUBLE)) AS p
            FROM read_parquet('{arq}') WHERE TRY_CAST(LATITUDE AS DOUBLE) IS NOT NULL""")
        if malha:
            # point strictly inside one polygon of the state's mesh; points on a shared border are dropped and counted
            total = c.execute("SELECT count(*) FROM pts").fetchone()[0]
            c.execute(f"""CREATE OR REPLACE TEMP TABLE pts AS
                SELECT pts.id, m.CD_SETOR AS setor, pts.esp, pts.nv, pts.p
                FROM pts JOIN (SELECT * FROM malha WHERE CD_UF = '{uf[:2]}') m ON ST_Within(pts.p, m.g)""")
            sem_setor[uf] = total - c.execute("SELECT count(*) FROM pts").fetchone()[0]
        c.execute("""CREATE OR REPLACE TEMP TABLE dentro AS
            SELECT pts.id, pts.setor, pts.esp, pts.nv, per.cd_sipra FROM pts JOIN per ON ST_Intersects(per.g, pts.p)""")
        # per tract: all dwellings and those inside any perimeter (an address counted once). Per project and tract,
        # an address also counts once: the perimeter layer repeats some project codes, and a join against every row
        # would count a repeated perimeter more than once
        c.execute(f"""COPY (
            SELECT s.setor, s.dom, s.ender, s.nv56, coalesce(d.dom_dentro, 0) AS dom_dentro
            FROM (SELECT setor, sum((esp = '1')::INT) AS dom, count(*) AS ender, sum((nv IN ('5', '6'))::INT) AS nv56
                  FROM pts GROUP BY 1) s
            LEFT JOIN (SELECT setor, sum((esp = '1')::INT) AS dom_dentro FROM (SELECT DISTINCT id, setor, esp FROM dentro) GROUP BY 1) d
            USING (setor)) TO '{partes}/{uf}_porsetor.parquet' (FORMAT parquet)""")
        c.execute(f"""COPY (
            SELECT cd_sipra, setor, count(*) AS ender, sum((esp = '1')::INT) AS dom, sum((esp = '3')::INT) AS agro,
                   sum((nv IN ('5', '6'))::INT) AS nv56, sum((nv = '4')::INT) AS nv4
            FROM (SELECT DISTINCT id, setor, esp, nv, cd_sipra FROM dentro) GROUP BY 1, 2) TO '{partes}/{uf}_assent_setor.parquet' (FORMAT parquet)""")
        n = c.execute("SELECT count(*), (SELECT count(*) FROM dentro) FROM pts").fetchone()
        print(f"{uf}: {n[0]} enderecos, {n[1]} dentro de perimetros, {sem_setor.get(uf, 0)} sem setor na malha, "
              f"{time.time() - t0:.0f} s", flush=True)
    if sem_setor:
        json.dump(sem_setor, open(partes / f"sem_setor_{int(time.time())}.json", "w"))
    resumir(saida, brutos, partes, "_malha" if malha else "")


def resumir(saida, brutos, partes, sufixo):
    st = pd.concat(pd.read_parquet(p) for p in partes.glob("*_porsetor.parquet"))
    st = st.groupby("setor", as_index=False).sum()
    st["pureza"] = np.where(st.dom > 0, st.dom_dentro / st.dom, np.nan)
    st["frac_nv56"] = st.nv56 / st.ender
    ass = pd.concat(pd.read_parquet(p) for p in partes.glob("*_assent_setor.parquet"))
    ass = ass.groupby(["cd_sipra", "setor"], as_index=False).sum().merge(st[["setor", "pureza", "frac_nv56"]], on="setor")
    g = ass.groupby("cd_sipra")
    por = pd.DataFrame({
        "ender": g.ender.sum(), "dom": g.dom.sum(), "agro": g.agro.sum(), "nv56": g.nv56.sum(), "nv4": g.nv4.sum(),
        "setores": g.setor.nunique(),
        "dom_setor_puro50": g.apply(lambda d: d.dom[d.pureza >= 0.5].sum(), include_groups=False),
        "dom_setor_puro75": g.apply(lambda d: d.dom[d.pureza >= 0.75].sum(), include_groups=False)})
    sip = pd.read_csv(saida / "a_sipra_projetos.csv")
    per = pd.read_parquet(brutos / "incra_perimetros" / "Assentamento_Brasil.parquet", columns=["cd_sipra"]).drop_duplicates()
    base = sip[sip.cd_sipra.isin(per.cd_sipra)][["cd_sipra", "prefixo", "capacidade", "familias"]].set_index("cd_sipra")
    por = base.join(por, how="left").fillna({"ender": 0, "dom": 0, "agro": 0, "nv56": 0, "nv4": 0, "setores": 0,
                                             "dom_setor_puro50": 0, "dom_setor_puro75": 0})
    por["share_puro50"] = por.dom_setor_puro50 / por.dom.where(por.dom > 0)
    por["share_puro75"] = por.dom_setor_puro75 / por.dom.where(por.dom > 0)
    por["share_nv56"] = por.nv56 / por.ender.where(por.ender > 0)
    por["dom_sobre_capacidade"] = por.dom / por.capacidade.where(por.capacidade > 0)
    por.to_csv(saida / f"b_por_assentamento{sufixo}.csv")
    st.to_parquet(saida / f"b_por_setor{sufixo}.parquet")
    q = lambda s: {k: round(float(v), 3) for k, v in s.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).items()}
    tocados = st[st.dom_dentro > 0]
    out = {
        "assentamentos": len(por),
        "sem_nenhum_endereco": int((por.ender == 0).sum()),
        "com_menos_de_10_domicilios": int((por.dom < 10).sum()),
        "com_menos_de_30_domicilios": int((por.dom < 30).sum()),
        "domicilios_dentro_total": int(por.dom.sum()),
        "dom_sobre_capacidade_quantis": q(por.dom_sobre_capacidade.dropna()),
        "setores_por_assentamento_quantis": q(por.setores[por.setores > 0]),
        "share_dom_de_setores_puro50_quantis": q(por.share_puro50.dropna()),
        "share_dom_de_setores_puro75_quantis": q(por.share_puro75.dropna()),
        "assentamentos_com_maioria_de_setores_puro50": int((por.share_puro50 >= 0.5).sum()),
        "assentamentos_com_maioria_de_setores_puro75": int((por.share_puro75 >= 0.5).sum()),
        "share_enderecos_nv56_quantis": q(por.share_nv56.dropna()),
        "assentamentos_com_mais_de_20pct_nv56": int((por.share_nv56 > 0.2).sum()),
        "setores_tocados": len(tocados),
        "pureza_dos_setores_tocados_quantis": q(tocados.pureza.dropna()),
        "por_modalidade": por.groupby("prefixo").agg(n=("dom", "size"), dom_mediana=("dom", "median"),
                                                     share_puro50_mediana=("share_puro50", "median")).sort_values("n", ascending=False).head(10).round(3).to_dict("index"),
    }
    json.dump(out, open(saida / f"b_passagem{sufixo}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
