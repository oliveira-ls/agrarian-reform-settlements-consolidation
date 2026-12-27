"""Data audit of Article 3, part B2: availability of the 2022 Census tract variables in the tracts that touch
the settlements. Only tells whether each value exists or is suppressed. Values are never summarized.

Usage: python3 auditoria_b2_sigilo.py DADOS_BRUTOS OUT_DIR [SUFIXO, _malha for the tracts of the final mesh]
"""
import json
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

def main(brutos, saida, sufixo=""):
    brutos, saida = Path(brutos) / "ibge_censo2022_setores", Path(saida)
    dic = pq.read_table(brutos / "dicionario_variaveis_setores__Dicionário_não_PCT.parquet").to_pandas().iloc[1:]
    dic.columns = ["tipo", "tema", "var", "descricao"]
    # first-level variables of each theme (all occupied private permanent dwellings, no cross-tabulation),
    # taken from the dictionary of the 2022 Census tract aggregates
    faixa = lambda a, b: [f"V{i:05d}" for i in range(a, b + 1)]
    escolha = {"agua": faixa(111, 118), "banheiro": faixa(232, 238), "esgoto": faixa(309, 315), "lixo": faixa(397, 402)}
    escolha = {t: [v for v in vs if v in set(dic["var"])] for t, vs in escolha.items()}
    tocados = pd.read_parquet(saida / f"b_por_setor{sufixo}.parquet")
    tocados = set(tocados[tocados.dom_dentro > 0].setor.str[:15])  # CNEFE codes carry a trailing letter
    arquivos = {"Agregados_por_setores_caracteristicas_domicilio1_BR.parquet": "CD_setor",
                "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet": "setor"}
    out = {"setores_tocados": len(tocados), "variaveis": {t: len(v) for t, v in escolha.items()}, "por_tema": {}}
    base = None
    for arq, chave in arquivos.items():
        cols = pq.read_schema(brutos / arq).names
        quer = [chave] + [v for vs in escolha.values() for v in vs if v in cols] + (["V00001"] if "V00001" in cols else [])
        t = pd.read_parquet(brutos / arq, columns=list(dict.fromkeys(quer))).rename(columns={chave: "setor"})
        t["setor"] = t.setor.astype(str)
        t = t[t.setor.isin(tocados)]
        base = t if base is None else base.merge(t, on="setor", how="outer")
    out["setores_tocados_presentes_nos_agregados"] = int(base.setor.nunique())
    suprimido = lambda s: s.isna() | s.astype(str).str.strip().isin(["X", "x", "", "nan", "None"])
    if "V00001" in base:
        out["V00001_suprimido"] = int(suprimido(base.V00001).sum())
    for t, vs in escolha.items():
        vs = [v for v in vs if v in base]
        if not vs:
            continue
        sup = pd.concat([suprimido(base[v]) for v in vs], axis=1)
        out["por_tema"][t] = {"variaveis_lidas": len(vs), "setores_com_algum_suprimido": int(sup.any(axis=1).sum()),
                              "setores_com_tudo_suprimido": int(sup.all(axis=1).sum())}
    out["variaveis_escolhidas"] = escolha
    json.dump(out, open(saida / f"b2_sigilo{sufixo}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "variaveis_escolhidas"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
