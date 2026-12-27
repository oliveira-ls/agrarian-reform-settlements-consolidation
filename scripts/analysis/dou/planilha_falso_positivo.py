"""Blind review sheet for the false-positive audit registered in auditoria_falso_positivo.md.

Draws 40 acts, with seed 20261129, among the acts the model marked as deciding the consolidation of a named project
and that no person read (reference answer taken from the model). Writes the review sheet (no model answer) and,
apart, the key with the model answer.

Usage: python3 planilha_falso_positivo.py DOU_DIR SHEET_XLSX KEY_CSV
"""
import csv
import json
import random
import re
import sys
from pathlib import Path

import pyarrow.parquet as pq
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

import recuperacao_desvio as rd

SEMENTE, N = 20261129, 40
CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
LIMITE = 32000


def main(dou, planilha, chave):
    r = rd.referencia(Path(dou))
    pop = sorted(int(i) for i in r.index[(r.decide_consolidacao == "Sim") & ~r.humano.isin(["Sim", "Não"])])
    cen = {json.loads(l)["linha_extracao"]: json.loads(l) for l in open(f"{dou}/agente/censo_qwen.jsonl", encoding="utf-8")}
    amostra = random.Random(SEMENTE).sample(pop, N)
    t = pq.read_table(f"{dou}/dou_s01_amplo.parquet", columns=["pub_date", "identifica", "ementa", "texto", "art_type"]).to_pylist()

    wb = Workbook()
    ins = wb.active
    ins.title = "Instruções"
    for linha in [
        "Auditoria de falsos positivos da leitura dos atos do Diário Oficial (Artigo 3).",
        f"São {N} atos sorteados entre os {len(pop)} que o modelo marcou como decisão e que nenhuma pessoa leu.",
        "Para cada ato, leia o texto integral e responda na aba Leitura:",
        "1. O ato consolida, afasta, anula ou revoga a consolidação de projeto de assentamento nomeado? (Sim, Não ou Dúvida)",
        "2. Se sim, o efeito: consolida, afasta consolidação, anula ou revoga consolidação, ou outro.",
        "3. Se sim, o projeto e o município, como escritos no ato.",
        "4. Observação, se houver.",
        "Decide significa que a parte dispositiva do ato produz o efeito. Menção, considerando, relatório ou referência a ato anterior não decide.",
        "Prorrogar ou reabrir o prazo de uma resolução de consolidação anterior não decide a consolidação (exemplo 3 das instruções de leitura).",
        "A resposta do modelo não está nesta planilha, para a leitura ser independente.",
        "Texto acima de 32 mil caracteres foi cortado no limite da célula, com aviso no fim.",
    ]:
        ins.append([linha])
    ins.column_dimensions["A"].width = 150
    ws = wb.create_sheet("Leitura")
    ws.append(["id_amostra", "data", "tipo", "identificação", "ementa", "texto integral (CPF mascarado)",
               "Consolida, afasta, anula ou revoga a consolidação de projeto nomeado?", "Efeito", "Projeto e município", "Observação"])
    for c in ws[1]:
        c.font = Font(bold=True)
    val = DataValidation(type="list", formula1='"Sim,Não,Dúvida"', allow_blank=True)
    efe = DataValidation(type="list", formula1='"Consolida,Afasta consolidação,Anula ou revoga consolidação,Outro"', allow_blank=True)
    ws.add_data_validation(val)
    ws.add_data_validation(efe)
    chaves = []
    for i, k in enumerate(amostra, 1):
        a = t[k]
        texto = CPF.sub("[CPF]", a["texto"] or "")
        if len(texto) > LIMITE:
            texto = texto[:LIMITE] + " [texto cortado no limite da célula]"
        ident = f"FP{i:02d}"
        ws.append([ident, a["pub_date"], a["art_type"], CPF.sub("[CPF]", a["identifica"] or ""), CPF.sub("[CPF]", a["ementa"] or ""), texto, "", "", "", ""])
        val.add(f"G{i + 1}")
        efe.add(f"H{i + 1}")
        m = cen.get(k, {})
        chaves.append({"id_amostra": ident, "linha_extracao": k, "pub_date": a["pub_date"], "resposta_modelo": m.get("decide_consolidacao", ""),
                       "efeito_modelo": m.get("efeito", ""), "projetos_modelo": m.get("projetos", ""), "trecho_modelo": m.get("trecho_decisivo", "")})
    for col, w in {"A": 11, "B": 11, "C": 14, "D": 30, "E": 40, "F": 110, "G": 22, "H": 22, "I": 30, "J": 30}.items():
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
    print(json.dumps({"populacao": len(pop), "amostra": N, "semente": SEMENTE,
                      "anos": sorted({t[k]["pub_date"][-4:] for k in amostra}), "planilha": planilha}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
