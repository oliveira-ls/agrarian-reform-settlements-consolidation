"""Gate 2 of Article 3: link each act kept by the narrow rule to SIPRA projects (protocol 2.1, section 5).

In the dispositive part of each kept act, every project mention is found: a SIPRA code (two letters and seven digits,
with an optional space) or "Projeto de Assentamento" / "P.A." / "PA" followed by a name. A code links directly when it
exists in the SIPRA list. A name is normalized (no accents, lower case, no punctuation, no modality prefix) and linked
when exactly one SIPRA project has the same normalized name in the same normalized municipality, taken from
"município de X" in the 400 characters after the mention. More than one candidate is ambiguous and leaves the main
count. Name without municipality, or without candidate, is recorded as not linked. As a sensitivity only, a name that
is unique in the whole SIPRA list is recorded in cd_sipra_nome_unico, outside the main count.

Usage: python3 ligacao.py REGRA_ESTREITA.parquet DOU_AMPLO.parquet SIPRA_PROJETOS.csv OUT.parquet
"""
import re
import sys
import unicodedata

import pandas as pd

sys.path.insert(0, __import__("os").path.dirname(__file__))
from regra_estreita import DISPOSITIVO, GENERICO, sem_acento

CODIGO = re.compile(r"\b([A-Z]{2})\s?(\d{7})\b")
MENCAO = re.compile(r"(?:Projeto de Assentamento|PROJETO DE ASSENTAMENTO|\bP\.\s?A\.|\bPA\b)[ \t]+(?:denominad[oa][ \t]+)?[\"“']?"
                    r"([A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9][^,;:()\"”\n]{1,80})")
FIM_NOME = re.compile(r"\s+(?:localizad|situad|criad|no munic|com area|codigo|cod\.|sipra|implantad|em fase|de que trata|objeto|registrad|encontra|fica\b|que\b|o qual|e o\b|e os\b)|\s+[a-z]{2}\s?\d{7}")
MUNICIPIO = re.compile(r"munic[ií]pios?\s+(?:de\s+|da\s+|do\s+)?([A-ZÁÉÍÓÚÂÊÔÃÕÇ][^,;:()\n/.]{1,60})", re.I)
FIM_MUN = re.compile(r"\s+(?:estado|no estado|neste estado|-\s|com area|criad|que\b)")
PREFIXOS = r"(projeto de assentamento|p a|pa|pae|pds|pca|pic|pac|paq|pad|par|paf|pc|pdas)"


def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_nome(s):
    return re.sub(rf"^{PREFIXOS}\s+", "", norm(s))


def mencoes(texto):
    t = sem_acento(texto)
    m = DISPOSITIVO.search(t)
    ini = m.end() if m else 0
    d = texto[ini:]
    out = [("codigo", c.group(1) + c.group(2), None, None, c.start()) for c in CODIGO.finditer(d)]
    for m in MENCAO.finditer(d):
        bruto = m.group(1)
        if bruto.split()[0] in GENERICO:
            continue
        corte = FIM_NOME.search(sem_acento(bruto))
        nome = bruto[: corte.start()] if corte else bruto
        mun = MUNICIPIO.search(d[m.end(): m.end() + 400])
        if mun:
            corte = FIM_MUN.search(sem_acento(mun.group(1)))
            mun = (mun.group(1)[: corte.start()] if corte else mun.group(1)).strip(" .-")
        out.append(("nome", None, nome.strip(" .-\"'”"), mun, m.start()))
    return out, d


def main(regra, dou, sipra, out):
    r = pd.read_parquet(regra)
    r = r[r.estreita]
    d = pd.read_parquet(dou, columns=["texto"])
    s = pd.read_csv(sipra, usecols=["cd_sipra", "nome", "municipio", "uf"])
    s["n_nome"], s["n_mun"] = s.nome.map(norm_nome), s.municipio.map(norm)
    codigos = set(s.cd_sipra)
    por_nome = s.groupby(["n_nome", "n_mun"]).cd_sipra.apply(list).to_dict()
    so_nome = s.groupby("n_nome").cd_sipra.apply(list).to_dict()
    linhas = []
    for a in r.itertuples():
        ms, disp = mencoes(d.loc[a.linha_parquet, "texto"])
        if not ms:
            linhas.append({"linha_parquet": a.linha_parquet, "efeito": a.efeito, "metodo": "sem_mencao", "n_candidatos": 0})
        vistos = set()
        for tipo, cod, nome, mun, pos in ms:
            if tipo == "codigo":
                cand = [cod] if cod in codigos else []
                metodo = "codigo" if cand else "codigo_inexistente"
            elif mun is None:
                cand, metodo = [], "nome_sem_municipio"
            else:
                # a mention may cite two municipalities ("X e Y"), and each one is tried
                cand = sorted({c for parte in re.split(r"\s+e\s+", mun) for c in por_nome.get((norm_nome(nome), norm(parte)), [])})
                metodo = {0: "nome_sem_par", 1: "nome_municipio"}.get(len(cand), "ambiguo")
            # sensitivity only: a name unique in the whole SIPRA list, when the main methods do not link
            unico = so_nome.get(norm_nome(nome), []) if tipo == "nome" and len(cand) != 1 else []
            chave = (cand[0] if len(cand) == 1 else None, nome, mun)
            if chave in vistos:
                continue
            vistos.add(chave)
            linhas.append({"linha_parquet": a.linha_parquet, "efeito": a.efeito, "metodo": metodo, "codigo_citado": cod,
                           "nome_citado": nome, "municipio_citado": mun, "n_candidatos": len(cand),
                           "cd_sipra": cand[0] if len(cand) == 1 else None,
                           "cd_sipra_nome_unico": unico[0] if len(unico) == 1 else None, "trecho": disp[max(0, pos - 150): pos + 350],
                           "contexto": disp[pos: pos + 700]})
    o = pd.DataFrame(linhas)
    # a code and a name in the same act that point to the same project count once, as linked by code
    lig = o[o.cd_sipra.notna()]
    dup = lig.duplicated(["linha_parquet", "cd_sipra"], keep=False) & (lig.metodo == "nome_municipio")
    o = o.drop(lig[dup].index)
    o.to_parquet(out, index=False)
    print(o.metodo.value_counts().to_string())
    print(f"atos: {r.shape[0]} | atos com ao menos uma ligação: {o[o.cd_sipra.notna()].linha_parquet.nunique()} | projetos distintos ligados: {o.cd_sipra.nunique()}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
