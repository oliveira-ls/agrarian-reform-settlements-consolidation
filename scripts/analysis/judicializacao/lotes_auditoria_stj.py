"""Article 3, litigation: reading batches for the full audit of the STJ judgments.

Every judgment that rule 1 or rule 2 puts in the universe goes to one batch: the judgments rule 2 keeps are split in
N batches, the ones rule 2 drops form one more batch. Each block carries the id, the class, the year, the rule 2 topics
with the triggering term in context, and the start of the ementa and of the complementary information, for reading
under the written criteria of articles/artigo_03_tipologia_indice_modelagem/analise/judicializacao_auditoria.md.
The batches contain court text and are written to OUT_DIR, which must be outside the repository.

Usage: python3 lotes_auditoria_stj.py ESPELHOS_DIR STJ_REGRAS.jsonl OUT_DIR N_LOTES
"""
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classifica_stj_regra2 as regra2  # noqa: E402


def main(espelhos, regras, out, n):
    espelhos, out, n = Path(espelhos), Path(out), int(n)
    out.mkdir(parents=True, exist_ok=True)
    linhas = {l["id"]: l for l in map(json.loads, Path(regras).read_text(encoding="utf-8").splitlines()) if l}
    regs = {}
    for f in sorted(espelhos.glob("*.parquet")):
        t = pq.read_table(f, columns=["id", "numeroRegistro", "registro"])
        for i, nr, r in zip(*(t.column(k).to_pylist() for k in range(3))):
            k = str(i or nr)
            if k in linhas and k not in regs:
                regs[k] = json.loads(r)

    def bloco(k):
        l, r = linhas[k], regs[k]
        texto = regra2.norm(r.get("ementa")) + " " + regra2.norm(r.get("informacoesComplementares"))
        s = [f"### id {k} | {str(r.get('siglaClasse') or '').strip()} | {l['ano']} | topicos_regra2={l['t2']} | tributario={l['tributario']}"]
        for tp in l["t2"]:
            m = regra2.PADROES2[tp].search(texto)
            a, b = max(0, m.start() - 120), min(len(texto), m.end() + 120)
            s.append(f"  [{tp}] '{m.group(0)}': ...{' '.join(texto[a:b].split())}...")
        s.append("  EMENTA: " + " ".join(str(r.get("ementa") or "").split())[:900])
        ic = " ".join(str(r.get("informacoesComplementares") or "").split())[:300]
        if ic:
            s.append("  INFO: " + ic)
        return "\n".join(s)

    fora = sorted(k for k, l in linhas.items() if not l["u2"])
    dentro = sorted(k for k, l in linhas.items() if l["u2"])
    (out / "lote_fora.txt").write_text("\n".join(bloco(k) for k in fora) + "\n", encoding="utf-8")
    tam = -(-len(dentro) // n)
    for j in range(n):
        parte = dentro[j * tam:(j + 1) * tam]
        (out / f"lote_universo_{j + 1}.txt").write_text("\n".join(bloco(k) for k in parte) + "\n", encoding="utf-8")
        print(f"lote_universo_{j + 1}", len(parte))
    print("lote_fora", len(fora))


if __name__ == "__main__":
    main(*sys.argv[1:5])
