"""Gate 2 of Article 3 protocol 2.1: broad, recall-oriented extraction of DOU Section 1 acts (open XML, 2002 onwards).

Streams every monthly zip of the central DOU collection (split volumes are concatenated in order), parses each
article XML and keeps the article when the normalized text (HTML stripped, line-break hyphenation joined, lower case,
accents removed) satisfies either rule:

  R1  contains "consolid" and "assentamento", and the act is from INCRA (artCategory or text mentions
      "colonizacao e reforma agraria" or the word "incra");
  R2  cites Instrucao Normativa 106 of 18/10/2021 (validity check of gate 1).

No act is linked to a project and nothing is counted per project here. The output feeds the narrow filter and the
human-validated reference set, both applied later. Writes one Parquet with the kept acts and one JSON with per-zip
counts (articles read, kept, parse failures) for the audit.

Usage: python3 extrai_dou_amplo.py DOU_S01_DIR OUT_DIR [WORKERS]
"""
import html
import io
import json
import re
import sys
import unicodedata
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from lxml import etree

TAG = re.compile(r"<[^>]+>")
HIFEN = re.compile(r"(\w)-\s*\n\s*(\w)")
ESPACO = re.compile(r"\s+")
UNIDADE = re.compile(r"(desenvolvimento|infraestrutura)\s+e\s+consolidacao|(divisao|coordenacao[- ]geral|diretoria|servico)\s+de\s+consolidacao")
IN106 = re.compile(r"instrucao normativa[^.;]{0,40}?\b106\b[^.;]{0,40}?2021|\b106,? de 18 de outubro de 2021")
INCRA = re.compile(r"colonizacao e reforma agraria|\bincra\b")
CAMPOS = ["zip", "xml", "id", "pub_date", "art_type", "art_category", "nome", "edicao", "pagina", "pdf",
          "identifica", "ementa", "texto", "r1", "r2", "consolid_fora_unidade", "orgao_incra"]


def limpa(s):
    s = HIFEN.sub(r"\1\2", html.unescape(TAG.sub(" ", s or "")))
    return ESPACO.sub(" ", s).strip()


def chave(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def artigo(raw):
    """Parse one article XML, tolerating malformed files."""
    root = etree.fromstring(raw, etree.XMLParser(recover=True, huge_tree=True))
    if root is None:
        return None
    a = root if root.tag == "article" else root.find(".//article")
    if a is None:
        return None
    b = a.find("body")
    g = (lambda t: (b.findtext(t) or "") if b is not None else "")
    return a.attrib, g("Identifica"), g("Ementa"), g("Texto")


def processa(caminhos):
    """Read one monthly collection (one zip or ordered split volumes) and return kept rows and counts."""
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
        cat = at.get("artCategory", "")
        orgao = bool(INCRA.search(chave(cat)))
        r1 = "consolid" in k and "assentamento" in k and (orgao or bool(INCRA.search(k)))
        r2 = bool(IN106.search(k))
        if r1 or r2:
            linhas.append([nome, info.filename, at.get("id", ""), at.get("pubDate", ""), at.get("artType", ""), cat,
                           at.get("name", ""), at.get("editionNumber", ""), at.get("numberPage", ""), at.get("pdfPage", ""),
                           limpa(ident), limpa(ementa), tl, r1, r2, "consolid" in UNIDADE.sub(" ", k), orgao])
    return nome, linhas, {"zip": nome, "volumes": len(caminhos), "xml_lidos": lidos, "falhas_parse": falhas, "mantidos": len(linhas)}


def colecoes(raiz):
    """One entry per monthly file, with split volumes (.zip.001, .zip.002) grouped in order."""
    grupos = {}
    for p in sorted(Path(raiz).rglob("S01*.zip*")):
        k = re.sub(r"_parte\dde\d\.zip\.\d{3}$", "", p.name) if re.search(r"\.zip\.\d{3}$", p.name) else p.name
        grupos.setdefault((p.parent.name, k), []).append(str(p))
    return [sorted(v) for _, v in sorted(grupos.items())]


def main(raiz, saida, workers=16):
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    esquema = pa.schema([(c, pa.bool_() if c in ("r1", "r2", "consolid_fora_unidade", "orgao_incra") else pa.string()) for c in CAMPOS])
    w = pq.ParquetWriter(saida / "dou_s01_amplo.parquet", esquema, compression="zstd")
    contagens, total = [], 0
    with ProcessPoolExecutor(int(workers)) as ex:
        fut = [ex.submit(processa, c) for c in colecoes(raiz)]
        for f in as_completed(fut):
            nome, linhas, cont = f.result()
            contagens.append(cont)
            if linhas:
                w.write_table(pa.Table.from_pylist([dict(zip(CAMPOS, l)) for l in linhas], esquema))
            total += cont["mantidos"]
            print(f"{nome}: lidos {cont['xml_lidos']}, mantidos {cont['mantidos']}, falhas {cont['falhas_parse']} | total {total}", flush=True)
    w.close()
    contagens.sort(key=lambda c: c["zip"])
    (saida / "dou_s01_amplo_contagens.json").write_text(json.dumps(contagens, ensure_ascii=False, indent=1))
    print(f"fim: {len(contagens)} colecoes, {sum(c['xml_lidos'] for c in contagens)} xml, {total} mantidos, "
          f"{sum(c['falhas_parse'] for c in contagens)} falhas", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
