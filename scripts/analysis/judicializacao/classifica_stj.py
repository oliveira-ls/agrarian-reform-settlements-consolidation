"""Article 3, litigation: STJ 'espelhos de acordaos' classified by the rule fixed before reading, in
articles/artigo_03_tipologia_indice_modelagem/analise/judicializacao_regra_de_busca.md.

Reads the Parquet files of data/raw/stj_espelhos/ (one judgment record per row), keeps the agrarian reform
universe, tags each judgment with the registered topics and writes only aggregates: counts by topic, by year of
judgment, by outcome and topic co-occurrence, plus the list of judgment ids drawn for the human check. No text is
printed or written.

Usage: python3 classifica_stj.py ESPELHOS_DIR OUT_DIR [AGREGADOS_DIR]   (ESPELHOS_DIR = data/raw/stj_espelhos)

The aggregates (counts only, no text, no person) go to AGREGADOS_DIR when given, the per-judgment file and the sample ids stay in OUT_DIR.
"""
import collections
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

import pyarrow.parquet as pq

SEMENTE = 20261105
AMOSTRA, MIN_TOPICO = 60, 5


def norm(s) -> str:
    s = " ".join(map(str, s)) if isinstance(s, list) else str(s or "")
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


TOPICOS = {
    "obtencao": ["desapropriacao", "indenizacao", "justo preco", "titulo da divida agraria", "tda", "juros compensatorios", "vistoria",
                 "produtividade", "imovel produtivo"],
    "posse": ["esbulho", "turbacao", "reintegracao de posse", "invasao", "ocupacao", "conflito fundiario"],
    "beneficiarios": ["selecao de beneficiarios", "beneficiario", "cadastro", "exclusao", "ocupante irregular", "lote", "parcela", "titular"],
    "titulacao": ["titulo de dominio", "concessao de direito real de uso", "contrato de concessao de uso", "georreferenciamento", "matricula", "registro"],
    "credito": ["credito de instalacao", "pronaf", "fomento", "financiamento"],
    "infraestrutura": ["infraestrutura", "estrada", "acesso", "energia eletrica", "eletrificacao", "luz para todos", "agua", "poco", "abastecimento",
                       "saneamento", "habitacao"],
    "consolidacao": ["consolidacao", "consolidado", "emancipacao", "emancipado", "15 anos", "quinze anos"],
    "ambiental": ["licenciamento ambiental", "area de preservacao permanente", "reserva legal", "desmatamento"],
}
PADROES = {t: re.compile(r"\b(" + "|".join(re.escape(x) for x in termos) + r")\b") for t, termos in TOPICOS.items()}
CONTEXTO = re.compile(r"\b(reforma agraria|incra|rural|lote|parcela)\b")
LEI = re.compile(r"\b(8\.?629|lc\.? ?76|lei complementar 76|lcp 76)\b")


def registros(pasta: Path):
    for f in sorted(pasta.glob("*.parquet")):
        for lote in pq.ParquetFile(f).iter_batches(columns=["registro"], batch_size=20000):
            for s in lote.column(0).to_pylist():
                yield json.loads(s)


def no_universo(r) -> bool:
    todo = " ".join(norm(r.get(k)) for k in ("ementa", "informacoesComplementares", "termosAuxiliares", "referenciasLegislativas"))
    if "reforma agraria" in todo or LEI.search(norm(r.get("referenciasLegislativas"))):
        return True
    return "assentamento" in todo and bool(CONTEXTO.search(todo))


def resultado(r) -> str:
    d = norm(r.get("decisao"))
    if re.search(r"nao conhec", d):
        return "nao_conhecido"
    if re.search(r"(negou|negar|nego|desprov|nao provid|improvid)", d):
        return "desprovido"
    if re.search(r"(deu|dar|dou|parcial).{0,30}provimento|provid", d):
        return "provido_total_ou_parcial"
    return "outro"


def main(pasta, out, dir_agregados=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    vistos, base = set(), []
    total = 0
    for r in registros(Path(pasta)):
        total += 1
        chave = r.get("id") or r.get("numeroRegistro")
        if chave in vistos or not no_universo(r):
            continue
        vistos.add(chave)
        texto = norm(r.get("ementa")) + " " + norm(r.get("informacoesComplementares"))
        tops = [t for t, p in PADROES.items() if p.search(texto)]
        ano = str(r.get("dataDecisao") or "")[:4]
        base.append({"id": chave, "ano": ano, "topicos": tops, "resultado": resultado(r), "classe": r.get("siglaClasse"),
                     "orgao": r.get("nomeOrgaoJulgador")})
    por_topico = collections.Counter(t for b in base for t in b["topicos"])
    sem_topico = sum(1 for b in base if not b["topicos"])
    por_ano = collections.Counter(b["ano"] for b in base)
    res_topico = {t: collections.Counter(b["resultado"] for b in base if t in b["topicos"]) for t in TOPICOS}
    co = collections.Counter(tuple(sorted(b["topicos"])) for b in base if len(b["topicos"]) > 1)
    rng = random.Random(SEMENTE)
    amostra = set()
    for t in TOPICOS:
        ids = [b["id"] for b in base if t in b["topicos"]]
        amostra.update(rng.sample(ids, min(MIN_TOPICO, len(ids))))
    resto = [b["id"] for b in base if b["id"] not in amostra]
    amostra.update(rng.sample(resto, max(0, min(len(resto), AMOSTRA - len(amostra)))))
    saida = {"espelhos_lidos": total, "universo": len(base), "por_topico": por_topico.most_common(), "sem_topico": sem_topico,
             "por_ano": sorted(por_ano.items()), "resultado_por_topico": {t: dict(c) for t, c in res_topico.items()},
             "coocorrencias": [(list(k), v) for k, v in co.most_common(15)],
             "classes": collections.Counter(b["classe"] for b in base).most_common(10)}
    agregados = Path(dir_agregados) if dir_agregados else out
    agregados.mkdir(parents=True, exist_ok=True)
    (agregados / "stj_agregados.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "stj_amostra_ids.json").write_text(json.dumps(sorted(map(str, amostra)), ensure_ascii=False), encoding="utf-8")
    (out / "stj_classificados.jsonl").write_text("\n".join(json.dumps(b, ensure_ascii=False) for b in base) + "\n", encoding="utf-8")
    print(json.dumps(saida, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
