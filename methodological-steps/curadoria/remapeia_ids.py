"""Carries the map of numbers and the bindings over to a new extraction of the manuscript after a text change.

The old and the new lists of numbers (extrai_numeros.py) are aligned by the sequence of (section, number) with
difflib, so a number kept in place keeps its map row and its binding under the new id. New numbers get a map row with
the class of the extraction and no binding; numbers that left the text lose their binding, and both are printed for
review. Ids of the numbers written in words (A3-E...) are kept as they are.

Usage: python3 remapeia_ids.py NUMEROS_ANTIGO.csv NUMEROS_NOVO.csv MAPA.csv VINCULO.csv
(MAPA.csv and VINCULO.csv are rewritten in place; NUMEROS_NOVO.csv then replaces the old list)
"""
import csv
import difflib
import sys


def le(p):
    with open(p, newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


def grava(p, linhas, campos):
    with open(p, "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


antigo, novo, mapa_csv, vinculo_csv = sys.argv[1:5]
a, n = le(antigo), le(novo)
sm = difflib.SequenceMatcher(None, [(r["secao"], r["numero"]) for r in a], [(r["secao"], r["numero"]) for r in n], autojunk=False)
de_para = {}
for bl in sm.get_matching_blocks():
    for k in range(bl.size):
        de_para[a[bl.a + k]["id"]] = n[bl.b + k]["id"]

mapa = le(mapa_csv)
campos = list(mapa[0].keys())
por_id = {r["id"]: r for r in mapa}
novo_mapa = []
for r in n:
    velho = next((o for o, d in de_para.items() if d == r["id"]), None)
    base = dict(por_id[velho]) if velho else {c: "" for c in campos}
    base.update(id=r["id"], linha=r["linha"], secao=r["secao"], numero=r["numero"], contexto=r["contexto"])
    if not velho:
        base.update(classe=r["classe"], situacao="nao_calculado" if r["classe"] != "calculado" else "")
        print("novo", r["id"], r["linha"], r["numero"], r["contexto"][:80])
    novo_mapa.append(base)
grava(mapa_csv, novo_mapa, campos)

vin = le(vinculo_csv)
cv = list(vin[0].keys())
saida = []
for r in vin:
    if r["id"].startswith("A3-E") or r["id"].startswith("A4-E"):
        saida.append(r)
    elif r["id"] in de_para:
        saida.append(dict(r, id=de_para[r["id"]]))
    else:
        print("saiu do texto", r["id"], r["chave"][:60], r["nota"][:60])
saida.sort(key=lambda r: ("-E" in r["id"], r["id"]))
grava(vinculo_csv, saida, cv)
