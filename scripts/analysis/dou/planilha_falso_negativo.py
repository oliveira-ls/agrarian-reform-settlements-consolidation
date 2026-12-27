"""Blind review sheet for the false-negative audit registered in auditoria_falso_negativo.md.

Draws 60 acts, with seed 20261127, among the acts read only by the model, not marked by it as deciding the
consolidation of a named project and published after 2004. Writes the review sheet (no model answer) and, apart,
the key with the model answer.

Usage: python3 planilha_falso_negativo.py DOU_DIR SHEET_XLSX KEY_CSV
"""
import csv
import json
import random
import re
import sys

import pyarrow.parquet as pq
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

SEMENTE, N = 20261127, 60
CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
LIMITE = 32000


def main(dou, planilha, chave):
    cen = [json.loads(l) for l in open(f"{dou}/agente/censo_qwen.jsonl", encoding="utf-8")]
    hum = set()
    for f in ("chave_leitura", "chave_auditoria", "chave_extras", "chave_leitores"):
        for r in csv.DictReader(open(f"{dou}/leitura/{f}.csv", encoding="utf-8")):
            if r.get("linha_extracao"):
                hum.add(int(r["linha_extracao"]))
    pop = sorted((c for c in cen if c.get("decide_consolidacao") != "Sim" and c["linha_extracao"] not in hum
                  and int(c["pub_date"][-4:]) >= 2005), key=lambda c: c["linha_extracao"])
    amostra = random.Random(SEMENTE).sample(pop, N)
    t = pq.read_table(f"{dou}/dou_s01_amplo.parquet", columns=["pub_date", "identifica", "ementa", "texto", "art_type", "xml"]).to_pylist()

    wb = Workbook()
    ins = wb.active
    ins.title = "Instruções"
    for linha in [
        "Auditoria de falsos negativos da leitura dos atos do Diário Oficial (Artigo 3).",
        f"São {N} atos sorteados entre os {len(pop)} que só o modelo leu, publicados depois de 2004, e que ele não marcou como decisão de consolidação.",
        "Para cada ato, leia o texto integral e responda na aba Leitura:",
        "1. O ato decide a consolidação ou a emancipação de projeto de assentamento nomeado? (Sim, Não ou Dúvida)",
        "2. Se sim, o efeito: consolida, emancipa, anula ou revoga consolidação, afasta consolidação, ou outro.",
        "3. Se sim, o projeto e o município, como escritos no ato.",
        "4. Observação, se houver.",
        "Decide significa que a parte dispositiva do ato produz o efeito. Menção, considerando, relatório ou referência a ato anterior não decide.",
        "A resposta do modelo não está nesta planilha, para a leitura ser independente.",
        "Texto acima de 32 mil caracteres foi cortado no limite da célula, com aviso no fim.",
    ]:
        ins.append([linha])
    ins.column_dimensions["A"].width = 140

    ws = wb.create_sheet("Leitura")
    cab = ["id_amostra", "data", "tipo", "identificação", "ementa", "texto integral (CPF mascarado)",
           "Decide consolidação ou emancipação de projeto nomeado?", "Efeito", "Projeto e município", "Observação"]
    ws.append(cab)
    for c in ws[1]:
        c.font = Font(bold=True)
    val = DataValidation(type="list", formula1='"Sim,Não,Dúvida"', allow_blank=True)
    efe = DataValidation(type="list", formula1='"Consolida,Emancipa,Anula ou revoga consolidação,Afasta consolidação,Outro"', allow_blank=True)
    ws.add_data_validation(val)
    ws.add_data_validation(efe)
    chaves = []
    for i, c in enumerate(amostra, 1):
        a = t[c["linha_extracao"]]
        texto = CPF.sub("[CPF]", a["texto"] or "")
        if len(texto) > LIMITE:
            texto = texto[:LIMITE] + " [texto cortado no limite da célula]"
        ident = f"FN{i:02d}"
        ws.append([ident, a["pub_date"], a["art_type"], CPF.sub("[CPF]", a["identifica"] or ""), CPF.sub("[CPF]", a["ementa"] or ""), texto, "", "", "", ""])
        val.add(f"G{i + 1}")
        efe.add(f"H{i + 1}")
        chaves.append({"id_amostra": ident, "linha_extracao": c["linha_extracao"], "xml": a["xml"], "pub_date": a["pub_date"],
                       "resposta_modelo": c.get("decide_consolidacao", "sem resposta"), "efeito_modelo": c.get("efeito", ""),
                       "trecho_modelo": c.get("trecho_decisivo", "")})
    larg = {"A": 11, "B": 11, "C": 14, "D": 30, "E": 40, "F": 110, "G": 22, "H": 22, "I": 30, "J": 30}
    for col, w in larg.items():
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    wb.save(planilha)
    with open(chave, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(chaves[0]))
        w.writeheader()
        w.writerows(chaves)
    print(json.dumps({"populacao": len(pop), "amostra": N, "semente": SEMENTE, "planilha": planilha, "chave": chave}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
