"""Extracts every number of a LaTeX manuscript with its context and a first class, for the map of numbers.

Classes: estrutura (section, table, figure refs and layout), citacao (inside a citation or a page locator), norma (law,
decree, ordinance, article and paragraph numbers), data (dates, years and months), calculado (candidate for a number
produced by the analysis). The class is a first reading by rule, reviewed by hand in the map.

Usage: python3 extrai_numeros.py ARTIGO MAIN.tex SAIDA.csv
"""
import csv
import re
import sys

artigo, tex, saida = sys.argv[1:4]

NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(\\?%)?")
MESES = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
NORMA = re.compile(r"(Law|Laws|Decree|Ordinance|Provisional Measure|Normative Instruction|IN|MP|Resolution|art\.|arts\.|"
                   r"article|\\S|\\S\\S|Constitution|Lei|Portaria|Decreto|Emenda|Amendment|Bill)\s*~?$")
CMD_ESTRUTURA = re.compile(r"\\(ref|label|cref|Cref|eqref|section|subsection|includegraphics|setcounter|vspace|hspace|"
                           r"begin|end|newcolumntype|resizebox|scalebox|multicolumn|multirow|cmidrule|arraystretch|"
                           r"superscript|orcidAuthor)\b")


def limpa(linha):
    # drop LaTeX comments, keep escaped percent signs
    return re.sub(r"(?<!\\)%.*", "", linha)


def dentro_de_comando(texto, pos, nomes):
    """True when pos falls inside the braces or brackets of one of the commands in nomes."""
    for m in re.finditer(r"\\(" + nomes + r")\*?(\[[^\]]*\])*\{[^}]*\}", texto):
        if m.start() <= pos < m.end():
            return True
    return False


def classe(texto, m):
    ini, fim = m.start(), m.end()
    antes, depois = texto[max(0, ini - 40):ini], texto[fim:fim + 25]
    inteiro = m.group(1).replace(",", "")
    if dentro_de_comando(texto, ini, r"cite\w*|citep|citet|citealp|citeauthor|ref|label|cref|eqref|url|href|"
                                      r"includegraphics|orcidAuthor|email|affiliation|superscript|thanks"):
        return "citacao" if re.search(r"cite", texto[max(0, ini - 80):ini]) else "estrutura"
    if CMD_ESTRUTURA.search(antes[-30:]) or re.match(r"(cm|pt|mm|em|ex|in)\b|\s*\\(textwidth|linewidth|columnwidth)", depois):
        return "estrutura"
    if re.search(r"(p\.|pp\.|page|pages|Table|Figure|Section|Sections|Appendix|Supplementary Material, Section|"
                 r"Step|step|Gate|gate|Phase|phase|H)~?\s*$", antes):
        return "estrutura" if not re.search(r"(phase|Phase)~?\s*$", antes) else "norma"
    if NORMA.search(antes) or re.match(r"\s*/\s*\d{2,4}", depois) or re.search(r"\d+/\s*$", antes):
        return "norma"
    if re.search(MESES + r"\s*$", antes) or re.match(r"\s*" + MESES, depois) or re.match(r"/\d{1,2}/\d{2,4}", depois):
        return "data"
    if not m.group(2) and not m.group(3) and len(inteiro) == 4 and 1950 <= int(inteiro) <= 2030 and "," not in m.group(1):
        return "data"
    return "calculado"


secao = ""
linhas = open(tex, encoding="utf-8").read().split("\n")
n = 0
with open(saida, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["artigo", "id", "linha", "secao", "numero", "valor", "casas", "percentual", "classe", "contexto"])
    corpo = False
    for k, bruta in enumerate(linhas, 1):
        texto = limpa(bruta)
        if "\\begin{document}" in texto:
            corpo = True
        s = re.search(r"\\(sub)*section\*?\{([^}]*)\}", texto)
        if s:
            secao = s.group(2)
        if not corpo and "\\abstract" not in texto and "\\title" not in texto:
            continue
        for m in NUM.finditer(texto):
            n += 1
            valor = m.group(1).replace(",", "") + ("." + m.group(2) if m.group(2) else "")
            ctx = re.sub(r"\s+", " ", texto[max(0, m.start() - 90):m.end() + 60])
            w.writerow([artigo, f"{artigo}-{n:04d}", k, secao, m.group(0), valor, len(m.group(2) or ""),
                        int(bool(m.group(3))), classe(texto, m), ctx])
print(n, "numeros em", saida)
