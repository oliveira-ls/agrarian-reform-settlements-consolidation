"""Confusion matrix of the model reader against the human readers on the main answer (consolidation of a named project).

Acts read by the four readers (common) and acts read by one reader, pilot acts left out, split by whether the model's
answer had a literal anchor. On common acts the human answer is the readers' answer when all agree, and the act is
flagged otherwise. Uses the same inputs as concordancia_krippendorff.py.

Usage: python3 matriz_confusao.py PLANILHA.xlsx LEITURA_DIR CENSO.jsonl OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from conferencia_leitura import LEITORES, Q, ler_planilha


def main(planilha, leitura_dir, censo, saida):
    h = ler_planilha(planilha)
    ka = pd.read_csv(Path(leitura_dir) / "chave_auditoria.csv")
    ke = pd.read_csv(Path(leitura_dir) / "chave_extras.csv")
    chave = pd.concat([ka[["id_leitura", "linha_parquet"]], ke[["id_leitura", "linha_parquet"]]]).drop_duplicates("id_leitura")
    c = pd.DataFrame([json.loads(l) for l in open(censo, encoding="utf-8")]).rename(columns={"linha_extracao": "linha_parquet"})
    pil = set(pd.read_csv(Path(censo).parent / "piloto_lista.csv").linha_extracao)
    ag = chave.merge(c[["linha_parquet", "decide_consolidacao", "ancorado"]], on="linha_parquet")
    ag = ag[~ag.linha_parquet.isin(pil)].set_index("id_leitura")

    por_ato = h[h.leitor.isin(LEITORES)].groupby("ID")[Q].agg(list)
    linhas = []
    for i, resp in por_ato.items():
        if i not in ag.index:
            continue
        vals = [r for r in resp if r]
        grupo = "comum" if len(resp) >= 2 else ("unico_ancorado" if bool(ag.at[i, "ancorado"]) else "unico_sem_ancora")
        humano = vals[0] if vals and len(set(vals)) == 1 else "divergente"
        linhas.append({"ID": i, "grupo": grupo, "humano": humano, "modelo": ag.at[i, "decide_consolidacao"] or "sem resposta"})
    d = pd.DataFrame(linhas)
    res = {}
    for g, x in [("todos", d)] + list(d.groupby("grupo")):
        tab = pd.crosstab(x.modelo, x.humano)
        res[g] = {"atos": int(len(x)), "matriz_modelo_x_humano": {m: {k: int(v) for k, v in r.items()} for m, r in tab.iterrows()},
                  "acordo": int((x.modelo == x.humano).sum())}
    json.dump(res, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
