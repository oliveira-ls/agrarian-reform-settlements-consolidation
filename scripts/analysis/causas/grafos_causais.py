#!/usr/bin/env python3
"""Metodo comum dos grafos causais das hipoteses.

Cada tema descreve as suas hipoteses num arquivo de configuracao (HIPOTESES, ORIGEM, ROTULO,
ENUNCIADO, CABECALHO) e chama `executar`. Para cada hipotese e cada cenario de observacao, o
DoWhy diz se o efeito e identificavel, e este modulo enumera todos os conjuntos minimos de ajuste
pela porta dos fundos, para que o resultado dependa so do grafo. Nenhuma estimativa e feita.

Saidas, na pasta indicada: grafo de cada hipotese em DOT, tabelas em markdown com o papel de cada
variavel, a origem de cada seta e a identificacao por cenario, `identificacao.json` e a figura
`grafos.png`, com a mesma paleta em todas as hipoteses.

Exige as bibliotecas dowhy, networkx e Pillow e o Graphviz (dot).
"""

import io
import itertools
import json
import subprocess
from pathlib import Path

import networkx as nx
from dowhy.causal_identifier import EstimandType, identify_effect_auto
from PIL import Image

PROPOSTA = "Proposta de trabalho, a fundamentar em literatura e a validar"

# role palette, shared by every causal figure of the project
COR = [("gatilho", "#F6C28B"), ("primeira ordem", "#9CC3E6"), ("segunda ordem", "#A9D18E"),
       ("resultado", "#C9B3E0"), ("medida", "#FFE699"), ("confusão", "#E7E6E6"), ("modificador", "#F4B6C2")]
EXPLICA = {
    "gatilho": "Gatilho: instrumento que dispara o processo, como uma norma",
    "primeira ordem": "Mecanismo de primeira ordem: capacidade ou arranjo do Estado que o instrumento aciona",
    "segunda ordem": "Mecanismo de segunda ordem: comportamento de cidadãos ou de órgãos que muda",
    "resultado": "Resultado: o que a hipótese quer explicar",
    "medida": "Medida: fator que muda o registro do resultado, e não o resultado em si",
    "confusão": "Fator de confusão: causa comum ao tratamento e ao resultado, que distorce a comparação se ignorada",
    "modificador": "Modificador: fator do qual depende o tamanho do efeito, sem ser causa comum ao tratamento e ao resultado",
}


def valido_porta_dos_fundos(g: nx.DiGraph, t: str, y: str, z: set) -> bool:
    if z & (nx.descendants(g, t) | {t, y}):
        return False
    h = g.copy()
    h.remove_edges_from(list(g.out_edges(t)))
    return nx.is_d_separator(h, {t}, {y}, z)


def conjuntos_minimos_porta_dos_fundos(g: nx.DiGraph, t: str, y: str, observados: list) -> list:
    candidatos = sorted(set(observados) - nx.descendants(g, t) - {t, y})
    validos = []
    for k in range(len(candidatos) + 1):
        for comb in itertools.combinations(candidatos, k):
            z = set(comb)
            if any(v <= z for v in validos):
                continue
            if valido_porta_dos_fundos(g, t, y, z):
                validos.append(z)
    return [sorted(v) for v in validos]


def identificar(g: nx.DiGraph, t: str, y: str, observados: list) -> dict:
    est = identify_effect_auto(g, t, y, observados, EstimandType.NONPARAMETRIC_ATE)
    fd = est.get_frontdoor_variables() or []
    iv = est.get_instrumental_variables() or []
    # DoWhy picks one valid backdoor set, and which one depends on set iteration order
    minimos = conjuntos_minimos_porta_dos_fundos(g, t, y, observados)
    escolhido = est.get_backdoor_variables()
    if escolhido:
        assert valido_porta_dos_fundos(g, t, y, set(escolhido)), (t, y, escolhido)
    assert bool(minimos) == bool(est.estimands.get("backdoor")), (t, y)
    return {"porta_dos_fundos": minimos or None, "porta_da_frente": sorted(fd) or None,
            "instrumental": sorted(iv) or None, "identificavel": bool(minimos or fd or iv)}


def tabelas_md(h: dict, r: dict, origem: dict) -> str:
    out = ["| Variável | Papel na cadeia | Observabilidade, no cenário mais exigente |", "| --- | --- | --- |"]
    for n, papel in h["papeis"].items():
        obs = "latente, medida por outra variável" if n in h.get("latentes", []) else (
            "difícil de observar, julgamento a conferir" if n in h["dificeis"] else "a levantar")
        out.append(f"| `{n}` | {papel} | {obs} |")
    out += ["", "| Seta | Origem |", "| --- | --- |"]
    out += [f"| `{a}` para `{b}` | {origem.get((a, b), PROPOSTA)} |" for a, b in h["arestas"]]
    out += ["", "| Cenário de observação | Identificável | Porta dos fundos, conjuntos mínimos de ajuste | Porta da frente, pelos mediadores | Variável instrumental |",
            "| --- | --- | --- | --- | --- |"]
    fmt = lambda v: ", ".join(f"`{x}`" for x in v) if v else "não"
    fmt_bd = lambda v: "não" if v is None else " ou ".join(
        "sem ajuste" if not s else "{" + ", ".join(f"`{x}`" for x in s) + "}" for s in v)
    for rot, v in r.items():
        out.append(f"| {rot} | {'sim' if v['identificavel'] else 'não'} | {fmt_bd(v['porta_dos_fundos'])} | "
                   f"{fmt(v['porta_da_frente'])} | {fmt(v['instrumental'])} |")
    return "\n".join(out) + "\n"


def _cor(papel: str) -> str:
    return next((c for k, c in COR if k in papel), "#FFFFFF")


def figura(dados: dict, rotulo: dict, enunciado: dict, cabecalho: str, saida: Path) -> None:
    """One graph per hypothesis, rendered apart and stacked, so every box starts at the left margin."""
    base = ['digraph G {', '  rankdir=LR; newrank=true; nodesep=0.25; ranksep=0.45;',
            '  graph [fontname="Times New Roman", fontsize=16, labeljust=l];',
            '  node [shape=box, style="rounded,filled", fontname="Times New Roman", fontsize=11, color="#404040"];',
            '  edge [color="#404040"];']
    textos = ['digraph cab { graph [fontname="Times New Roman", fontsize=18, labeljust=l, labelloc=t];\n'
              f'  label="{cabecalho}"; n [style=invis, width=0.01, height=0.01, label=""]; }}']
    for nome, h in dados.items():
        L = list(base)
        L.append(f'  subgraph cluster_{nome} {{ label="{enunciado[nome]}"; fontsize=14; color="#808080"; style=rounded;')
        for n, papel in h["papeis"].items():
            extra = ', penwidth=2.5' if n == h["tratamento"] else ""
            if n in h["latentes"] or ("confusão" in papel and "gatilho" not in papel):
                extra += ', style="rounded,filled,dashed"'
            L.append(f'    {nome}_{n} [label="{rotulo[n]}", fillcolor="{_cor(papel)}"{extra}];')
        for a in h["arestas"]:
            doc = a["origem"] != PROPOSTA
            est = 'penwidth=2, color="#000000", label=" documentada", fontname="Times New Roman", fontsize=10' if doc \
                else 'style=dashed, color="#808080"'
            L.append(f'    {nome}_{a["de"]} -> {nome}_{a["para"]} [{est}];')
        L += ["  }", "}"]
        textos.append("\n".join(L))
    # the legend lists only the roles present in this figure
    presentes = {next((k for k, _ in COR if k in p), None) for h in dados.values() for p in h["papeis"].values()}
    linhas = []
    for k, c in [(k, c) for k, c in COR if k in presentes]:
        estilo = ' STYLE="dashed,rounded"' if k == "confusão" else ' STYLE="rounded"'
        linhas.append((f'<TD BORDER="1" BGCOLOR="{c}"{estilo} WIDTH="40" HEIGHT="20"> </TD>', EXPLICA[k]))
    linhas.append(('<TD BORDER="3" BGCOLOR="#FFFFFF" STYLE="rounded" WIDTH="40" HEIGHT="20"> </TD>',
                   "Borda grossa: tratamento, a variável cujo efeito a hipótese testa"))
    linhas.append(('<TD BORDER="1" BGCOLOR="#FFFFFF" STYLE="dashed,rounded" WIDTH="40" HEIGHT="20"> </TD>',
                   "Borda tracejada: fator de confusão, ou resultado que não se observa diretamente"))
    linhas.append(('<TD><B>━━━▶</B></TD>', "Seta preta contínua, marcada como documentada: relação com caso documentado em fonte conferida"))
    linhas.append(('<TD><FONT COLOR="#808080">- - - ▶</FONT></TD>', "Seta cinza tracejada: relação proposta, ainda a fundamentar em literatura"))
    corpo = "".join(f'<TR>{a}<TD ALIGN="LEFT">{b}</TD></TR>' for a, b in linhas)
    textos.append('digraph legenda { graph [fontname="Times New Roman", fontsize=14, labeljust=l];\n'
                  '  node [fontname="Times New Roman"];\n'
                  '  subgraph cluster_legenda { label="Como ler"; color="#808080"; style=rounded;\n'
                  '    legenda [shape=plaintext, fontsize=12, label=<<TABLE BORDER="0" CELLSPACING="6" CELLPADDING="2">'
                  + corpo + '</TABLE>>]; } }')
    (saida / "grafos.dot").write_text("\n\n".join(textos), encoding="utf-8")
    partes = []
    for texto in textos:
        png = subprocess.run(["dot", "-Tpng", "-Gdpi=150"], input=texto.encode(), capture_output=True, check=True).stdout
        partes.append(Image.open(io.BytesIO(png)).convert("RGB"))
    margem = 16
    img = Image.new("RGB", (max(p.width for p in partes), sum(p.height for p in partes) + margem * len(partes)), "white")
    y = 0
    for p in partes:
        img.paste(p, (0, y))
        y += p.height + margem
    img.save(saida / "grafos.png")


def executar(hipoteses: dict, origem: dict, rotulo: dict, enunciado: dict, cabecalho: str, saida: Path) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    resultado = {}
    for nome, h in hipoteses.items():
        g = nx.DiGraph(h["arestas"])
        assert nx.is_directed_acyclic_graph(g), nome
        assert set(g.nodes) == set(h["papeis"]), (nome, set(g.nodes) ^ set(h["papeis"]))
        latentes = set(h.get("latentes", []))
        todos = sorted(set(g.nodes) - latentes)
        cenarios = {"todas as variáveis observadas": []}
        for k in range(1, len(h["dificeis"]) + 1):
            for comb in itertools.combinations(h["dificeis"], k):
                cenarios["sem " + ", ".join(comb)] = list(comb)
        r = {rot: identificar(g, h["tratamento"], h["resultado"], [n for n in todos if n not in falt])
             for rot, falt in cenarios.items()}
        resultado[nome] = {"enunciado": h["enunciado"], "tratamento": h["tratamento"], "resultado": h["resultado"],
                           "papeis": h["papeis"],
                           "arestas": [{"de": a, "para": b, "origem": origem.get((a, b), PROPOSTA)} for a, b in h["arestas"]],
                           "latentes": sorted(latentes), "dificeis_de_observar": h["dificeis"], "cenarios": r}
        (saida / f"{nome}_tabelas.md").write_text(tabelas_md(h, r, origem), encoding="utf-8")
        (saida / f"{nome}.dot").write_text("digraph " + nome + " {\n  rankdir=LR;\n"
                                           + "".join(f"  {a} -> {b};\n" for a, b in h["arestas"]) + "}\n", encoding="utf-8")
        print(nome)
        for rot, v in r.items():
            print(f"  {rot}: identificavel={v['identificavel']} fundos={v['porta_dos_fundos']} "
                  f"frente={v['porta_da_frente']} iv={v['instrumental']}")
    (saida / "identificacao.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    figura(resultado, rotulo, enunciado, cabecalho, saida)
    print("figura", saida / "grafos.png")
    return resultado
