"""Checks each number of the manuscript against the output it is bound to.

The binding file has one row per number id: arquivo (path relative to the repository root), chave (JSON path such as
`a.b[0].c`, for a CSV `col=valor&col2=valor|coluna`, with `|#` for the count of filtered rows, `|#coluna` for the count of its distinct values and `|+coluna` for its sum (the same for a JSON list of objects or a JSONL file, values compared as text), or a derived number `=v("a.b")-v("a.c")` over keys of the same
file; arquivo git:REV:PATH reads PATH at a commit of the repository, with REV AUD for the audit branch), transformacao (empty, pct for times 100, neg, mil for divided
by 1,000, or a Python expression in x such as `x*100` or `1-x`), situacao (vinculado, lacuna or sem_fonte) and nota.
A bound number hits when the output value, transformed and rounded to the decimals printed, equals the number printed.

Usage: python3 confere_numeros.py MAPA.csv VINCULO.csv RAIZ_REPOSITORIO [RELATORIO.csv]
"""
import csv
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

mapa_csv, vinculo_csv, raiz = sys.argv[1:4]
relatorio = sys.argv[4] if len(sys.argv) > 4 else None
raiz = Path(raiz)
cache = {}


def texto(arq):
    """Content of a bound file. git:REV:PATH reads PATH at commit REV of the repository at RAIZ_REPOSITORIO, so outputs
    kept in other branches need no checkout. REV AUD stands for the audit branch, origin/auditoria-lotes unless the
    environment variable AUD_REV names another revision."""
    if arq.startswith("git:"):
        rev, caminho = arq[4:].split(":", 1)
        rev = os.environ.get("AUD_REV", "origin/auditoria-lotes") if rev == "AUD" else rev
        return subprocess.run(["git", "-C", str(raiz), "show", f"{rev}:{caminho}"], capture_output=True, check=True).stdout.decode("utf-8")
    return (raiz / arq).read_text(encoding="utf-8")


def carrega(arq):
    if arq not in cache:
        sufixo = Path(arq.split(":")[-1]).suffix
        t = texto(arq)
        if sufixo == ".json":
            cache[arq] = json.loads(t)
        elif sufixo == ".jsonl":
            cache[arq] = [json.loads(l) for l in t.splitlines() if l.strip()]
        else:
            cache[arq] = list(csv.DictReader(io.StringIO(t, newline="")))
    return cache[arq]


def valor(arq, chave):
    if chave.startswith("="):
        # derived number: expression over keys of the same file, e.g. =v("a.b")-v("a.c")
        # v("arquivo::chave") reads a key of another file
        return float(eval(chave[1:], {}, {"v": lambda k: valor(*k.split("::", 1)) if "::" in k else valor(arq, k)}))
    obj = carrega(arq)
    if "@" in chave and "|" in chave:
        # a list nested in an object: PATH@FILTER|COLUMN filters the list found at PATH
        caminho, chave = chave.split("@", 1)
        obj = navega(obj, caminho)
    if isinstance(obj, list) and chave == "|#":
        return float(len(obj))
    if isinstance(obj, list) and obj and isinstance(obj[0], dict) and "|" in chave:
        filtro, col = chave.rsplit("|", 1)
        linhas = obj
        for cond in filter(None, filtro.split("&")):
            k, v = cond.split("=", 1)
            linhas = [r for r in linhas if str(r.get(k)) == v]
        if col.startswith("#"):
            # count of rows (#) or of distinct values of a column (#coluna) among the filtered rows
            return float(len({str(r[col[1:]]) for r in linhas}) if col[1:] else len(linhas))
        if col.startswith("+"):
            return float(sum(float(r[col[1:]]) for r in linhas))
        if len(linhas) != 1:
            raise ValueError(f"{len(linhas)} linhas para {filtro}")
        return float(linhas[0][col])
    return float(navega(obj, chave))


def navega(obj, chave):
    # keys with dots go quoted in brackets, e.g. ["1.48"].por_classe
    for parte in re.findall(r'\["[^"]+"\]|\[\d+\]|[^.\[\]]+', chave):
        obj = obj[parte[2:-2]] if parte.startswith('["') else obj[int(parte[1:-1])] if parte.startswith("[") else obj[parte]
    return obj


def transforma(x, t):
    if not t:
        return x
    return {"pct": lambda v: v * 100, "neg": lambda v: -v, "mil": lambda v: v / 1000}.get(t, lambda v: eval(t, {}, {"x": v}))(x)


mapa = {r["id"]: r for r in csv.DictReader(open(mapa_csv, newline="", encoding="utf-8"))}
# numbers written in words, listed by hand next to the map: id, linha, numero (value as a decimal), tolerancia, contexto
extenso = Path(mapa_csv).with_name(Path(mapa_csv).name.replace("mapa_numeros", "extenso"))
if extenso.exists():
    mapa.update({r["id"]: r for r in csv.DictReader(open(extenso, newline="", encoding="utf-8"))})
# unrounded values recovered for the ambiguous cases: id, exato (in the units of the bound output), origem
exatos_csv = Path(mapa_csv).with_name("valores_exatos.csv")
exatos = {r["id"]: float(r["exato"]) for r in csv.DictReader(open(exatos_csv, newline="", encoding="utf-8"))} if exatos_csv.exists() else {}
linhas_rel, cont = [], {"acerto": 0, "erro": 0, "ambiguo": 0, "falha_leitura": 0, "lacuna": 0, "sem_fonte": 0}
for v in csv.DictReader(open(vinculo_csv, newline="", encoding="utf-8")):
    m = mapa[v["id"]]
    impresso = float(m["numero"].replace(",", "").replace("\\%", "").replace("%", ""))
    casas = len(m["numero"].replace("\\%", "").replace("%", "").split(".")[1]) if "." in m["numero"] else 0
    res, obtido = v["situacao"], ""
    if v["situacao"] == "vinculado":
        try:
            x = transforma(valor(v["arquivo"], v["chave"]), v["transformacao"])
            obtido = f"{x:.{casas}f}"
            tol = float(m["tolerancia"]) if m.get("tolerancia") else 0.5 * 10 ** -casas
            res = "acerto" if abs((x if m.get("tolerancia") else round(x, casas)) - impresso) < tol + 1e-9 else "erro"
            # a value stored already rounded that sits on the half step of the printed precision cannot tell
            # which way the exact value rounds, so it is reported apart and needs the unrounded value
            meio = abs(x) * 10 ** casas
            if not m.get("tolerancia") and abs(meio - int(meio) - 0.5) < 1e-6:
                res = "ambiguo"
                if v["id"] in exatos:
                    x = transforma(exatos[v["id"]], v["transformacao"])
                    obtido = f"{x:.{casas}f}"
                    res = "acerto" if abs(round(x, casas) - impresso) < tol + 1e-9 else "erro"
        except Exception as e:  # noqa: BLE001
            res, obtido = "falha_leitura", str(e)[:80]
    cont[res] = cont.get(res, 0) + 1
    linhas_rel.append([v["id"], m["numero"], obtido, res, v["arquivo"], v["chave"]])
if relatorio:
    with open(relatorio, "w", newline="", encoding="utf-8") as g:
        w = csv.writer(g)
        w.writerow(["id", "impresso", "obtido", "resultado", "arquivo", "chave"])
        w.writerows(linhas_rel)
for l in linhas_rel:
    if l[3] in ("erro", "falha_leitura", "ambiguo"):
        print("  ", *l[:4], l[4], l[5])
print(cont)
