"""Article 3, section 9 under the adopted vacancy bound (k = 1.48): copy of the project table whose main water columns
(agua_lo, agua_hi and estado_agua) take the values of the k = 1.48 variant, so that curvas_custo.py runs unchanged.

Usage: python3 tabela_k148.py TABELA_K.parquet OUT.parquet
"""
import sys

import pandas as pd


def main(tabela, saida):
    t = pd.read_parquet(tabela)
    for c in ("agua_lo", "agua_hi", "estado_agua"):
        t[c] = t[f"{c}_k1.48"]
    t.to_parquet(saida, index=False)


if __name__ == "__main__":
    main(*sys.argv[1:3])
