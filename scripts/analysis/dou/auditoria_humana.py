"""Gate 2 of Article 3: human audit subsample of the agent census, drawn from the 300 acts already sampled.

Each reader reads the 50 common acts plus 25 exclusive acts drawn from their own exclusive set, with proportional
allocation by stratum and seed SEMENTE. Writes chave_auditoria.csv (act, stratum, readers, inclusion probability in the
audit, weight) and one spreadsheet per reader with the selected rows, in the same layout used to build the forms.

Usage: python3 auditoria_humana.py LEITURA_DIR LEITOR_A LEITOR_B
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

SEMENTE, N_EXCL = 20261106, 25
N_UNIVERSO = {"proximo": 676, "demais": 957}


def main(leitura_dir, la, lb):
    leitura_dir = Path(leitura_dir)
    k = pd.read_csv(leitura_dir / "chave_leitura.csv")
    rng = np.random.default_rng(SEMENTE)
    k["auditoria"] = k.comum
    for leitor in (la, lb):
        ex = k[(k.leitores == leitor) & ~k.comum]
        prop = ex.estrato.value_counts(normalize=True)
        cotas = (prop * N_EXCL).round().astype(int)
        cotas[cotas.idxmax()] += N_EXCL - cotas.sum()
        for est, q in cotas.items():
            k.loc[rng.choice(ex.index[ex.estrato == est], q, replace=False), "auditoria"] = True
    # inclusion probability in the audit: P(in the 300) x P(common or selected among the exclusive of the stratum)
    for est in ("proximo", "demais"):
        s = k.estrato == est
        n_s, m_s = s.sum(), (s & ~k.comum).sum()
        c_s, e_s = (s & k.comum).sum(), (s & ~k.comum & k.auditoria).sum()
        p_300 = n_s / N_UNIVERSO[est]
        k.loc[s, "pi_auditoria"] = p_300 * (c_s / n_s + (1 - c_s / n_s) * e_s / m_s)
    k["peso_auditoria"] = np.where(k.auditoria, 1 / k.pi_auditoria, np.nan)
    k.to_csv(leitura_dir / "chave_auditoria.csv", index=False)
    for leitor in (la, lb):
        ids = set(k[k.auditoria & k.leitores.isin([leitor, "ambos"])].id_leitura)
        wb = load_workbook(leitura_dir / f"leitura_atos_dou_{leitor.lower()}.xlsx")
        ws = wb["Atos"]
        for r in range(ws.max_row, 1, -1):
            if ws.cell(r, 1).value not in ids:
                ws.delete_rows(r)
        wb.save(leitura_dir / f"auditoria_atos_dou_{leitor.lower()}.xlsx")
        print(f"{leitor}: {ws.max_row - 1} atos na auditoria")
    print(k[k.auditoria].groupby(["estrato", "leitores"]).size().to_string())


if __name__ == "__main__":
    main(*sys.argv[1:4])
