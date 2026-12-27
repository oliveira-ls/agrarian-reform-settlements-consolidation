"""Gate 2 of Article 3: empirical check of every act-to-project link against SIPRA attributes.

For each link made by SIPRA code or by name and municipality, the 700 characters after the mention are read for three
attributes the act usually states about the project: area in hectares ("área de N ha"), date of the creation act
("criado pela Portaria ... de D de MÊS de AAAA") and capacity ("N unidades agrícolas", "N famílias", "N lotes",
"N parcelas"). Each attribute found is compared with the SIPRA record of the linked project: area within 1% or 1 ha,
same creation date, same capacity. The link is "confirmada" when at least one attribute agrees and none disagrees,
"contradita" when at least one disagrees and none agrees, "mista" when both happen and "sem_evidencia" when the act
states none. Municipality is also compared for code links, where it is independent of the link.

Usage: python3 verifica_ligacao.py LIGACOES.parquet SIPRA_PROJETOS.csv OUT.parquet
"""
import re
import sys
import unicodedata

import pandas as pd

MESES = {m: i + 1 for i, m in enumerate(["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto",
                                          "setembro", "outubro", "novembro", "dezembro"])}
AREA = re.compile(r"area\s+(?:total\s+)?(?:de\s+)?(?:aproximadamente\s+)?(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)\s*(?:ha\b|hectare)")
CRIACAO = re.compile(r"criad\w*\s+(?:pel[ao]|atraves d[ao]|por)\s+(?:\S+\s+){0,6}?de\s+(\d{1,2})\s+de\s+([a-z]+)\s+de\s+(\d{4})")
CAPACIDADE = re.compile(r"(\d{1,5})\s*(?:\([^)]{0,60}\)\s*)?(?:unidades agricolas|familias|lotes|parcelas)")


def chave(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn").lower()


def num(s):
    return float(s.replace(".", "").replace(",", "."))


def compara(contexto, sip, metodo):
    t = chave(contexto)
    res = {}
    a = AREA.search(t)
    if a and pd.notna(sip.area_ha) and sip.area_ha > 0:
        v = num(a.group(1))
        res["area"] = abs(v - sip.area_ha) <= max(1.0, 0.01 * sip.area_ha)
    c = CRIACAO.search(t)
    if c and c.group(2) in MESES and isinstance(sip.data_criacao, str):
        res["criacao"] = f"{int(c.group(1)):02d}/{MESES[c.group(2)]:02d}/{c.group(3)}" == sip.data_criacao
    k = CAPACIDADE.search(t)
    if k and pd.notna(sip.capacidade) and sip.capacidade > 0:
        res["capacidade"] = int(k.group(1)) == int(sip.capacidade)
    if metodo == "codigo" and isinstance(sip.municipio, str):
        m = re.search(r"munic[ií]pio\s+de\s+([^,;:()\n/.]{2,60})", t)
        if m:
            res["municipio"] = chave(sip.municipio).replace("-", " ") in m.group(1).replace("-", " ")
    sim, nao = sum(res.values()), len(res) - sum(res.values())
    estado = "sem_evidencia" if not res else "confirmada" if nao == 0 else "contradita" if sim == 0 else "mista"
    return estado, res


def main(lig, sipra, out):
    o = pd.read_parquet(lig)
    o = o[o.metodo.isin(["codigo", "nome_municipio"])].copy()
    s = pd.read_csv(sipra, usecols=["cd_sipra", "municipio", "area_ha", "capacidade", "data_criacao"]).set_index("cd_sipra")
    r = [compara(x.contexto, s.loc[x.cd_sipra], x.metodo) for x in o.itertuples()]
    o["verificacao"] = [e for e, _ in r]
    for atributo in ("area", "criacao", "capacidade", "municipio"):
        o[atributo] = [d.get(atributo) for _, d in r]
    o.to_parquet(out, index=False)
    print(pd.crosstab(o.metodo, o.verificacao, margins=True).to_string())
    for atributo in ("area", "criacao", "capacidade", "municipio"):
        v = o[atributo].dropna()
        print(f"{atributo}: comparados {len(v)} | concordam {int(v.astype(bool).sum())}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
