"""Gate 2 of Article 3: narrow search rule over the DOU broad extraction (regra_estreita.md).

An act is kept when (E1) it is from INCRA and mentions consolidation outside unit names (r1 and consolid_fora_unidade of
the broad extraction), (E2) its dispositive part has a 'consolid' outside unit names with an effect verb in a window
around it, and (E3) the same window names a project, by SIPRA code or by "Projeto de Assentamento" / "P.A." / "PA"
followed by a name that is not a generic word. The window stays inside the article (Art. n) or annex that holds the
occurrence. The effect is the first verb class found in the order anulacao, revogacao, afastamento, consolidacao.
Writes one row per candidate act with the rule outcome, the effect and the window that decided it.

Usage: python3 regra_estreita.py DOU_AMPLO.parquet OUT.parquet
"""
import re
import sys
import unicodedata

import pandas as pd

ANTES, DEPOIS = 250, 150
DISPOSITIVO = re.compile(r"\b(resolve|resolvem|decide|decidem|determina)\b")
UNIDADE = re.compile(r"(desenvolvimento|infraestrutura)\s+e\s+consolidacao|(divisao|coordenacao[- ]geral|diretoria|servico)\s+de\s+consolidacao")
CLAUSULA = re.compile(r"\bart\.?\s*\d|\banexo\b")
EFEITOS = [
    ("anulacao", re.compile(r"\banul")),
    ("revogacao", re.compile(r"\brevog|tornar sem efeito|torna sem efeito")),
    ("afastamento", re.compile(r"\bafast")),
    ("consolidacao", re.compile(r"\bdeclar\w*\s+(\w+\s+){0,3}consolidad|\bconsider\w*\s+(\w+\s+){0,3}consolidad|\baprov\w*\s+(\w+\s+){0,2}consolidacao"
                                r"|\bconsolidar\b|\bconsolida-se\b|portaria de consolidacao|\bfica consolidad")),
]
CODIGO = re.compile(r"\b[A-Z]{2}\d{7}\b")
PREFIXO = re.compile(r"(?:Projeto de Assentamento|PROJETO DE ASSENTAMENTO|\bP\.\s?A\.|\bPA\b)[ \t]+(?:denominad[oa][ \t]+)?[\"“']?"
                     r"([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÁÉÍÓÚÂÊÔÃÕÇáéíóúâêôãõç]+)")
GENERICO = {"Processo", "Relatório", "Federal", "Federais", "Rural", "Rurais", "Estadual", "Municipal", "Incra", "INCRA", "SR", "DD",
            "Da", "De", "Do", "Das", "Dos", "No", "Na", "Nº", "Em", "Que", "Sob", "Para", "Com", "Criado", "Localizado", "Situado"}


def sem_acento(s):
    # one output character per input character, so positions match the original text
    return "".join(unicodedata.normalize("NFD", c)[0] for c in s).lower()


def nomeia(original):
    return bool(CODIGO.search(original)) or any(m.group(1) not in GENERICO for m in PREFIXO.finditer(original))


def avalia(texto):
    t = sem_acento(texto)
    m = DISPOSITIVO.search(t)
    ini = m.end() if m else 0
    for c in re.finditer(r"consolid", t[ini:]):
        p = ini + c.start()
        if UNIDADE.search(t[max(0, p - 50): p + 15]):
            continue
        a, b = max(0, p - ANTES), p + DEPOIS
        antes = [x.start() for x in CLAUSULA.finditer(t, a, p)]
        depois = CLAUSULA.search(t, p + 1, b)
        a, b = (antes[-1] if antes else a), (depois.start() if depois else b)
        efeito = next((nome for nome, rx in EFEITOS if rx.search(t[a:b])), None)
        if efeito and nomeia(texto[a:b]):
            return True, efeito, texto[a:b]
    return False, None, None


def main(dou, out):
    d = pd.read_parquet(dou, columns=["zip", "xml", "pub_date", "art_type", "identifica", "texto", "r1", "consolid_fora_unidade"])
    d["linha_parquet"] = d.index
    cand = d[d.r1 & d.consolid_fora_unidade]
    r = cand.texto.map(avalia)
    o = cand[["linha_parquet", "zip", "xml", "pub_date", "art_type", "identifica"]].assign(
        estreita=r.str[0], efeito=r.str[1], janela=r.str[2])
    o.to_parquet(out, index=False)
    print(f"candidatos: {len(o)} | mantidos pela regra estreita: {int(o.estreita.sum())}")
    print(o[o.estreita].efeito.value_counts().to_string())


if __name__ == "__main__":
    main(*sys.argv[1:3])
