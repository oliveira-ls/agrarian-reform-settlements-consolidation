"""Article 3, litigation: one verdict per judgment from the full reading audit, without text.

Merges, in this order: the batch verdicts (leitura/veredictos_*.jsonl), the resolution of the doubtful cases after
reading the full public record (leitura/revisao_duvidas.jsonl) and the reversals made when the project links were read
(REVERSOES). A topic counts when the reader marked it right or listed it as missing. No doubtful case is left: each one
ends as in or out of the universe, or as undetermined when the public record does not show the subject.

Usage: python3 consolida_auditoria_stj.py LEITURA_DIR OUT.jsonl
"""
import json
import sys
from pathlib import Path

REVERSOES = {"000481316": {"universo": "sim", "topicos": ["beneficiarios"],
                           "obs": "processo disciplinar por concessao irregular de lote em projeto de assentamento"}}


def main(leitura, out):
    leitura, final = Path(leitura), {}
    for f in sorted(leitura.glob("veredictos_*.jsonl")):
        for x in f.read_text(encoding="utf-8").splitlines():
            if not x.strip():
                continue
            v = json.loads(x)
            tops = sorted({t for t, s in (v.get("topicos") or {}).items() if s == "certo"} | set(v.get("faltantes") or []))
            sim = v["universo"] == "sim"
            final[v["id"]] = {"id": v["id"], "universo": v["universo"], "motivo_fora": v.get("motivo_fora"), "topicos": tops if sim else [],
                              "ambiental_contexto": v.get("ambiental_contexto") if sim and "ambiental" in tops else None,
                              "decisao": "leitura do lote", "obs": v.get("obs") or ""}
    for x in (leitura / "revisao_duvidas.jsonl").read_text(encoding="utf-8").splitlines():
        v = json.loads(x)
        final[v["id"]].update({"universo": v["universo"], "topicos": v["topicos"], "ambiental_contexto": v["ambiental_contexto"],
                               "motivo_fora": None, "decisao": "revisao do texto completo", "obs": v["obs"]})
    for k, v in REVERSOES.items():
        final[k].update({**v, "motivo_fora": None, "ambiental_contexto": None, "decisao": "reversao na revisao da ligacao a projeto"})
    assert not any(v["universo"] == "duvida" for v in final.values())
    Path(out).write_text("\n".join(json.dumps(final[k], ensure_ascii=False) for k in sorted(final)) + "\n", encoding="utf-8")
    print(len(final), "veredictos")


if __name__ == "__main__":
    main(*sys.argv[1:3])
