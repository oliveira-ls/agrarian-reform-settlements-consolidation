"""Figures of Article 3 in the shared style (estilo_figuras.py, SCITEPRESS widths, 360 dpi), from the saved results only.

Each figure reads on its own: regions computed from the data are shaded in alpha with a direct note in their colour,
arrows show which side is better and where the article stands, thresholds are dashed with their value. Writes PDF
(vector, used in the article) and PNG of each figure to OUT_DIR. No result is recomputed except aggregations. The
aggregates that a figure computes and the text cites (the regional validation against published plot surveys and the
electricity states at each reference margin) are written to data/processed/artigo_03/resultados/figuras/
agregados_figuras.json, so they can be checked without reading the figure.

Run from the repository root after the two chains, with the public data release in DADOS_BRUTOS and the TMP_DIR of the
chains (perimetros_universo.parquet and dou/ with the narrow rule, the links and the broad extraction).

Usage: python3 scripts/analysis/artigo_03/figuras/figuras_a3.py DADOS_BRUTOS TMP_DIR OUT_DIR
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import estilo_figuras as ef
import matplotlib.pyplot as plt
import nucleo21 as nu
from matplotlib.patches import FancyBboxPatch

ESTADO_COR = [ef.VERDE, ef.OURO, ef.VERMELHO]
ESTADO_NOME = ["provided", "undetermined", "not provided"]
CLASSES = [("antes_do_prazo", "before the deadline"), ("vencido_ate_2017", "past the deadline\nby 1 Jun 2017"),
           ("vencido_depois_2017", "past the deadline\nafter 1 Jun 2017")]
pct = plt.FuncFormatter(lambda v, _: f"{v:.0%}")
O = Path("data/processed/artigo_03")
AGREGADOS = {}


def le_json(p):
    return json.loads(Path(p).read_text())


def classe_legal(datas):
    v15 = pd.to_datetime(datas, dayfirst=True) + pd.DateOffset(years=15)
    return np.where(v15 <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v15 <= pd.Timestamp(2026, 11, 3), "vencido_depois_2017", "antes_do_prazo"))


def nota(ax, x, y, texto, cor=ef.INK, **kw):
    ax.text(x, y, texto, transform=ax.transAxes, fontsize=kw.pop("fontsize", 6), color=cor, **kw)


def barras_estado(ax, linhas, titulo, rotulos=True):
    y = np.arange(len(linhas))[::-1]
    for (_, cont), yy in zip(linhas, y):
        tot, esq = sum(cont), 0
        for j, v in enumerate(cont):
            f = v / tot
            ax.barh(yy, f, left=esq, color=ESTADO_COR[j], height=0.64, edgecolor="white", linewidth=0.5)
            if f >= 0.10:
                ax.text(esq + f / 2, yy, f"{f:.0%}", ha="center", va="center", fontsize=6, color="white" if j != 1 else ef.INK)
            esq += f
    ax.set_yticks(y)
    ax.set_yticklabels([r for r, _ in linhas] if rotulos else [], fontsize=6.5)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(pct)
    ax.grid(axis="y", visible=False)
    ax.set_title(titulo, loc="left")


def legenda_estados(fig, y=-0.01):
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in ESTADO_COR]
    fig.legend(h, ESTADO_NOME, loc="lower center", ncol=3, bbox_to_anchor=(0.5, y))


def fig_estados(t, out):
    fig, eixos = plt.subplots(2, 2, figsize=(ef.LARGURA, 3.5), sharey=True)
    cols = (("estado_agua", "(a) water, registered rule"), ("estado_agua_k1.48", "(b) water, bounded vacancy, adopted"),
            ("estado_energia", "(c) electricity, margin 0.10"), ("estado_acesso", "(d) access, margin 0.10"))
    for ax, (col, tit) in zip(eixos.ravel(), cols):
        linhas = [(nome, [int((t[t.classe == c][col] == k).sum()) for k in (0, 1, 2)]) for c, nome in CLASSES]
        barras_estado(ax, linhas, tit)
    for ax in eixos[1]:
        ax.set_xlabel("share of the projects of each legal class")
    a, b = (t.estado_agua == 1).mean(), (t["estado_agua_k1.48"] == 1).mean()
    eixos[0, 0].annotate("", xy=(1.08, 0.5), xytext=(0.98, 0.5), xycoords="axes fraction", arrowprops=dict(arrowstyle="-|>", color=ef.INK, lw=1.0))
    fig.text(0.5, 0.985, f"bounding the vacancy ($k=1.48$): undetermined water falls from {a:.0%} to {b:.0%} of the projects", ha="center", va="top", fontsize=6.5, color=ef.SERIES[0])
    legenda_estados(fig)
    ef.salvar(fig, out, "fig_estados", rect=(0, 0.05, 1, 0.95))


def fig_largura_k(aplic, cob, cal, out):
    ks = [("0.72", "0.72"), ("1.0", "1"), ("1.48", "1.48"), ("2.58", "2.58"), ("inf", "no bound")]
    x = np.arange(len(ks))
    larg = [aplic[k]["largura_mediana"] for k, _ in ks]
    nd = [aplic[k]["estados"][1] for k, _ in ks]
    fig, ax = plt.subplots(figsize=(ef.COLUNA, 2.5))
    ax.axvspan(-0.3, 2.3, color=ef.SERIES[4], alpha=0.10, lw=0)
    nota(ax, 0.03, 0.97, "range supported by the data:\nmedian to 95th percentile\nof the vacancy ratio", ef.SERIES[4], va="top", fontsize=5.5)
    ax.plot(x, larg, "-o", color=ef.SERIES[5], ms=3.5)
    for xi, (l, n) in enumerate(zip(larg, nd)):
        ax.annotate(f"{n:,} undet.", (xi, l), textcoords="offset points", xytext=(0, 6) if xi < 4 else (-4, -10), fontsize=5, ha="center" if xi < 4 else "right", color=ef.MUTED)
    ax.annotate("adopted", xy=(2, larg[2]), xytext=(1.2, 0.33), fontsize=6.5, color=ef.SERIES[0],
                arrowprops=dict(arrowstyle="-|>", color=ef.SERIES[0], lw=0.9))
    ax.annotate("registered rule", xy=(4, larg[4]), xytext=(3.55, 0.62), fontsize=6, color=ef.INK, ha="right",
                arrowprops=dict(arrowstyle="-|>", color=ef.INK, lw=0.8))
    ax.set_xticks(x)
    ax.set_xticklabels([r for _, r in ks])
    ax.set_xlabel("bound $k$: project vacancy rate at most $k$ times\nthe rate of the rest of the tract")
    ax.set_ylabel("median width of the water interval")
    ax.set_ylim(0, 0.65)
    ef.seta(ax, (0.60, 0.72), (0.60, 0.52), "narrower is better", fontsize=5.5)
    cobs = [cob["0.1"][k]["cobertura_media"] for k, _ in ks]
    nota(ax, 0.03, 0.04, "simulated coverage, 10% error: " + ", ".join(f"{c:.3f}" for c in cobs), ef.MUTED, fontsize=4.8)
    ef.salvar(fig, out, "fig_largura_k")


def fig_margem(sim, t, marg, out):
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(ef.LARGURA, 2.45), gridspec_kw={"width_ratios": [1, 1.05]})
    u = [r for r in sim["uniforme"] if r["corte"] == 0.5]
    m = [r["margem"] for r in u]
    ax.axvspan(0.10, 0.13, color=ef.VERDE, alpha=0.15, lw=0)
    nota(ax, 0.88, 0.30, "no false\n“provided”", ef.VERDE, ha="center", fontsize=5.5)
    ax.plot(m, [r["falso_atendido_media"] for r in u], "-o", color=ef.VERMELHO, ms=3.5, label="mean per replicate")
    ax.plot(m, [r["falso_atendido_max"] for r in u], ":", color=ef.VERMELHO, label="worst of 200 replicates")
    ax.axvline(0.10, color=ef.INK, ls=ef.TRACO, lw=0.8)
    ax.text(0.097, 30, "floor 0.10", fontsize=6, color=ef.INK, ha="right")
    ax.set_xlim(-0.005, 0.13)
    ax.set_xlabel("margin $M$ added to the upper bound")
    ax.set_ylabel(f"false “provided” (of {sim['parametros']['projetos']:,})")
    ax.set_title("(a) synthetic deprivation, error up to 0.10", loc="left")
    ax.legend(loc="upper right", fontsize=5.5)
    ef.seta(ax, (0.35, 0.80), (0.60, 0.80), "safer")
    m2, m3 = marg["cadunico_com_sem_medidor"]["margem_aplicada"], marg["censo_agro_2017"]["margem_aplicada"]
    margens = [(0.10, "0.10, applied\n(Single Registry)"), (m2, f"{m2:.3f}, meterless\nas deprived"), (m3, f"{m3:.3f}, 2017\nAgric. Census")]
    linhas = [(rot, [int((nu.estados(t.energia_lo, t.energia_hi, margem=mm) == k).sum()) for k in (0, 1, 2)]) for mm, rot in margens]
    AGREGADOS["energia_por_margem"] = {f"{mm:.4f}".rstrip("0"): {"atendido": c[0], "nao_determinado": c[1], "nao_atendido": c[2],
                                                                  "projetos": len(t)} for (mm, _), (_, c) in zip(margens, linhas)}
    barras_estado(bx, linhas, "(b) electricity states by margin")
    bx.set_xlabel(f"share of the {len(t):,} projects")
    bx.annotate("adopted", xy=(1.0, 2), xytext=(1.04, 2), xycoords=("axes fraction", "data"), fontsize=6, color=ef.SERIES[0], va="center")
    legenda_estados(fig)
    ef.salvar(fig, out, "fig_margem", rect=(0, 0.07, 1, 1))


def fig_curvas(c0, c1, out):
    fig, eixos = plt.subplots(1, 2, figsize=(ef.LARGURA, 2.55), sharey=True)
    for ax, (c, tit) in zip(eixos, ((c0, f"(a) registered rule: {c0['projetos_nao_determinados']:,} undetermined"),
                                    (c1, f"(b) bounded vacancy: {c1['projetos_nao_determinados']:,} undetermined"))):
        for fixo, cor in zip((0, 10, 30), (ef.SERIES[4], ef.SERIES[0], ef.SERIES[3])):
            r = [x for x in c["curvas"] if x["custo_fixo"] == fixo]
            y = [x["decididos_esperados"] / c["projetos_nao_determinados"] for x in r]
            ax.plot([x["teto"] for x in r], y, "-o", ms=3, color=cor, label=f"{fixo} forms" if fixo else "no fixed cost")
            if fixo == 0:
                ax.annotate(f"{y[-1]:.0%}", (4393, y[-1]), textcoords="offset points", xytext=(-14, 4), fontsize=6, color=cor)
        ax.axvspan(4393 * 0.92, 4393 * 1.08, color=ef.MUTED, alpha=0.12, lw=0)
        ax.set_xscale("log")
        ax.set_xticks([500, 1000, 2000, 4393])
        ax.set_xticklabels(["500", "1,000", "2,000", "4,393"])
        ax.minorticks_off()
        ax.yaxis.set_major_formatter(pct)
        ax.set_xlabel("budget of field forms")
        ax.set_title(tit, loc="left")
    nota(eixos[1], 0.97, 0.03, "grey band: forms in the\n2026-2027 work plan", ef.MUTED, ha="right", fontsize=5.5)
    eixos[0].set_ylabel("undetermined projects expected\nto become decided")
    ef.seta(eixos[0], (0.10, 0.55), (0.10, 0.88), "better")
    eixos[0].legend(title="fixed cost per visited project", loc="upper left", bbox_to_anchor=(0.18, 0.98), fontsize=5.5, title_fontsize=5.5)
    ef.salvar(fig, out, "fig_curvas_custo")


def caixa(ax, x, y, texto, cor, w=0.2, h=0.13):
    b = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.01,rounding_size=0.02", fc="white", ec=cor, lw=1.2, zorder=3)
    ax.add_patch(b)
    ax.text(x, y, texto, ha="center", va="center", fontsize=6.5, color=ef.INK, zorder=4)
    return b


def seta_dag(ax, a, b, pa, pb, cor=ef.MUTED, curva=0.0, lw=1.0):
    # arrow clipped at the borders of the two boxes
    ax.annotate("", xy=b, xytext=a, zorder=2, arrowprops=dict(arrowstyle="-|>", color=cor, lw=lw, patchA=pa, patchB=pb,
                                                              shrinkA=1, shrinkB=1, connectionstyle=f"arc3,rad={curva}", mutation_scale=9))


def rotulo(ax, x, y, texto, cor):
    ax.text(x, y, texto, fontsize=6, color=cor, ha="center", va="center", zorder=5,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))


def fig_dag(causal, out):
    fig, ax = plt.subplots(figsize=(ef.LARGURA * 0.62, 2.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    pos = {"comum": (0.5, 0.9), "acesso": (0.12, 0.52), "energia": (0.5, 0.52), "agua": (0.88, 0.52)}
    caixas = {"comum": caixa(ax, *pos["comum"], "common causes, adjusted for:\ndistance to town, regional office, age and size", ef.MUTED, w=0.9, h=0.15)}
    for k, rot in (("acesso", "access"), ("energia", "electricity"), ("agua", "water")):
        caixas[k] = caixa(ax, *pos[k], rot, ef.SERIES[5], w=0.15, h=0.11)
        seta_dag(ax, (pos[k][0], pos["comum"][1]), pos[k], caixas["comum"], caixas[k], cor="#C4C4C4")
    e = lambda k: f"{causal[k]['efeito']:.2f} [{causal[k]['ic95'][0]:.2f}, {causal[k]['ic95'][1]:.2f}]"
    ok = lambda k: causal[k]["ic95"][0] > 0 and all(v.get("aprovado", True) for v in causal[k]["refutacao"].values())
    cor = lambda k: ef.SERIES[0] if ok(k) else ef.NEUTRA
    seta_dag(ax, pos["acesso"], pos["energia"], caixas["acesso"], caixas["energia"], cor=cor("acesso_para_energia"), lw=1.3)
    seta_dag(ax, pos["energia"], pos["agua"], caixas["energia"], caixas["agua"], cor=cor("energia_para_agua"), lw=1.3)
    seta_dag(ax, pos["acesso"], pos["agua"], caixas["acesso"], caixas["agua"], cor=cor("acesso_para_agua_total"), curva=0.45, lw=1.3)
    rotulo(ax, 0.31, 0.63, e("acesso_para_energia") + ("" if ok("acesso_para_energia") else "\nnot sustained"), cor("acesso_para_energia"))
    rotulo(ax, 0.69, 0.63, e("energia_para_agua"), cor("energia_para_agua"))
    rotulo(ax, 0.5, 0.2, "total effect of access on water " + e("acesso_para_agua_total"), cor("acesso_para_agua_total"))
    nota(ax, 0.5, 0.02, "effect per unit share with 95% interval; orange: survives every refutation,\ngrey: not sustained (solid) or common cause adjusted for (light)", ef.MUTED, fontsize=5.2, ha="center")
    ef.salvar(fig, out, "fig_dag")


def fig_h4(conf, out):
    fig, bx = plt.subplots(figsize=(ef.COLUNA * 1.15, 1.9))
    h4 = conf["h4"]
    y = np.arange(3)[::-1]
    for yy, r, lo, hi in zip(y, h4["correlacoes"], h4["ic9833_inf"], h4["ic9833_sup"]):
        dep = lo > 0 or hi < 0
        c = ef.SERIES[4] if dep else ef.NEUTRA
        bx.errorbar(r, yy, xerr=[[r - lo], [hi - r]], fmt="o", color=c, ms=4, capsize=2.5, lw=1.1)
        bx.text(hi + 0.01, yy, "dependent" if dep else "not detected\n(not independence)", fontsize=5.5, color=c, va="center")
    bx.axvline(0, color=ef.INK, ls=ef.TRACO, lw=0.8)
    bx.set_xlim(-0.1, 0.5)
    bx.set_ylim(-0.6, 2.6)
    bx.set_yticks(y)
    bx.set_yticklabels(["water and\nelectricity", "water and\naccess", "electricity\nand access"], fontsize=6.5)
    bx.set_xlabel("partial correlation, 98.33% interval")
    bx.grid(axis="y", visible=False)
    ef.salvar(fig, out, "fig_h4")


def fig_testes(conf, out):
    fig, ax = plt.subplots(figsize=(ef.COLUNA, 1.95))
    ax.axvspan(0, 0.06, color=ef.VERDE, alpha=0.10, lw=0)
    nota(ax, 0.97, 0.05, "the added variable\nimproves prediction", ef.VERDE, ha="right", va="bottom", fontsize=5.5)
    itens = [("H2: regional office\nbeyond age", conf["h2"], "holds"), ("H3: legal class\nbeyond purity", conf["h3"], "does not hold")]
    for yy, (rot, r, res) in zip((1, 0), itens):
        cor = ef.SERIES[4] if r["ic95"][0] > 0 else ef.NEUTRA
        ax.errorbar(r["ganho"], yy, xerr=[[r["ganho"] - r["ic95"][0]], [r["ic95"][1] - r["ganho"]]], fmt="o", color=cor, ms=4, capsize=2.5)
        ax.text(r["ganho"], yy + 0.25, f"{r['ganho']:.4f}, {res}", fontsize=5.5, color=cor, ha="center")
    ax.axvline(0, color=ef.INK, ls=ef.TRACO, lw=0.8)
    ax.set_xlim(-0.01, 0.06)
    ax.set_yticks([1, 0])
    ax.set_yticklabels([r for r, _, _ in itens], fontsize=6.5)
    ax.set_ylim(-0.6, 1.7)
    ax.set_xlabel("gain in mean log loss,\nconfirmatory part")
    ax.grid(axis="y", visible=False)
    ef.salvar(fig, out, "fig_testes")


def fig_funil(td, out):
    e = pd.read_parquet(td / "estreita/regra_estreita.parquet")
    lig = pd.read_parquet(td / "estreita/ligacoes.parquet")
    n_amplo = len(pd.read_parquet(td / "dou_s01_amplo.parquet", columns=["r1"]))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dou"))
    from h1_publicacao import referencia  # agent census with the human answer wherever people read the act
    ref = int((referencia(td).ref == "Sim").sum())
    etapas = [("broad extraction", n_amplo), ("INCRA, consolidation\noutside unit names", len(e)),
              ("reference: decides on\na named project", ref), ("narrow rule", int(e.estreita.sum())),
              ("acts linked to a project", int(lig[lig.cd_sipra.notna()].linha_parquet.nunique())), ("distinct projects", int(lig.cd_sipra.nunique()))]
    fig, ax = plt.subplots(figsize=(ef.COLUNA, 2.4))
    y = np.arange(len(etapas))[::-1]
    ax.barh(y, [v for _, v in etapas], color=[ef.SERIES[1]] * 3 + [ef.SERIES[4]] * 3, height=0.62)
    for yy, (_, v) in zip(y, etapas):
        ax.text(v + 40, yy, f"{v:,}", va="center", fontsize=6.5, color=ef.INK)
    ax.set_yticks(y)
    ax.set_yticklabels([r for r, _ in etapas], fontsize=6.5)
    ax.set_xlabel("count, Official Gazette 2002 to 2026", loc="right")
    ax.set_xlim(0, max(v for _, v in etapas) * 1.25)
    ax.grid(axis="y", visible=False)
    nota(ax, 0.97, 0.30, "light: candidates, read by the model\nand audited by four people\ndark: what the article counts\nlink precision 0.96", ef.SERIES[4], ha="right", fontsize=5.5)
    ef.salvar(fig, out, "fig_funil_dou")


def fig_vacancia(m, cal, out):
    fig, ax = plt.subplots(figsize=(ef.COLUNA, 2.35))
    x = np.clip(m.m.to_numpy(), 0, 4)
    ax.axvspan(cal["k50"], cal["k95"], color=ef.SERIES[4], alpha=0.12, lw=0)
    ax.hist(x, bins=np.linspace(0, 4, 41), weights=m.d_s_proj / m.d_s_proj.sum(), color=ef.SERIES[1], edgecolor="white", lw=0.4)
    ax.axvline(1, color=ef.MUTED, lw=0.6)
    for q, rot in ((cal["k50"], "median\n0.72"), (cal["k95"], "95th pct.\n1.48, adopted")):
        ax.axvline(q, color=ef.INK, ls=ef.TRACO, lw=0.8)
        ax.text(q + 0.06, 0.142, rot, fontsize=5.8, color=ef.INK, va="top")
    ax.set_ylim(0, 0.15)
    ax.annotate("worst case of the\nregistered rule: no bound", xy=(3.95, 0.012), xytext=(2.15, 0.112), fontsize=5.8, color=ef.VERMELHO,
                arrowprops=dict(arrowstyle="-|>", color=ef.VERMELHO, lw=0.8))
    ax.text(1.03, 0.006, "same rate", fontsize=5, color=ef.MUTED, rotation=90, va="bottom")
    ax.set_xlabel("vacancy rate of project-dominated tracts\nover rural tracts without a project")
    ax.set_ylabel("share of dwellings")
    nota(ax, 0.97, 0.30, f"{cal['municipios']:,} municipalities\nvalues above 4 drawn at 4", ef.MUTED, ha="right", fontsize=5.3)
    ef.salvar(fig, out, "fig_vacancia")


RGINT_NORTE_MG = {"Montes Claros"}
RGINT_TRIANGULO = {"Uberlândia", "Uberaba", "Patos de Minas"}


def regiao_intermediaria_mg(brutos, t, per):
    # intermediate region (IBGE 2017) of each Minas Gerais project, by its representative point
    g = gpd.read_parquet(per)[["cd_sipra", "geometry"]]
    g = g[g.cd_sipra.isin(t.cd_sipra[t.sr.str.contains("MINAS GERAIS")])]
    g = g.assign(geometry=g.geometry.representative_point())
    s = gpd.read_parquet(brutos / "ibge_malha_setores_2022/MG_setores_CD2022.parquet", columns=["NM_RGINT", "geometry"]).to_crs(g.crs)
    j = gpd.sjoin(g, s, how="left", predicate="within").drop_duplicates("cd_sipra")
    return t.cd_sipra.map(j.set_index("cd_sipra").NM_RGINT)


def fig_validade(t, out):
    def agg(mask):
        g = t[mask]
        w = g.dom / g.dom.sum()
        return {c: float((g[c] * w).sum()) for c in ("energia_lo", "energia", "energia_hi", "agua_lo_k1.48", "agua_hi_k1.48")} | {"n": len(g)}
    linhas = [("Southern Pará (Marabá)", agg(t.sr.str.contains("SUL DO PAR")), 0.1493, (0.030, 0.056)),
              ("Northern Minas Gerais", agg(t.rgint.isin(RGINT_NORTE_MG)), 0.172, (0.042, 0.206)),
              ("Western Minas Gerais", agg(t.rgint.isin(RGINT_TRIANGULO)), 0.015, (0.048, 0.353))]
    AGREGADOS["validade"] = {r: {**a, "publicado_sem_energia": pub, "publicado_agua": list(faixa)} for r, a, pub, faixa in linhas}
    ys = (2, 1, 0)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(ef.LARGURA, 2.2), sharey=True)
    for eixo, (lo, hi, tit) in ((ax, ("energia_lo", "energia_hi", "(a) without electricity")),
                                (bx, ("agua_lo_k1.48", "agua_hi_k1.48", "(b) water deprivation"))):
        for yy, (rot, a, pub, faixa) in zip(ys, linhas):
            eixo.fill_betweenx([yy - 0.11, yy + 0.11], a[lo], a[hi], color=ef.SERIES[4], alpha=0.22, lw=0)
            if eixo is ax:
                eixo.plot([a["energia"]] * 2, [yy - 0.15, yy + 0.15], color=ef.SERIES[4], lw=1.4)
                eixo.plot(pub, yy, "D", color=ef.SERIES[0], ms=3.8)
            else:
                eixo.plot(faixa, [yy, yy], color=ef.SERIES[0], lw=1.4)
        eixo.set_title(tit, loc="left")
        eixo.xaxis.set_major_formatter(pct)
        eixo.set_xlim(0, 0.6)
        eixo.grid(axis="y", visible=False)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{r}\n({a['n']} projects)" for r, a, _, _ in linhas], fontsize=6)
    ax.set_ylim(-1.35, 2.6)
    nota(ax, 0.98, 0.03, "blue band: 500 m to 0 m tolerance to a meter\nblue tick: 100 m, the article's measure\norange: published plot surveys\n(2018 in Minas Gerais, 2019-2021 in Marabá)", ef.MUTED, ha="right", fontsize=5.0)
    nota(bx, 0.98, 0.03, "blue band: interval with bounded vacancy\norange: published range, no source\nup to unsafe source", ef.MUTED, ha="right", fontsize=5.0)
    nota(ax, 0.03, 0.40, "\u2193 western Minas Gerais: published far below the band,\nthe measure overstates deprivation", ef.SERIES[0], fontsize=5.3)
    ef.salvar(fig, out, "fig_validade")


def fig_mapa(brutos, t, per, out):
    g = gpd.read_parquet(per)[["cd_sipra", "geometry"]]
    g = g.assign(geometry=g.geometry.representative_point()).merge(t, on="cd_sipra")
    uf = gpd.read_parquet(brutos / "ibge_malha_municipal_2024/BR_Municipios_2024.parquet", columns=["SIGLA_UF", "geometry"])
    uf = uf.dissolve("SIGLA_UF").simplify(0.05)
    fig, eixos = plt.subplots(1, 3, figsize=(ef.LARGURA, 2.75), gridspec_kw={"wspace": 0.02})
    for ax, (col, tit) in zip(eixos, (("estado_agua_k1.48", "(a) water"), ("estado_energia", "(b) electricity"), ("estado_acesso", "(c) access"))):
        uf.plot(ax=ax, color="#F2F2F2", edgecolor="#BBBBBB", lw=0.3)
        for k in (0, 1, 2):
            s = g[g[col] == k]
            ax.scatter(s.geometry.x, s.geometry.y, s=0.7, color=ESTADO_COR[k], lw=0, rasterized=True)
        ax.set_xlim(-74.2, -34.6)
        ax.set_ylim(-34.0, 5.6)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(tit, loc="left")
        cont = [int((g[col] == k).sum()) for k in (0, 1, 2)]
        nota(ax, 0.02, -0.04, " / ".join(f"{c:,}" for c in cont), ef.MUTED, fontsize=5.3)
    legenda_estados(fig)
    nota(eixos[0], 0.0, -0.14, "each dot is a project; counts: provided / undetermined / not provided", ef.MUTED, fontsize=5.3)
    ef.salvar(fig, out, "fig_mapa", rect=(0, 0.06, 1, 1))


def fig_validacao(val, cob, aplic, out):
    ks = [("0.72", "0.72"), ("1.0", "1"), ("1.48", "1.48"), ("2.58", "2.58"), ("inf", "no\nbound")]
    x = np.arange(len(ks))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(ef.LARGURA, 2.4))
    ax.axhspan(0.95, 1.005, color=ef.VERDE, alpha=0.12, lw=0)
    nota(ax, 0.97, 0.06, "target: 95% or more", ef.VERDE, fontsize=5.5, ha="right")
    ax.plot(x, [val["por_k"][k]["cobertura"] for k, _ in ks], "-o", color=ef.SERIES[4], ms=3.5, label="real data, artificial mixing")
    ax.plot(x, [cob["0.1"][k]["cobertura_media"] for k, _ in ks], "--s", color=ef.SERIES[0], ms=3, label="simulation, synthetic deprivation")
    ax.axvline(2, color=ef.INK, ls=ef.TRACO, lw=0.8)
    ax.text(2.08, 0.962, "adopted", fontsize=6, color=ef.INK)
    ax.set_ylim(0.94, 1.005)
    ax.yaxis.set_major_formatter(pct)
    ax.set_ylabel("intervals covering the truth")
    ax.set_title("(a) coverage of the true water share", loc="left")
    ax.legend(loc="upper left", fontsize=5.5)
    ef.seta(ax, (0.90, 0.55), (0.90, 0.85), "better", fontsize=5.5)
    w_mix = [val["por_k"][k]["largura_mediana"] for k, _ in ks[:4]]
    w_real = [aplic[k]["largura_mediana"] for k, _ in ks[:4]]
    w_sim = [cob["0.1"][k]["largura_mediana"] for k, _ in ks[:4]]
    bx.plot(x[:4], w_mix, "-o", color=ef.SERIES[4], ms=3.5, label="real data, artificial mixing")
    bx.plot(x[:4], w_real, "-^", color=ef.SERIES[5], ms=3.5, label=f"all {sum(aplic['1.48']['estados']):,} projects")
    bx.axvline(2, color=ef.INK, ls=ef.TRACO, lw=0.8)
    bx.set_title("(b) median width: mixing matches the applied result", loc="left")
    bx.set_ylim(0, 0.25)
    bx.text(2.08, 0.02, "adopted", fontsize=6, color=ef.INK)
    bx.set_ylabel("median width of the water interval")
    bx.legend(loc="upper left", fontsize=5.5)
    ef.seta(bx, (0.90, 0.75), (0.90, 0.45), "narrower", fontsize=5.5)
    for e in (ax, bx):
        e.set_xticks(x if e is ax else x[:4])
        e.set_xticklabels([r for _, r in ks] if e is ax else [r for _, r in ks[:4]])
        e.set_xlabel("vacancy bound $k$")
    ef.salvar(fig, out, "fig_validacao")


def main(brutos, tmp, out):
    brutos, tmp, out = Path(brutos), Path(tmp), Path(out)
    per = tmp / "perimetros_universo.parquet"
    r, m = O / "resultados", O / "medidas"
    t = pd.read_parquet(m / "tabela_projeto_k.parquet")
    s = pd.read_csv(O / "auditoria/a_sipra_projetos.csv", usecols=["cd_sipra", "data_criacao"])
    t = t.merge(s, on="cd_sipra").merge(pd.read_csv(O / "amostra/divisao_amostra.csv")[["cd_sipra", "sr"]], on="cd_sipra")
    t["classe"] = classe_legal(t.data_criacao)
    cal = le_json(m / "calibracao_vacancia.json")
    fig_estados(t, out)
    fig_largura_k(le_json(m / "aplicacao_k.json"), le_json(r / "estreitamento/cobertura_k.json"), cal, out)
    fig_margem(le_json(r / "portao3/simulacao_margem.json"), t, le_json(m / "margem_energia.json"), out)
    fig_curvas(le_json(r / "secao9/curvas_custo.json"), le_json(r / "secao9_k148/curvas_custo.json"), out)
    conf = le_json(r / "confirmatoria.json")
    fig_dag(le_json(r / "dependencia/causal.json"), out)
    fig_h4(conf, out)
    fig_testes(conf, out)
    fig_funil(tmp / "dou", out)
    fig_vacancia(pd.read_csv(m / "calibracao_vacancia_m.csv"), cal, out)
    t["rgint"] = regiao_intermediaria_mg(brutos, t, per)
    fig_validade(t, out)
    fig_mapa(brutos, t, per, out)
    fig_validacao(le_json(r / "estreitamento/validacao_mistura.json"), le_json(r / "estreitamento/cobertura_k.json"),
                  le_json(m / "aplicacao_k.json"), out)
    (r / "figuras").mkdir(parents=True, exist_ok=True)
    (r / "figuras/agregados_figuras.json").write_text(json.dumps(AGREGADOS, ensure_ascii=False, indent=1))
    print(sorted(p.name for p in out.glob("*.pdf")))


if __name__ == "__main__":
    main(*sys.argv[1:4])
