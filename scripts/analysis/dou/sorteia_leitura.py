"""Gate 2 of Article 3: stratified sample of the broad DOU extraction for human reading, one spreadsheet per reader.

Strata, sizes, seed and reader split follow desvio_amostra_estratificada.md. Writes, under OUT_DIR:
  chave_leitura.csv            sample key (act, stratum, inclusion weight, readers), kept with the author only
  leitura_atos_dou_<READER>.xlsx  one spreadsheet per reader, rows in random order, with drop-down answer columns
CPF and RG patterns found in the excerpts are masked and counted.

Usage: python3 sorteia_leitura.py EXTRACAO.parquet OUT_DIR LEITOR_A LEITOR_B
"""
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SEMENTE, N_PROX, N_DEMAIS, N_COMUM = 20261104, 200, 100, 50
UNIDADE = re.compile(r"(desenvolvimento|infraestrutura)\s+e\s+consolidacao|(divisao|coordenacao[- ]geral|diretoria|servico)\s+de\s+consolidacao")
PROX = re.compile(r"consolid\w*\W+(?:\w+\W+){0,6}?(?:projeto|assentamento|p\.?\s?a\.?\b)|(?:projeto|assentamento)\w*\W+(?:\w+\W+){0,6}?consolid")
CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}[-/]?\d{2}\b|\*{3}\.?\d{3}\.?\d{3}[-/]?\*{2}")
RG = re.compile(r"\b(?:rg|r\.g\.|identidade|siape|matr[ií]cula)\s*(?:n[ºo°.]*)?\s*[\d.\-x/]{4,}", re.I)
LISTAS = {"F": '"Sim,Não,Dúvida"', "G": '"Consolidação,Afastamento,Anulação,Revogação,Outro"',
          "H": '"Resolução do Comitê de Decisão Regional,Resolução do Conselho Diretor,Portaria de Superintendente,Outra portaria,Outra forma"'}


def chave(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def trecho(texto, raio=450):
    """Excerpt around the first 'consolid' that is not part of a unit name."""
    for m in re.finditer(r"consolid", texto, re.I):
        if not UNIDADE.search(chave(texto[max(0, m.start() - 50): m.start() + 15])):
            a, b = max(0, m.start() - raio), m.end() + raio
            return ("[...] " if a else "") + texto[a:b] + (" [...]" if b < len(texto) else "")
    return texto[: 2 * raio]


def mascara(s, cont):
    for nome, rx in (("cpf", CPF), ("rg", RG)):
        s, n = rx.subn("[mascarado]", s)
        cont[nome] += n
    return s


def planilha(linhas, out):
    wb = Workbook()
    ws = wb.active
    ws.title = "Como ler"
    for t in ["Leitura de atos do Diário Oficial da União sobre consolidação de projetos de assentamento", "",
              "Cada linha da aba Atos é um ato publicado na Seção 1 do DOU, com a identificação, a ementa, um trecho em torno da palavra que começa com \"consolid\" e o link da página do PDF. Leia o trecho e, se precisar, abra o PDF.",
              "Coluna F: o ato consolida, afasta, anula ou revoga a consolidação de um ou mais projetos de assentamento nomeados? Responda Sim, Não ou Dúvida. Menção genérica a consolidação (de normas, de dados, de uma política, a ação orçamentária \"Consolidação de Assentamentos Rurais\") é Não. Ato que só cita uma consolidação anterior, sem decidir nada sobre ela, também é Não, e vale anotar o ato citado na coluna J.",
              "Coluna G: quando a resposta for Sim, o efeito do ato. Coluna H: a forma do ato. Coluna I: os projetos nomeados, com município quando houver, separados por ponto e vírgula. Coluna J: observação livre.",
              "Não consulte o outro leitor durante a leitura. Uma parte dos atos é lida pelas duas pessoas, para medir a concordância."]:
        ws.append([t])
    ws.column_dimensions["A"].width = 150
    for r in ws.iter_rows():
        for c in r:
            c.alignment = Alignment(wrap_text=True)
            c.font = Font(name="Times New Roman", size=10, bold=(c.row == 1))
    ws = wb.create_sheet("Atos")
    ws.append(["ID", "Data de publicação", "Órgão", "Identificação e ementa", "Trecho", "É sobre consolidação de projeto nomeado?",
               "Efeito", "Forma do ato", "Projetos nomeados", "Observação", "Link do PDF"])
    for l in linhas:
        ws.append([ILLEGAL_CHARACTERS_RE.sub("", v) if isinstance(v, str) else v for v in l] + ["", "", "", "", ""][: 11 - len(l)])
    for c in ws[1]:
        c.font = Font(bold=True, name="Times New Roman", size=10)
        c.fill = PatternFill("solid", fgColor="D9D9D9")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.font = Font(name="Times New Roman", size=10)
    for col, w in zip("ABCDEFGHIJK", [9, 11, 28, 34, 90, 14, 16, 22, 28, 24, 30]):
        ws.column_dimensions[col].width = w
    for col, lista in LISTAS.items():
        dv = DataValidation(type="list", formula1=lista, allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{ws.max_row}")
    ws.freeze_panes = "B2"
    wb.save(out)


def main(extracao, saida, leitor_a, leitor_b):
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(extracao)
    u = d[d.r1 & d.consolid_fora_unidade].reset_index(drop=True)
    t = (u.identifica + " " + u.ementa + " " + u.texto).map(chave).map(lambda s: UNIDADE.sub(" ", s))
    u["estrato"] = np.where(t.map(lambda s: bool(PROX.search(s))), "proximo", "demais")
    rng = np.random.default_rng(SEMENTE)
    partes = []
    for est, n in (("proximo", N_PROX), ("demais", N_DEMAIS)):
        idx = u.index[u.estrato == est].to_numpy()
        sel = rng.choice(idx, size=n, replace=False)
        p = u.loc[sel].copy()
        p["peso"] = len(idx) / n
        p["comum"] = False
        p.loc[rng.choice(sel, size=N_COMUM // 2, replace=False), "comum"] = True
        partes.append(p)
    a = pd.concat(partes)
    resto = a.index[~a.comum].to_numpy()
    rng.shuffle(resto)
    a["leitores"] = "ambos"
    a.loc[resto[: len(resto) // 2], "leitores"] = leitor_a
    a.loc[resto[len(resto) // 2:], "leitores"] = leitor_b
    a = a.sample(frac=1, random_state=SEMENTE).reset_index().rename(columns={"index": "linha_extracao"})
    a["id_leitura"] = [f"D{i + 1:03d}" for i in range(len(a))]
    cont = {"cpf": 0, "rg": 0}
    a["trecho"] = a.texto.map(trecho).map(lambda s: mascara(s, cont))
    a["ident_ementa"] = (a.identifica + ". " + a.ementa).str.strip(". ").map(lambda s: mascara(s, cont))
    a[["id_leitura", "linha_extracao", "zip", "xml", "pub_date", "identifica", "estrato", "peso", "comum", "leitores"]].to_csv(
        saida / "chave_leitura.csv", index=False)
    for leitor in (leitor_a, leitor_b):
        s = a[a.leitores.isin([leitor, "ambos"])].sample(frac=1, random_state=SEMENTE + len(leitor))
        planilha([[r.id_leitura, r.pub_date, r.art_category, r.ident_ementa, r.trecho, "", "", "", "", "", r.pdf] for r in s.itertuples()],
                 saida / f"leitura_atos_dou_{chave(leitor)}.xlsx")
    print(f"universo {len(u)} | proximo {int((u.estrato == 'proximo').sum())} | demais {int((u.estrato == 'demais').sum())} | "
          f"amostra {len(a)} | por leitor {len(a[a.leitores.isin([leitor_a, 'ambos'])])} e {len(a[a.leitores.isin([leitor_b, 'ambos'])])} | "
          f"mascarados cpf {cont['cpf']} rg {cont['rg']}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
