"""Article 3, gate 2: acts of the broad DOU extraction that recognize a project created by a state or a municipality
and limit the recognition "tao-somente" to access to PRONAF, counted among the candidate acts read by the model.

An act carries the clause when its text contains "Reconhecer o Projeto" and "tao-somente" (with or without the accent
and the hyphen). Counts these acts, those among the candidates of the recorded reading (censo_qwen.jsonl), those whose
text also names PRONAF, and the answers of the model reader for them. Writes counts only, no act text.

Usage: python3 clausula_pronaf.py DOU_S01_AMPLO.parquet CENSO_QWEN.jsonl OUT.json
"""
import json
import sys

import pandas as pd


def main(extracao, censo, out):
    d = pd.read_parquet(extracao, columns=["texto"]).reset_index(drop=True)
    t = d.texto.fillna("")
    clausula = t.str.contains(r"Reconhecer o Projeto", case=False) & t.str.contains(r"t[ãa]o[- ]somente", case=False)
    c = pd.DataFrame([json.loads(l) for l in open(censo, encoding="utf-8")])
    x = c[c.linha_extracao.isin(set(clausula[clausula].index))]
    res = {"atos_candidatos": int(c.linha_extracao.nunique()),
           "atos_com_clausula_na_extracao": int(clausula.sum()),
           "atos_com_clausula_entre_candidatos": int(len(x)),
           "destes_citam_pronaf": int(t[x.linha_extracao].str.contains("PRONAF", case=False).sum()),
           "resposta_do_modelo": {k: int(v) for k, v in x.decide_consolidacao.value_counts().items()}}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
