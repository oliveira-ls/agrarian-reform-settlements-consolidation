"""Gate 2 of Article 3: acts of the agent census without literal anchor or with an error go to human reading.

Acts already in the human audit are not repeated. The remaining ones are split at random between the two readers
(seed SEMENTE), read by one reader each, and mixed with that reader's audit acts in random order, so the reader cannot
tell where an act comes from. Writes chave_extras.csv and leitura_final_<READER>.xlsx (same layout as the audit sheets).

Usage: python3 extras_humanos.py EXTRACAO.parquet CENSO.jsonl LEITURA_DIR LEITOR_A LEITOR_B
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sorteia_leitura import mascara, trecho  # same excerpt and masking used for the audit sheets

SEMENTE = 20261107


def main(extracao, censo, leitura_dir, la, lb):
    leitura_dir = Path(leitura_dir)
    d = pd.read_parquet(extracao)
    c = [json.loads(l) for l in open(censo, encoding="utf-8")]
    # linha_extracao in chave_auditoria is the position among the r1 acts outside unit names (sorteia_leitura), while the
    # census uses the Parquet row; linha_parquet makes both keys explicit
    ka = pd.read_csv(leitura_dir / "chave_auditoria.csv")
    ka["linha_parquet"] = d.index[d.r1 & d.consolid_fora_unidade][ka.linha_extracao]
    assert (d.loc[ka.linha_parquet, "xml"].values == ka.xml.values).all()
    ka.to_csv(leitura_dir / "chave_auditoria.csv", index=False)
    aud = set(ka[ka.auditoria].linha_parquet)
    alvo = sorted(l["linha_extracao"] for l in c if (l.get("erro") or not l.get("ancorado")) and l["linha_extracao"] not in aud)
    rng = np.random.default_rng(SEMENTE)
    rng.shuffle(alvo)
    metade = len(alvo) // 2
    k = pd.DataFrame({"linha_extracao": alvo, "leitor": [la] * metade + [lb] * (len(alvo) - metade)})
    k["id_leitura"] = [f"D{301 + i:03d}" for i in range(len(k))]
    k["linha_parquet"] = k.linha_extracao
    k.to_csv(leitura_dir / "chave_extras.csv", index=False)
    cont = {"cpf": 0, "rg": 0}
    for leitor in (la, lb):
        wb = load_workbook(leitura_dir / f"auditoria_atos_dou_{leitor.lower()}.xlsx")
        ws = wb["Atos"]
        linhas = [list(r) for r in ws.iter_rows(min_row=2, values_only=True)]
        for r in k[k.leitor == leitor].itertuples():
            a = d.loc[r.linha_extracao]
            ident = mascara((a.identifica + ". " + a.ementa).strip(". "), cont)
            linhas.append([r.id_leitura, a.pub_date, a.art_category, ident, mascara(trecho(a.texto), cont), None, None, None, None, None, a.pdf])
        ordem = rng.permutation(len(linhas))
        ws.delete_rows(2, ws.max_row)
        for i in ordem:
            ws.append(linhas[i])
        wb.save(leitura_dir / f"leitura_final_{leitor.lower()}.xlsx")
        print(f"{leitor}: {len(linhas)} atos ({len(linhas) - len(k[k.leitor == leitor])} da auditoria e {len(k[k.leitor == leitor])} extras)")
    print(f"extras: {len(k)} | mascarados cpf {cont['cpf']} rg {cont['rg']}")


if __name__ == "__main__":
    main(*sys.argv[1:6])
