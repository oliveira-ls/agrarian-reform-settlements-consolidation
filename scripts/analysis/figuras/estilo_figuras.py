"""Figure style shared by the articles, adapted from the typed-decision-models article to the SCITEPRESS
two-column template: one column is 7.5 cm (2.95 in), the full text width is 15.8 cm (6.22 in). Figures are
drawn at the final width, so font sizes are set for print, not scaled down afterwards.

Conventions: no overall title (the message goes in the LaTeX caption); axis labels in full words with unit
or meaning; an arrow from worse to better; shaded regions only from a criterion computed on the data, with
a direct annotation in the region's colour; thresholds as dashed lines with the value written beside them.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401
import matplotlib.transforms  # noqa: E402,F401

for nome in ("lmroman10-regular.otf", "lmroman10-bold.otf"):
    for base in (Path.home() / ".TinyTeX/texmf-dist/fonts/opentype/public/lm", Path("/usr/share/texmf/fonts/opentype/public/lm"),
                 Path("/usr/share/texlive/texmf-dist/fonts/opentype/public/lm")):
        if (base / nome).exists():
            font_manager.fontManager.addfont(str(base / nome))
            break

plt.rcParams.update({"font.family": ["Latin Modern Roman", "DejaVu Serif"], "mathtext.fontset": "cm", "font.size": 8,
                     "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "legend.fontsize": 6.5, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#DDDDDD", "grid.linewidth": 0.5, "axes.linewidth": 0.6, "lines.linewidth": 1.2,
                     "legend.frameon": False, "pdf.fonttype": 42})

COLUNA, LARGURA = 2.95, 6.22  # inches
INK, MUTED = "#14213D", "#666666"
SERIES = ["#C2620F", "#8FB3DB", "#5B8C5A", "#7A5195", "#2F6FB0", "#1B3F6B"]
NEUTRA = "#9A9A9A"
VERDE, VERMELHO, OURO = "#5B8C5A", "#B5452E", "#E0A100"
TRACO = (0, (4, 3))


def seta(ax, inicio, fim, texto, fontsize=7):
    """Arrow from worse to better, in axes fraction."""
    ax.annotate("", xy=fim, xytext=inicio, xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.6", color=INK, lw=1.0))
    ax.annotate(texto, xy=fim, xytext=(3, 0), textcoords="offset points", xycoords="axes fraction",
                fontsize=fontsize, color=INK, va="center")


def salvar(fig, pasta: Path, nome: str, rect=None):
    pasta.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=rect) if rect else fig.tight_layout()
    fig.savefig(pasta / f"{nome}.pdf", dpi=360)
    fig.savefig(pasta / f"{nome}.png", dpi=360)
    plt.close(fig)
