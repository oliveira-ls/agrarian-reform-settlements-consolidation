#!/usr/bin/env python3
"""English vector version of the causal graphs of the exploratory search, for the Article 3 manuscript.

Reads the same hypotheses, roles, arrows and sources as hipoteses.py and uses the palette of grafos_causais.py, so the
graphs are identical to the Portuguese figure and only the words change. Writes one PDF per hypothesis and one for the
legend, rendered by Graphviz as vector graphics. The hypotheses are numbered as causal hypotheses 1 to 4, apart from the
registered hypotheses H1 to H4 of the protocol.

Usage: python3 figura_dag_en.py OUT_DIR
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grafos_causais import COR, _cor  # noqa: E402
from hipoteses import HIPOTESES, ORIGEM  # noqa: E402

LABEL = {
    "forma_obtencao": "land acquisition\nmode", "tempo_entrada": "time from obtaining the\nland to creating the project",
    "ocupacao": "occupation\nof the project", "infra_nao_atendida": "infrastructure\nnot provided", "lacuna_mapa": "gap in the\nopen map",
    "regiao": "region", "distancia_cidade": "distance\nto the city", "tamanho": "project\nsize", "ano_criacao": "year of\ncreation",
    "divergencia_area": "gap between declared\nand measured area", "certificacao": "certification of\nperimeter and plots",
    "titulacao": "titling\nstarted", "registro_fora_prazo": "record past the\nlegal deadline", "credito_instalacao": "installation\ncredit",
    "norma_consolidacao": "consolidation\nnorm", "afastamento": "set-aside of\nconsolidation", "superintendencia": "regional\noffice",
}
TITLE = {
    "H1": "(a) Causal hypothesis 1. Slow entry of the land reduces the occupation of the project and leaves infrastructure not provided.",
    "H2": "(b) Causal hypothesis 2. Poorly regularized area delays certification and titling and keeps the record past the legal deadline.",
    "H3": "(c) Causal hypothesis 3. The installation credit granted to families makes the infrastructure of the project possible.",
    "H4": "(d) Causal hypothesis 4. Infrastructure not provided leads to the set-aside of consolidation and keeps the record past the legal deadline.",
}
ROLE = {
    "gatilho": "Trigger: instrument that starts the process, such as a norm",
    "primeira ordem": "First-order mechanism: state capacity or arrangement that the instrument activates",
    "segunda ordem": "Second-order mechanism: behaviour of citizens or agencies that changes",
    "resultado": "Outcome: what the hypothesis explains",
    "medida": "Measurement: factor that changes how the outcome is recorded, not the outcome itself",
    "confusão": "Confounder: common cause of treatment and outcome, which biases the comparison if ignored",
}
FONT = "Times"  # resolved by Graphviz to Nimbus Roman, the Times of the pslatex body


def _pdf(dot: str, destino: Path) -> None:
    destino.write_bytes(subprocess.run(["dot", "-Tpdf"], input=dot.encode(), capture_output=True, check=True).stdout)


def grafo(nome: str, h: dict) -> str:
    L = ["digraph G {", "  rankdir=LR; newrank=true; nodesep=0.25; ranksep=0.45;",
         f'  graph [fontname="{FONT}", fontsize=19, labeljust=l, labelloc=t, label="{TITLE[nome]}"];',
         f'  node [shape=box, style="rounded,filled", fontname="{FONT}", fontsize=16, color="#404040"];', '  edge [color="#404040"];']
    for n, papel in h["papeis"].items():
        extra = ", penwidth=2.5" if n == h["tratamento"] else ""
        if n in h["latentes"] or ("confusão" in papel and "gatilho" not in papel):
            extra += ', style="rounded,filled,dashed"'
        L.append(f'  {n} [label="{LABEL[n]}", fillcolor="{_cor(papel)}"{extra}];')
    for a, b in h["arestas"]:
        doc = (a, b) in ORIGEM
        est = f'penwidth=2, color="#000000", label=" documented", fontname="{FONT}", fontsize=14' if doc else 'style=dashed, color="#808080"'
        L.append(f"  {a} -> {b} [{est}];")
    return "\n".join(L + ["}"])


def legenda() -> str:
    presentes = {next((k for k, _ in COR if k in p), None) for h in HIPOTESES.values() for p in h["papeis"].values()}
    linhas = []
    for k, c in [(k, c) for k, c in COR if k in presentes]:
        estilo = ' STYLE="dashed,rounded"' if k == "confusão" else ' STYLE="rounded"'
        linhas.append((f'<TD BORDER="1" BGCOLOR="{c}"{estilo} WIDTH="40" HEIGHT="20"> </TD>', ROLE[k]))
    linhas += [('<TD BORDER="3" BGCOLOR="#FFFFFF" STYLE="rounded" WIDTH="40" HEIGHT="20"> </TD>', "Thick border: treatment, the variable whose effect the hypothesis tests"),
               ('<TD BORDER="1" BGCOLOR="#FFFFFF" STYLE="dashed,rounded" WIDTH="40" HEIGHT="20"> </TD>', "Dashed border: confounder, or outcome not observed directly"),
               ("<TD><B>━━━▶</B></TD>", "Solid black arrow, marked documented: relation with a checked normative source"),
               ('<TD><FONT COLOR="#808080">- - - ▶</FONT></TD>', "Grey dashed arrow: proposed relation, still to be grounded in the literature")]
    corpo = "".join(f'<TR>{a}<TD ALIGN="LEFT">{b}</TD></TR>' for a, b in linhas)
    return (f'digraph legenda {{ graph [fontname="{FONT}"]; node [fontname="{FONT}"];\n'
            f'  legenda [shape=plaintext, fontsize=15, label=<<TABLE BORDER="0" CELLSPACING="4" CELLPADDING="2">{corpo}</TABLE>>]; }}')


def main(saida: str) -> None:
    out = Path(saida)
    out.mkdir(parents=True, exist_ok=True)
    for i, (nome, h) in enumerate(HIPOTESES.items(), 1):
        _pdf(grafo(nome, h), out / f"fig_dag_{i}.pdf")
    _pdf(legenda(), out / "fig_dag_legenda.pdf")
    print(sorted(p.name for p in out.glob("fig_dag_*.pdf")))


if __name__ == "__main__":
    main(sys.argv[1])
