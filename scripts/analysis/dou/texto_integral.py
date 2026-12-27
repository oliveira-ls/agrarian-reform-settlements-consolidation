"""Gate 2 of Article 3: replace the excerpt column of every reader sheet by the act text, so the reading does not depend on
the PDF link.

Acts up to LIMITE characters go in full. Longer acts (budget annexes, TCU minutes) keep every passage around a
'consolid' that is not part of a unit name, with RAIO characters on each side, merged when they overlap and capped at
LIMITE. CPF, RG, Siape and registration numbers are masked as in the first excerpt. Rewrites leitura_final_<R>.xlsx in
place and checks that each row still matches its act by publication date.

Usage: python3 texto_integral.py DOU_AMPLO.parquet LEITURA_DIR LEITOR [LEITOR ...]
"""
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sorteia_leitura import UNIDADE, chave, mascara

LIMITE, RAIO = 32000, 700  # xlsx cell limit is 32767 characters
CABECALHO = "Texto do ato (completo, ou os trechos com \"consolid\" quando o ato é longo)"


def texto_leitura(texto):
    if len(texto) <= LIMITE:
        return texto
    janelas = []
    for m in re.finditer(r"consolid", texto, re.I):
        if UNIDADE.search(chave(texto[max(0, m.start() - 50): m.start() + 15])):
            continue
        a, b = max(0, m.start() - RAIO), min(len(texto), m.end() + RAIO)
        if janelas and a <= janelas[-1][1]:
            janelas[-1][1] = b
        else:
            janelas.append([a, b])
    if not janelas:
        return texto[:LIMITE] + " [...]"
    partes = [("[...] " if a else "") + texto[a:b] for a, b in janelas]
    s = " ".join(partes) + (" [...]" if janelas[-1][1] < len(texto) else "")
    return s[:LIMITE] + (" [...]" if len(s) > LIMITE else "")


def main(dou, leitura_dir, *leitores):
    leitura_dir = Path(leitura_dir)
    d = pd.read_parquet(dou, columns=["pub_date", "texto"]).reset_index(drop=True)
    k = pd.concat([pd.read_csv(leitura_dir / "chave_auditoria.csv").query("auditoria")[["id_leitura", "linha_parquet"]],
                   pd.read_csv(leitura_dir / "chave_extras.csv", usecols=["id_leitura", "linha_parquet"])]).set_index("id_leitura").linha_parquet
    assert k.index.is_unique and k.is_unique
    cont, n_long = Counter(), set()
    for leitor in leitores:
        caminho = leitura_dir / f"leitura_final_{leitor.lower()}.xlsx"
        wb = load_workbook(caminho)
        ws = wb["Atos"]
        assert ws.cell(1, 5).value.startswith(("Trecho", "Texto do ato")), ws.cell(1, 5).value
        ws.cell(1, 5).value = CABECALHO
        for row in ws.iter_rows(min_row=2):
            i = row[0].value
            if not i:
                continue
            ato = d.loc[int(k[i])]
            assert ato.pub_date == row[1].value, (i, ato.pub_date, row[1].value)
            if len(ato.texto) > LIMITE:
                n_long.add(i)
            row[4].value = ILLEGAL_CHARACTERS_RE.sub("", mascara(texto_leitura(ato.texto), cont))
        wb.save(caminho)
        print(f"{leitor}: {ws.max_row - 1} atos")
    print(f"atos longos com trechos: {len(n_long)} | mascarados: {dict(cont)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
