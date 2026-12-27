#!/usr/bin/env python3
"""Download the STJ 'espelhos de acordaos' of the public law panels from the court's open data portal (CKAN API,
licence CC BY) into data/raw/stj_espelhos/<package>/, and record url, size, sha256 and date of each file in
data/raw/MANIFESTO.tsv. Files already present with the size declared by the portal are skipped, and rows already in
the manifest are not repeated.

Packages: Primeira Turma, Segunda Turma and Primeira Secao, where agrarian reform, expropriation and INCRA cases are
judged. Each package has a historical base (ZIP) and one JSON file per month.

Usage: python3 scripts/import/baixar_stj_espelhos.py
"""
import hashlib
import json
import time
import urllib.request
from pathlib import Path

PACOTES = ["espelhos-de-acordaos-primeira-turma", "espelhos-de-acordaos-segunda-turma", "espelhos-de-acordaos-primeira-secao"]
API = "https://dadosabertos.web.stj.jus.br/api/3/action/package_show?id={}"
RAIZ = Path(__file__).resolve().parents[2] / "data" / "raw"
DESTINO = RAIZ / "stj_espelhos"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main() -> None:
    manifesto = RAIZ / "MANIFESTO.tsv"
    ja = {l.split("\t", 1)[0] for l in manifesto.read_text(encoding="utf-8").splitlines()[1:]} if manifesto.exists() else set()
    novas = []
    for pac in PACOTES:
        with urllib.request.urlopen(API.format(pac), timeout=60) as r:
            recursos = json.load(r)["result"]["resources"]
        pasta = DESTINO / pac
        pasta.mkdir(parents=True, exist_ok=True)
        for rec in recursos:
            url = rec["url"]
            if not url.lower().startswith("http"):
                continue
            nome = url.rstrip("/").rsplit("/", 1)[-1] if not url.endswith("/") else f"{rec['id']}.{(rec.get('format') or 'bin').lower()}"
            alvo = pasta / nome
            if not (alvo.exists() and rec.get("size") and alvo.stat().st_size == int(rec["size"])):
                for k in range(4):
                    try:
                        urllib.request.urlretrieve(url, alvo)
                        break
                    except Exception as e:  # noqa: BLE001
                        print("falha", nome, str(e)[:120], flush=True)
                        time.sleep(10 * (k + 1))
            chave = f"stj_espelhos/{pac}/{nome}"
            if alvo.exists() and chave not in ja:
                novas.append(f"{chave}\t{url}\t{alvo.stat().st_size}\t{sha256(alvo)}\t{time.strftime('%Y-%m-%d')}")
        print(pac, len(recursos), "recursos", flush=True)
    with manifesto.open("a", encoding="utf-8") as f:
        for linha in novas:
            f.write(linha + "\n")
    print(len(novas), "linhas novas no manifesto")


if __name__ == "__main__":
    main()
