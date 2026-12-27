"""Deviation of 27 Nov 2026: vocabulary check of the broad DOU extraction for settlement emancipation.

The broad rule R1 of extrai_dou_amplo.py keeps an act only when it contains "consolid" and "assentamento".
An act that emancipates a settlement project without the word "consolid" would be missed. This script streams
the same monthly zips and keeps the acts that satisfy

  R3  contains "emancip" and "assentamento", and the act is from INCRA (artCategory or text mentions
      "colonizacao e reforma agraria" or the word "incra"),

and flags whether each kept act was already kept by R1. Parsing, cleaning and grouping are imported from
extrai_dou_amplo.py so that both scans read the collection in the same way.

Usage: python3 extrai_dou_emancipacao.py DOU_S01_DIR OUT_DIR [WORKERS]
"""
import io
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from extrai_dou_amplo import INCRA, artigo, chave, colecoes, limpa

CAMPOS = ["zip", "xml", "id", "pub_date", "art_type", "art_category", "identifica", "ementa", "texto", "r1", "r3", "orgao_incra"]


def processa(caminhos):
    dados = b"".join(Path(p).read_bytes() for p in caminhos) if len(caminhos) > 1 else None
    z = zipfile.ZipFile(io.BytesIO(dados) if dados else caminhos[0])
    nome = Path(caminhos[0]).name
    linhas, lidos, falhas = [], 0, 0
    for info in z.infolist():
        if not info.filename.lower().endswith(".xml"):
            continue
        lidos += 1
        try:
            r = artigo(z.read(info))
        except Exception:
            r = None
        if r is None:
            falhas += 1
            continue
        at, ident, ementa, texto = r
        tl = limpa(texto)
        k = chave(" ".join([ident, ementa, tl]))
        if "emancip" not in k or "assentamento" not in k:
            continue
        cat = at.get("artCategory", "")
        orgao = bool(INCRA.search(chave(cat)))
        if not (orgao or INCRA.search(k)):
            continue
        r1 = "consolid" in k
        linhas.append([nome, info.filename, at.get("id", ""), at.get("pubDate", ""), at.get("artType", ""), cat,
                       limpa(ident), limpa(ementa), tl, r1, True, orgao])
    return nome, linhas, {"zip": nome, "xml_lidos": lidos, "falhas_parse": falhas, "mantidos": len(linhas)}


def main(raiz, saida, workers=12):
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    esquema = pa.schema([(c, pa.bool_() if c in ("r1", "r3", "orgao_incra") else pa.string()) for c in CAMPOS])
    w = pq.ParquetWriter(saida / "dou_s01_emancipacao.parquet", esquema, compression="zstd")
    contagens, total = [], 0
    with ProcessPoolExecutor(int(workers)) as ex:
        fut = [ex.submit(processa, c) for c in colecoes(raiz)]
        for f in as_completed(fut):
            nome, linhas, cont = f.result()
            contagens.append(cont)
            if linhas:
                w.write_table(pa.Table.from_pylist([dict(zip(CAMPOS, l)) for l in linhas], esquema))
            total += cont["mantidos"]
            print(f"{nome}: lidos {cont['xml_lidos']}, mantidos {cont['mantidos']} | total {total}", flush=True)
    w.close()
    contagens.sort(key=lambda c: c["zip"])
    (saida / "dou_s01_emancipacao_contagens.json").write_text(json.dumps(contagens, ensure_ascii=False, indent=1))
    print(f"fim: {len(contagens)} colecoes, {sum(c['xml_lidos'] for c in contagens)} xml, {total} mantidos", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
