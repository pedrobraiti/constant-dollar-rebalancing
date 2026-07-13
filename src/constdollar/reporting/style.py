"""Identidade visual das figuras. Uma paleta, uma semântica, sem exceção.

Verde é bom, vermelho é ruim, cinza é "não dá para afirmar". A cor carrega
informação — não é decoração. Um gráfico em que a cor não significa nada é um
gráfico que mente por omissão.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

INK = "#1b1f24"
GRID = "#d7dde3"
ACCENT = "#1f6feb"
POSITIVE = "#2da44e"
NEGATIVE = "#cf222e"
MUTED = "#8b949e"
BAND = "#9ec5ff"
WARN = "#bf8700"
VIOLET = "#8250df"

PALETTE = [ACCENT, POSITIVE, NEGATIVE, VIOLET, WARN]

# Uma cor fixa por regra, estável em todas as figuras do estudo.
RULE_COLORS = {
    "buy_hold": POSITIVE,
    "constant_dollar": NEGATIVE,
    "dip_only": ACCENT,
    "daily_drop": VIOLET,
    "constant_mix": WARN,
}


def apply_style() -> None:
    plt.rcParams.update(
        {
            # Os rótulos estão cheios de cifrões ("$1 a cada 1%", "$13.8k"). Com o
            # parser de mathtext ligado, o matplotlib lê o primeiro "$" como início
            # de fórmula e quebra. As poucas fórmulas do estudo saem em Unicode.
            "text.parse_math": False,
            "figure.dpi": 120,
            "savefig.dpi": 150,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "axes.edgecolor": INK,
            "axes.labelcolor": INK,
            "axes.titlecolor": INK,
            "axes.titleweight": "bold",
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.7,
            "grid.alpha": 0.8,
            "text.color": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "lines.linewidth": 1.8,
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
        }
    )


def sign_color(value: float) -> str:
    return POSITIVE if value > 0 else NEGATIVE if value < 0 else MUTED


def verdict_color(rule_wins: bool) -> str:
    """Verde quando a regra vence o buy & hold; vermelho quando perde."""
    return POSITIVE if rule_wins else NEGATIVE


def money(value: float) -> str:
    """US$ legível: 1.2M, 45.3k, 892."""
    magnitude = abs(value)
    sign = "-" if value < 0 else ""
    if magnitude >= 1e6:
        return f"{sign}${magnitude / 1e6:,.2f}M"
    if magnitude >= 1e3:
        return f"{sign}${magnitude / 1e3:,.1f}k"
    return f"{sign}${magnitude:,.0f}"
