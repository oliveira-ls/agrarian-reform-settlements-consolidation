"""Gate 2 of Article 3: redistribute the human reading among all readers (the article authors except its coordinator).

The 50 common acts are read by every reader. The other acts of the human reading (exclusive audit acts and acts without
anchor in the agent census) are split at random among the readers (seed SEMENTE) and read by one reader each. Inclusion
probabilities and weights are unchanged, because they depend on which act was drawn, not on who reads it.
Reads the rows already built in leitura_final_<A>.xlsx and leitura_final_<B>.xlsx and rewrites leitura_final_<R>.xlsx
for every reader, plus chave_leitores.csv.

Usage: python3 redistribui_leitores.py LEITURA_DIR LEITOR_ORIGEM_A LEITOR_ORIGEM_B LEITOR [LEITOR ...]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

SEMENTE = 20261108


def main(leitura_dir, oa, ob, *leitores):
    leitura_dir = Path(leitura_dir)
    linhas, cab = {}, None
    for o in (oa, ob):
        ws = load_workbook(leitura_dir / f"leitura_final_{o.lower()}.xlsx")["Atos"]
        cab = [c.value for c in ws[1]]
        for r in ws.iter_rows(min_row=2, values_only=True):
            linhas.setdefault(r[0], list(r))
    k = pd.read_csv(leitura_dir / "chave_auditoria.csv")
    comuns = sorted(k[k.auditoria & k.comum].id_leitura)
    resto = sorted(set(linhas) - set(comuns))
    rng = np.random.default_rng(SEMENTE)
    rng.shuffle(resto)
    dono = {i: leitores[j % len(leitores)] for j, i in enumerate(resto)}
    pd.DataFrame([{"id_leitura": i, "leitor": "todos" if i in comuns else dono[i]} for i in sorted(linhas)]).to_csv(
        leitura_dir / "chave_leitores.csv", index=False)
    for leitor in leitores:
        ids = comuns + [i for i in resto if dono[i] == leitor]
        ids = [ids[j] for j in rng.permutation(len(ids))]
        wb = load_workbook(leitura_dir / f"leitura_final_{oa.lower()}.xlsx")
        ws = wb["Atos"]
        ws.delete_rows(2, ws.max_row)
        for i in ids:
            ws.append(linhas[i])
        wb.save(leitura_dir / f"leitura_final_{leitor.lower()}.xlsx")
        print(f"{leitor}: {len(ids)} atos ({len(comuns)} comuns e {len(ids) - len(comuns)} só seus)")
    print(f"atos distintos: {len(linhas)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
