"""Article 3, narrowing step 1 applied to the real water data, after the registration and the coverage check.

For each k (1.48 main of the step, 1, 0.72 and 2.58 sensitivities, inf the pre-registered rule), the water interval
and state of every project, the median width and the state counts, overall and by legal class. Adds the columns to the
project table as agua_lo_k<k>, agua_hi_k<k> and estado_agua_k<k>.

Usage: python3 aplica_k.py PECAS.parquet SETOR_MALHA.parquet CENSO_DIR TABELA.parquet DIVISAO.csv SIPRA.csv OUT_TABELA.parquet OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "medidas"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import agua as ag
import nucleo21 as nu

KS = (1.48, 1.0, 0.72, 2.58, np.inf)


def main(pecas, setor_malha, censo, tabela, divisao, sipra, out_tab, out):
    u = pd.read_csv(divisao)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(pos.index) & (pc.dom > 0)]
    d_s = pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    c = Path(censo)
    tocados = set(pc.setor.str[:15])
    d1 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet", columns=["CD_setor", "V00001"])
    d2 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet", columns=["setor"] + ag.AGUA)
    fx = ag.faixas_censo(d1[d1.CD_setor.str[:15].isin(tocados)], d2[d2.setor.str[:15].isin(tocados)])
    t = pd.read_parquet(tabela).set_index("cd_sipra").loc[u.cd_sipra].reset_index()
    s = pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao"]).set_index("cd_sipra").loc[u.cd_sipra]
    v15 = pd.to_datetime(s.data_criacao, dayfirst=True).to_numpy() + np.timedelta64(0, "D")
    v15 = pd.to_datetime(v15) + pd.DateOffset(years=15)
    classe = np.where(v15 <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v15 <= pd.Timestamp(2026, 11, 3), "vencido_depois_2017", "antes_do_prazo"))
    # projects whose minimum purity is zero when every vacant dwelling of the tract is placed in the project (the
    # worst case of the pre-registered rule), so that their water interval is [0, 1] whatever the data
    res = {"pior_caso_vacancia": {"projetos": int(len(t)), "pureza_minima_zero": int((t.pureza_min_media == 0).sum())}}
    for k in KS:
        lo, hi = ag.intervalo_agua_k(pc, d_s, fx, len(u), pos, k)
        e = nu.estados(lo, hi)
        nome = "inf" if np.isinf(k) else str(k)
        t[f"agua_lo_k{nome}"], t[f"agua_hi_k{nome}"], t[f"estado_agua_k{nome}"] = lo, hi, e
        res[nome] = {"largura_mediana": round(float(np.nanmedian(hi - lo)), 4),
                     "estados": [int((e == j).sum()) for j in (0, 1, 2)],
                     "por_classe": {cl: [int(((e == j) & (classe == cl)).sum()) for j in (0, 1, 2)] for cl in sorted(set(classe))}}
    t.to_parquet(out_tab, index=False)
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:9])
