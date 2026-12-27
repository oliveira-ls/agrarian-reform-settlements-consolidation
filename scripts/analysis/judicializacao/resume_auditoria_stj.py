"""Article 3, litigation: aggregates of the audited STJ universe and precision and recall of rules 1 and 2 against
the audit, plus the audited classification in the format read by liga_projetos_stj.py.

Year, class and court division come from the record fields. The outcome of the judgment is not reported, because it
was classified by terms and not audited. Undetermined cases are counted apart and left out of every share.

Usage: python3 resume_auditoria_stj.py ESPELHOS_DIR VEREDICTOS.jsonl STJ_REGRAS.jsonl OUT_DIR
"""
import collections
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

TOPICOS = ["obtencao", "posse", "beneficiarios", "titulacao", "credito", "infraestrutura", "consolidacao", "ambiental"]


def main(espelhos, veredictos, regras, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    V = {l["id"]: l for l in map(json.loads, Path(veredictos).read_text(encoding="utf-8").splitlines()) if l}
    R = {l["id"]: l for l in map(json.loads, Path(regras).read_text(encoding="utf-8").splitlines()) if l}
    meta = {}
    for f in sorted(Path(espelhos).glob("*.parquet")):
        t = pq.read_table(f, columns=["id", "numeroRegistro", "siglaClasse", "nomeOrgaoJulgador", "dataDecisao"])
        for i, nr, c, o, d in zip(*(t.column(k).to_pylist() for k in range(5))):
            k = str(i or nr)
            if k in V and k not in meta:
                meta[k] = {"classe": (c or "").strip(), "orgao": (o or "").strip(), "ano": str(d or "")[:4]}
    sim = [k for k, v in V.items() if v["universo"] == "sim"]
    n = len(sim)
    top = collections.Counter(t for k in sim for t in V[k]["topicos"])
    ag = {"acordaos_auditados": len(V), "universo": n, "fora_do_universo": sum(v["universo"] == "nao" for v in V.values()),
          "indeterminados": sum(v["universo"] == "indeterminado" for v in V.values()),
          "motivo_fora": collections.Counter(v["motivo_fora"] for v in V.values() if v["universo"] == "nao").most_common(),
          "por_topico": [(t, top[t], round(100 * top[t] / n, 1)) for t in TOPICOS],
          "sem_topico": sum(1 for k in sim if not V[k]["topicos"]),
          "ambiental_contexto": collections.Counter(V[k]["ambiental_contexto"] for k in sim if "ambiental" in V[k]["topicos"]).most_common(),
          "por_ano": sorted(collections.Counter(meta[k]["ano"] for k in sim).items()),
          "classes": collections.Counter(meta[k]["classe"] for k in sim).most_common(10),
          "orgaos": collections.Counter(meta[k]["orgao"].upper() for k in sim).most_common(),
          "decisao_do_veredicto": collections.Counter(v["decisao"] for v in V.values()).most_common()}
    (out / "stj_agregados_auditados.json").write_text(json.dumps(ag, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = [k for k in V if V[k]["universo"] != "indeterminado"]
    met = {}
    for regra, uk, tk in ((1, "u1", "t1"), (2, "u2", "t2")):
        def g(k, campo):
            return R.get(k, {}).get(campo) or ([] if campo.startswith("t") else False)
        tp = sum(1 for k in ok if g(k, uk) and V[k]["universo"] == "sim")
        pos = sum(1 for k in ok if g(k, uk))
        m = {"universo": {"verdadeiros": tp, "atribuidos": pos, "reais": n}}
        for t in TOPICOS:
            m[t] = {"verdadeiros": sum(1 for k in ok if t in g(k, tk) and t in V[k]["topicos"]),
                    "atribuidos": sum(1 for k in ok if t in g(k, tk) and V[k]["universo"] == "sim"),
                    "reais": top[t]}
        met[f"regra_{regra}"] = m
    (out / "stj_metricas_regras.json").write_text(json.dumps(met, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / "stj_classificados_auditados.jsonl").open("w", encoding="utf-8") as f:
        for k in sorted(sim):
            f.write(json.dumps({"id": k, "ano": meta[k]["ano"], "topicos": V[k]["topicos"], "classe": meta[k]["classe"],
                                "orgao": meta[k]["orgao"]}, ensure_ascii=False) + "\n")
    print(json.dumps({"universo": n, "por_topico": ag["por_topico"]}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:5])
