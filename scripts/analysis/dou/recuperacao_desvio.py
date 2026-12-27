"""Gate 2 of Article 3: recall and H1 under the deviation of 27/11/2026 (ligacao.md), next to the registered result.

Takes the reading verdicts of the 44 reference acts kept by the narrow rule and left without a link
(veredictos_leitura_2026-11-27.csv: Ligar, Nao ligar, Duvida, with the SIPRA code and the reason). Recall counts the
registered links plus the acts read as Ligar, with Duvida counted as unlinked and, in a sensitivity, as linked. H1 is
recomputed on the projects past the deadline after 01/06/2017 with the consolidation acts of both sets of links.

Usage: python3 recuperacao_desvio.py DOU_DIR ESTADOS.json VEREDICTOS.csv OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h1_publicacao import SUSPEITAS, referencia, wilson


def main(dou, estados, veredictos, saida):
    dou = Path(dou)
    est = pd.read_parquet(dou / "estreita/regra_estreita.parquet")
    lig = pd.read_parquet(dou / "estreita/ligacoes.parquet")
    r = referencia(dou)
    sim, mant = set(r.index[r.ref == "Sim"]), set(est[est.estreita].linha_parquet)
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    duvida = v[v.veredicto == "Dúvida"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    n = len(sim)
    rec = lambda links: wilson(len(sim & mant & set(links.linha_parquet)), n)
    u = pd.DataFrame(json.load(open(estados, encoding="utf-8"))["unidades"])[["id", "classe_legal"]]
    alvo = u[u.classe_legal == "vencido_depois_2017"]

    def h1(links):
        cons = set(links[links.efeito == "consolidacao"].cd_sipra)
        k = int(alvo.id.isin(cons).sum())
        return {"com_ato": k, "universo": len(alvo), "fracao_wilson": wilson(k, len(alvo)),
                "projetos_com_ato_no_universo": int(u.id.isin(cons).sum()),
                "por_classe": u[u.id.isin(cons)].classe_legal.value_counts().to_dict()}

    dev = pd.concat([ok, novos])
    res = {"veredictos": v.veredicto.value_counts().to_dict(),
           "registrado": {"recuperacao": rec(ok), "H1": h1(ok)},
           "desvio": {"recuperacao": rec(dev), "passa_0_8": rec(dev)[0] >= 0.8, "H1": h1(dev)},
           "desvio_duvida_como_ligado": {"recuperacao": rec(pd.concat([dev, duvida]))}}
    json.dump(res, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
