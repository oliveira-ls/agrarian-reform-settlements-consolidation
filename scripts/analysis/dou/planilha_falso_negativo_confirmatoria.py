"""Confirmatory stratified sample for the false-negative audit, registered in auditoria_falso_negativo.md.

Strata: origin (INCRA category or not) x period (2005-2012, 2013-2020, 2021-2026). Target per stratum in both samples
together = round(120 x population share); the second sample draws target minus first-sample count (zero if already above),
total adjusted to 60 in the stratum with the largest deficit. Simple random draw within stratum, seed 20261128.
Writes the blind review sheet and, apart, the key with the model answer and the stratum.

Usage: python3 planilha_falso_negativo_confirmatoria.py DOU_DIR FIRST_KEY_CSV SHEET_XLSX KEY_CSV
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

SEMENTE, TOTAL, N2 = 20261128, 120, 60
CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
LIMITE = 32000


def periodo(a):
    return "2005-2012" if a <= 2012 else ("2013-2020" if a <= 2020 else "2021-2026")


def main(dou, chave1, planilha, chave2):
    cen = [json.loads(l) for l in open(f"{dou}/agente/censo_qwen.jsonl", encoding="utf-8")]
    hum = set()
    for f in ("chave_leitura", "chave_auditoria", "chave_extras", "chave_leitores"):
        for r in csv.DictReader(open(f"{dou}/leitura/{f}.csv", encoding="utf-8")):
            if r.get("linha_extracao"):
                hum.add(int(r["linha_extracao"]))
    t = pq.read_table(f"{dou}/dou_s01_amplo.parquet", columns=["pub_date", "identifica", "ementa", "texto", "art_type", "orgao_incra"]).to_pylist()
    pop = sorted((c for c in cen if c.get("decide_consolidacao") != "Sim" and c["linha_extracao"] not in hum
                  and int(c["pub_date"][-4:]) >= 2005), key=lambda c: c["linha_extracao"])
    estr = lambda c: ("INCRA" if t[c["linha_extracao"]]["orgao_incra"] else "outro orgao", periodo(int(c["pub_date"][-4:])))
    primeira = {int(r["linha_extracao"]) for r in csv.DictReader(open(chave1, encoding="utf-8"))}
    grupos = {}
    for c in pop:
        grupos.setdefault(estr(c), []).append(c)
    alvo = {k: round(TOTAL * len(v) / len(pop)) for k, v in grupos.items()}
    ja = {k: sum(1 for c in v if c["linha_extracao"] in primeira) for k, v in grupos.items()}
    falta = {k: max(0, alvo[k] - ja[k]) for k in grupos}
    maior = max(falta, key=lambda k: falta[k])
    falta[maior] += N2 - sum(falta.values())
    rng = random.Random(SEMENTE)
    amostra = []
    for k in sorted(grupos):
        livres = [c for c in grupos[k] if c["linha_extracao"] not in primeira]
        amostra += [(k, c) for c in rng.sample(livres, falta[k])]
    rng.shuffle(amostra)

    wb = Workbook()
    ins = wb.active
    ins.title = "Instruções"
    for linha in [
        "Amostra confirmatória da auditoria de falsos negativos da leitura dos atos do Diário Oficial (Artigo 3).",
        f"São {N2} atos novos, sorteados por estrato de órgão e período entre os {len(pop)} que só o modelo leu, publicados depois de 2004, sem repetir os 60 da primeira amostra.",
        "Para cada ato, leia o texto integral e responda na aba Leitura:",
        "1. O ato decide a consolidação ou a emancipação de projeto de assentamento nomeado? (Sim, Não ou Dúvida)",
        "2. Se sim, o efeito: consolida, emancipa, anula ou revoga consolidação, afasta consolidação, ou outro.",
        "3. Se sim, o projeto e o município, como escritos no ato.",
        "4. Observação, se houver.",
        "Decide significa que a parte dispositiva do ato produz o efeito. Menção, considerando, relatório ou referência a ato anterior não decide.",
        "Prorrogar o prazo de uma resolução de consolidação anterior não decide a consolidação (exemplo 3 das instruções de leitura). Anote na observação.",
        "A resposta do modelo não está nesta planilha, para a leitura ser independente.",
        "Texto acima de 32 mil caracteres foi cortado no limite da célula, com aviso no fim.",
    ]:
        ins.append([linha])
    ins.column_dimensions["A"].width = 150
    ws = wb.create_sheet("Leitura")
    ws.append(["id_amostra", "data", "tipo", "identificação", "ementa", "texto integral (CPF mascarado)",
               "Decide consolidação ou emancipação de projeto nomeado?", "Efeito", "Projeto e município", "Observação"])
    for c in ws[1]:
        c.font = Font(bold=True)
    val = DataValidation(type="list", formula1='"Sim,Não,Dúvida"', allow_blank=True)
    efe = DataValidation(type="list", formula1='"Consolida,Emancipa,Anula ou revoga consolidação,Afasta consolidação,Outro"', allow_blank=True)
    ws.add_data_validation(val)
    ws.add_data_validation(efe)
    chaves = []
    for i, (k, c) in enumerate(amostra, 1):
        a = t[c["linha_extracao"]]
        texto = CPF.sub("[CPF]", a["texto"] or "")
        if len(texto) > LIMITE:
            texto = texto[:LIMITE] + " [texto cortado no limite da célula]"
        ident = f"FC{i:02d}"
        ws.append([ident, a["pub_date"], a["art_type"], CPF.sub("[CPF]", a["identifica"] or ""), CPF.sub("[CPF]", a["ementa"] or ""), texto, "", "", "", ""])
        val.add(f"G{i + 1}")
        efe.add(f"H{i + 1}")
        chaves.append({"id_amostra": ident, "linha_extracao": c["linha_extracao"], "estrato_orgao": k[0], "estrato_periodo": k[1],
                       "pub_date": a["pub_date"], "resposta_modelo": c.get("decide_consolidacao", "sem resposta"),
                       "efeito_modelo": c.get("efeito", ""), "trecho_modelo": c.get("trecho_decisivo", "")})
    for col, w in {"A": 11, "B": 11, "C": 14, "D": 30, "E": 40, "F": 110, "G": 22, "H": 22, "I": 30, "J": 30}.items():
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    wb.save(planilha)
    with open(chave2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(chaves[0]))
        w.writeheader()
        w.writerows(chaves)
    print(json.dumps({"estratos": {f"{k[0]} {k[1]}": {"populacao": len(grupos[k]), "alvo_120": alvo[k], "primeira": ja[k], "segunda": falta[k]}
                                    for k in sorted(grupos)}, "segunda_total": len(amostra)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
