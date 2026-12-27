"""Article 3, acts of the broad extraction that extend the deadline of an earlier consolidation.

The rule below was fixed and committed before it was run, from the wording of the boundary cases of the two blind
false-negative audits (resolutions of a regional decision council that extend the deadline of earlier consolidation
resolutions to conclude the titling, the destination of remaining assets and other pending items). It is not tuned to
any count.

Corpus: the acts of the broad extraction (dou_s01_amplo.parquet), every act of INCRA or not, from 2002 to 2026.
An act is counted when its full text, in lower case, holds both
  1. an extension of a deadline: a word starting with "prorrog" followed by "prazo" within the same sentence and at
     most 200 characters, or "prazo" followed by a word starting with "prorrog" in the same way; and
  2. a reference to an earlier consolidation resolution: "resolução" or "resoluções" followed by "consolidação" within
     the same sentence and at most 200 characters.
Sentence means no full stop between the two words. The count is by publication year, with the acts from 2005 on
apart, and the list of matched acts (row of the extraction, date and identification) is written for reading.

Usage: python3 prorrogacoes_consolidacao.py DOU_S01_AMPLO.parquet OUT.json
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

PRORROGA = [re.compile(r"prorrog[^.]{0,200}?prazo"), re.compile(r"prazo[^.]{0,200}?prorrog")]
RESOLUCAO = re.compile(r"resoluç(?:ão|ões)[^.]{0,200}?consolidação")


def casa(texto):
    t = (texto or "").lower()
    return any(p.search(t) for p in PRORROGA) and bool(RESOLUCAO.search(t))


def main(amplo, saida):
    a = pd.read_parquet(amplo, columns=["pub_date", "identifica", "texto"]).reset_index(names="linha_extracao")
    m = a[a.texto.map(casa)].copy()
    m["ano"] = pd.to_datetime(m.pub_date, dayfirst=True).dt.year
    res = {"atos_lidos": int(len(a)), "atos": int(len(m)), "de_2005_em_diante": int((m.ano >= 2005).sum()),
           "por_ano": {int(k): int(v) for k, v in m.ano.value_counts().sort_index().items()},
           "lista": m[["linha_extracao", "pub_date", "identifica"]].to_dict("records")}
    Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "lista"}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
