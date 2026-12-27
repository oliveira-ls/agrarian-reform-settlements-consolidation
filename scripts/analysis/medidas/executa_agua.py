"""Article 3: water intervals by project on the real data, and the check of the exploratory split with the cleaned pieces.

Reads the cleaned pieces (pecas_limpas.py), the CNEFE private dwellings per mesh tract (data audit), the two Census
files of the water variables and the occupied total, and the energy and access table. Writes the full table by
project with the water interval (main rule and proportional purity), the minimum purity and the three item states,
and reports how many projects change connected component when the graph is rebuilt with the cleaned pieces (the
split itself does not change, section 10).

Usage: python3 executa_agua.py PECAS.parquet SETOR_MALHA.parquet CENSO_DIR MEDIDAS.parquet DIVISAO.csv OUT.parquet
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "amostra"))
import agua as ag
import nucleo21 as nu
from divisao_amostra import componentes

MARGEM_ENERGIA, MARGEM_ACESSO = 0.10, 0.10


def main(pecas, setor_malha, censo, medidas, divisao, out):
    u = pd.read_csv(divisao)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(pos.index) & (pc.dom > 0)]
    d_s = pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    c = Path(censo)
    d1 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet", columns=["CD_setor", "V00001"])
    d2 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet", columns=["setor"] + ag.AGUA)
    tocados = set(pc.setor.str[:15])
    d1, d2 = d1[d1.CD_setor.str[:15].isin(tocados)], d2[d2.setor.str[:15].isin(tocados)]
    fx = ag.faixas_censo(d1, d2)
    w = ag.intervalo_agua(pc, d_s, fx, len(u), pos)
    w.insert(0, "cd_sipra", u.cd_sipra)
    r = pd.read_parquet(medidas).merge(w, on="cd_sipra", how="left")
    r["estado_agua"] = nu.estados(r.agua_lo, r.agua_hi)
    r["estado_agua_proporcional"] = nu.estados(r.agua_lo_proporcional, r.agua_hi_proporcional)
    r["estado_energia"] = nu.estados(r.energia_lo, r.energia_hi, margem=MARGEM_ENERGIA)
    r["estado_acesso"] = nu.estados(r.acesso_lo, r.acesso_hi, margem=MARGEM_ACESSO)
    r.to_parquet(out, index=False)
    comp = componentes(sorted(u.cd_sipra), pc.merge(pc, on="setor").query("cd_sipra_x < cd_sipra_y")[["cd_sipra_x", "cd_sipra_y"]].drop_duplicates().itertuples(index=False))
    novo = u.cd_sipra.map(comp)
    mapa = pd.crosstab(u.componente, novo)
    muda = int((mapa.gt(0).sum(axis=1) > 1).sum() + (mapa.gt(0).sum(axis=0) > 1).sum())
    print(f"setores tocados: {len(tocados)} | sem linha no Censo: {len(tocados - set(fx.setor15))}")
    for it in ("agua", "agua_proporcional", "energia", "acesso"):
        e = r[f"estado_{it}"]
        print(it, [int((e == k).sum()) for k in (0, 1, 2)])
    print(f"componentes antigas ou novas que se dividem ou se juntam com os pedaços limpos: {muda}")


if __name__ == "__main__":
    main(*sys.argv[1:7])
