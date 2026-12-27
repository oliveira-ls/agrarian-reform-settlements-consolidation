"""Recall of the narrow rule with the reference set corrected by the false-positive audit.

Readings of the four border acts: strict (FP09, FP19, FP33 and FP37 as false positives), intermediate
(FP19 and FP37 false positives) and lenient (none). Reports the reference-set size, the registered recall and
the recall of the deviation for each reading, and the false discovery rate with the Clopper-Pearson interval.

Usage: python3 recuperacao_com_auditoria_fp.py DOU_DIR VEREDICTOS_CSV KEY_CSV
"""
import csv
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import beta

import recuperacao_desvio as rd

LEITURAS = {"estrita": {"FP09", "FP19", "FP33", "FP37"}, "intermediaria": {"FP19", "FP37"}, "leniente": set()}


def cp(k, n):
    return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))


def main(dou, veredictos, chave):
    dou = Path(dou)
    est = pd.read_parquet(dou / "estreita/regra_estreita.parquet")
    lig = pd.read_parquet(dou / "estreita/ligacoes.parquet")
    r = rd.referencia(dou)
    mant = set(est[est.estreita].linha_parquet)
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    novos = v[v.veredicto == "Ligar"]
    dev = set(ok.linha_parquet) | set(novos.linha_parquet)
    ch = {x["id_amostra"]: int(x["linha_extracao"]) for x in csv.DictReader(open(chave, encoding="utf-8"))}
    sim0 = set(r.index[r.ref == "Sim"])
    res = {"quatro_atos": {k: {"mantido": ch[k] in mant, "ligado_registrado": ch[k] in set(ok.linha_parquet), "ligado_desvio": ch[k] in dev}
                           for k in ("FP09", "FP19", "FP33", "FP37")}}
    for nome, fps in LEITURAS.items():
        sim = sim0 - {ch[k] for k in fps}
        n = len(sim)
        k_reg = len(sim & mant & set(ok.linha_parquet))
        k_dev = len(sim & mant & dev)
        res[nome] = {"falsos_positivos_amostra": len(fps), "fdr": len(fps) / 40, "fdr_ic95": cp(len(fps), 40),
                     "referencia": n, "recuperacao_registrada": rd.wilson(k_reg, n), "recuperacao_desvio": rd.wilson(k_dev, n)}
    res["original"] = {"referencia": len(sim0), "recuperacao_registrada": rd.wilson(len(sim0 & mant & set(ok.linha_parquet)), len(sim0)),
                       "recuperacao_desvio": rd.wilson(len(sim0 & mant & dev), len(sim0))}
    print(json.dumps(res, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:4])
