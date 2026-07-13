"""As figuras. Cada uma existe para provar UMA coisa; se não prova, não entra.

Ordem numerada para casar com a ordem em que aparecem no README.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator

from constdollar.engine.rules import RULE_LABELS
from constdollar.reporting.style import (
    ACCENT,
    BAND,
    GRID,
    INK,
    MUTED,
    NEGATIVE,
    POSITIVE,
    RULE_COLORS,
    VIOLET,
    WARN,
    apply_style,
    money,
)
from constdollar.theory.decomposition import breakeven_vol_curve, required_cash_for_drawdown

FIGURES_DIR = Path("output/figures")

_dollars = FuncFormatter(lambda v, _: money(v))

# Com o mathtext desligado, o formatador padrão do eixo log vaza LaTeX cru
# ("$\mathdefault{10^{1}}$") no rótulo. Os múltiplos saem em texto puro.
_multiples = FuncFormatter(lambda v, _: f"{v:g}×")


def _log_dollars(axis) -> None:
    """Eixo log em dólares: ticks em 1-2-5 por década, sem LaTeX vazando.

    Só a década (10k, 100k) deixaria uma escala de 20 anos com dois rótulos e
    nenhuma referência de leitura no meio. O 1-2-5 é a convenção que resolve isso.
    """
    axis.set_major_locator(LogLocator(base=10.0, subs=(1.0, 2.0, 5.0), numticks=12))
    axis.set_major_formatter(_dollars)
    axis.set_minor_locator(LogLocator(base=10.0, subs="auto", numticks=12))
    axis.set_minor_formatter(FuncFormatter(lambda v, _: ""))


def _save(fig: plt.Figure, name: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / name
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"    {path}")
    return path


def fig_rule_explained(study: dict) -> Path:
    """01 — O que a regra faz, num nome só. A âncora presa enquanto o preço voa."""
    data = study["universes"]["today"]
    panel = data["panel"]
    ticker = "NVDA" if "NVDA" in panel else next(iter(panel))
    prices = panel[ticker]["close"]

    anchor = study["config"].portfolio.anchor_per_stock
    cd = data["stock_results"]["constant_dollar"][ticker].curve
    bh = data["stock_results"]["buy_hold"][ticker].curve

    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [1, 1]}
    )

    top.plot(prices.index, prices / prices.iloc[0] * anchor, color=INK, lw=1.4,
             label=f"{ticker} price (rebased to ${anchor:.0f})")
    top.set_yscale("log")
    top.set_ylabel("Price (log scale)")
    top.set_title(
        f"The rule, in one picture: {ticker} ran {prices.iloc[-1] / prices.iloc[0]:,.0f}x — "
        f"the position never left ${anchor:.0f}",
        loc="left",
    )
    top.legend(loc="upper left")

    bottom.plot(bh.index, bh["equity"], color=POSITIVE, lw=1.6,
                label=f"Buy & hold position value → {money(bh['equity'].iloc[-1])}")
    bottom.plot(cd.index, cd["equity"], color=NEGATIVE, lw=1.6,
                label=f"Constant-dollar position value → {money(cd['equity'].iloc[-1])}")
    bottom.axhline(anchor, color=MUTED, ls="--", lw=1.0, zorder=1)
    bottom.set_yscale("log")
    bottom.set_ylabel("Position value (log scale)")
    bottom.set_xlabel("")
    bottom.legend(loc="upper left")
    _log_dollars(bottom.yaxis)
    bottom.set_title(
        "Every 1% up, it sells $1. The anchor holds — and the compounding is sold away.",
        loc="left",
        fontsize=10,
    )

    return _save(fig, "01_the_rule_explained.png")


def _equity_curves(study: dict, universe_key: str, name: str, title: str) -> Path:
    data = study["universes"][universe_key]
    committed = data["committed_capital"]

    fig, ax = plt.subplots(figsize=(11, 6))

    for rule, portfolio in data["portfolios"].items():
        curve = portfolio["sleeve"]
        ax.plot(
            curve.index,
            curve,
            color=RULE_COLORS[rule],
            lw=1.7,
            label=f"{RULE_LABELS[rule]} → {money(curve.iloc[-1])}",
        )

    full = data["full_curve"]
    ax.plot(
        full.index,
        full,
        color=INK,
        lw=2.2,
        ls="--",
        label=f"Buy & hold, fully invested → {money(full.iloc[-1])}",
    )

    ax.axhline(committed, color=MUTED, lw=1.0, ls=":", zorder=1)
    ax.annotate(
        f"capital committed: {money(committed)}",
        xy=(1.0, committed), xycoords=("axes fraction", "data"),
        xytext=(-4, 5), textcoords="offset points",
        ha="right", va="bottom", color=MUTED, fontsize=8,
    )

    ax.set_yscale("log")
    _log_dollars(ax.yaxis)
    ax.set_ylabel("Portfolio value (log scale)")
    ax.set_title(title, loc="left")
    ax.legend(loc="upper left", fontsize=8.5)

    return _save(fig, name)


def fig_curves_pit2006(study: dict) -> Path:
    """02 — O universo honesto. Nada bate simplesmente comprar as ações."""
    return _equity_curves(
        study,
        "pit2006",
        "02_equity_curves_pit2006.png",
        "Point-in-time universe (top 20 of end-2005): the honest test — "
        "same $6,000, same 20 names, five rules",
    )


def fig_curves_today(study: dict) -> Path:
    """03 — O universo enviesado. A regra é humilhada; e o buy & hold é inflado."""
    return _equity_curves(
        study,
        "today",
        "03_equity_curves_today.png",
        "Hindsight universe (today's top 20): the rule sells the greatest "
        "compounders in history, one dollar at a time",
    )


def fig_identity_check(study: dict) -> Path:
    """04 — A teoria confirmada, e o ponto exato onde ela deixa de valer.

    O painel da direita é o que separa um estudo de um panfleto: mostra que o
    resíduo NÃO é aleatório — ele cresce com o gap overnight, que é a única coisa
    que a forma fechada (rebalanceando no fechamento) não pode capturar e que um
    motor honesto (executando na abertura seguinte) tem obrigatoriamente de sofrer.
    """
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))

    frame = study["universes"]["pit2006"]["identity"]
    exact = frame["exact_pnl"]
    simulated = frame["simulated_pnl"]

    lo = float(min(exact.min(), simulated.min())) * 1.15
    hi = float(max(exact.max(), simulated.max())) * 1.15

    left.plot([lo, hi], [lo, hi], color=MUTED, ls="--", lw=1.3, zorder=1,
              label="perfect agreement")

    gaps = frame["mean_abs_gap"]
    calm = gaps < 0.009
    left.scatter(exact[calm], simulated[calm], s=60, color=ACCENT, zorder=3,
                 edgecolor="white", lw=0.7, label="normal names (mean gap < 0.9%/day)")
    left.scatter(exact[~calm], simulated[~calm], s=95, color=NEGATIVE, zorder=4,
                 edgecolor="white", lw=0.8, marker="D",
                 label="crisis financials (violent overnight gaps)")

    for _, row in frame.iterrows():
        left.annotate(
            row["ticker"], (row["exact_pnl"], row["simulated_pnl"]),
            fontsize=7.5, color=INK, xytext=(5, -3), textcoords="offset points",
        )

    left.set_xlabel("Closed form:   K · Σ(simple returns)")
    left.set_ylabel("Simulated (frictionless, unlimited cash)")
    left.xaxis.set_major_formatter(_dollars)
    left.yaxis.set_major_formatter(_dollars)
    left.set_title("Theory vs. engine, 20 point-in-time names", loc="left")
    left.legend(loc="upper left", fontsize=8)

    median = frame["error_pct"].abs().median()
    left.annotate(
        f"Median error: {median:.1f}%",
        xy=(0.97, 0.06), xycoords="axes fraction", ha="right",
        fontsize=10, fontweight="bold", color=ACCENT,
    )

    # Painel B: o resíduo é explicado pelo gap, e não por ruído.
    both = pd.concat(
        [study["universes"]["pit2006"]["identity"], study["universes"]["today"]["identity"]]
    ).drop_duplicates(subset="ticker")

    right.scatter(
        both["mean_abs_gap"] * 100, both["error_pct"].abs(),
        s=60, color=[NEGATIVE if g > 0.009 else ACCENT for g in both["mean_abs_gap"]],
        edgecolor="white", lw=0.7, zorder=3,
    )
    for _, row in both.iterrows():
        if abs(row["error_pct"]) > 3 or row["mean_abs_gap"] > 0.009:
            right.annotate(
                row["ticker"], (row["mean_abs_gap"] * 100, abs(row["error_pct"])),
                fontsize=7.5, color=INK, xytext=(5, 2), textcoords="offset points",
            )

    right.set_yscale("symlog", linthresh=1)
    right.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}%"))
    right.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    right.set_xlabel("Mean absolute overnight gap  (|open_t / close_t₋₁ − 1|,  % per day)")
    right.set_ylabel("|error| vs closed form  (%)")
    right.set_title("The residual is the gap — not noise, and not a bug", loc="left")
    right.annotate(
        "The closed form rebalances at the CLOSE.\n"
        "A real strategy can only trade at the next OPEN.\n"
        "Where the gap is small, the two agree within ~1%.\n"
        "Where it is violent — the crisis financials, the only\n"
        "three names the rule 'wins' on — they diverge wildly.\n\n"
        "AIG's worst single overnight gap: 61%.",
        xy=(0.04, 0.62), xycoords="axes fraction", fontsize=8.5, color=INK,
    )

    fig.suptitle(
        "The closed form predicts the engine to ~1% on ordinary stocks — and fails precisely where "
        "the rule appears to win.\nAIG's 'victory' is not even the victory the theory promises: "
        "it is dominated by overnight-gap luck.",
        fontsize=11.5, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "04_identity_check.png")


def fig_pnl_decomposition(study: dict) -> Path:
    """05 — A anatomia do lucro: log + ½RV. E o buy & hold ao lado, para escala."""
    data = study["universes"]["pit2006"]
    frame = study["universes"]["pit2006"]["identity"].sort_values("buy_hold_pnl")

    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(frame))
    width = 0.38

    log_term = frame["log_term"].to_numpy()
    var_term = frame["variance_term"].to_numpy()

    ax.bar(x - width / 2, log_term, width, color=ACCENT, label="Log-return term  K · ln R")
    ax.bar(
        x - width / 2, var_term, width, bottom=np.where(log_term > 0, log_term, 0),
        color=WARN, label="Volatility harvest  K · ½·RV",
    )
    ax.bar(
        x + width / 2, frame["buy_hold_pnl"], width, color=POSITIVE, alpha=0.85,
        label="Buy & hold P&L",
    )

    ax.axhline(0, color=INK, lw=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(frame["ticker"], rotation=45, ha="right")
    ax.yaxis.set_major_formatter(_dollars)
    ax.set_ylabel("P&L per $100 anchored")
    ax.set_title(
        "Anatomy of the rule's P&L (point-in-time universe): the volatility harvest is real — "
        "and it is not enough",
        loc="left",
    )
    ax.legend(loc="upper left")

    winners = frame[frame["rule_wins"]]["ticker"].tolist()
    ax.text(
        0.99, 0.04,
        f"Rule beats buy & hold on {len(winners)}/{len(frame)}: {', '.join(winners) or 'none'}\n"
        f"— all of them financial-crisis wreckage.",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=9, color=NEGATIVE,
        fontweight="bold",
    )

    return _save(fig, "05_pnl_decomposition.png")


def fig_breakeven_frontier(study: dict) -> Path:
    """06 — A fronteira. Onde a regra ganha, e onde ela não tem chance."""
    fig, ax = plt.subplots(figsize=(11.5, 7))

    grid = np.logspace(np.log10(0.02), np.log10(800.0), 400)

    for years, style, alpha in ((20.5, "-", 1.0), (10.0, "--", 0.55), (40.0, ":", 0.55)):
        frontier = breakeven_vol_curve(grid, years=years)
        ax.plot(
            grid, frontier, color=INK, ls=style, lw=1.8 if years == 20.5 else 1.2,
            alpha=alpha, label=f"break-even σ (T = {years:.0f}y)",
        )

    frontier_main = breakeven_vol_curve(grid, years=20.5)
    ax.fill_between(grid, frontier_main, 3.0, color=POSITIVE, alpha=0.09)
    ax.fill_between(grid, 0, frontier_main, color=NEGATIVE, alpha=0.09)

    ax.text(0.035, 1.55, "RULE WINS\nhigh vol, going nowhere", color=POSITIVE,
            fontsize=11, fontweight="bold", va="center")
    ax.text(60, 0.20, "BUY & HOLD WINS\nthe compounders", color=NEGATIVE,
            fontsize=11, fontweight="bold", va="center")

    for key, marker, label in (
        ("pit2006", "o", "2005 top 20 (point-in-time)"),
        ("today", "^", "today's top 20 (hindsight)"),
    ):
        frame = study["universes"][key]["identity"]
        for _, row in frame.iterrows():
            colour = POSITIVE if row["rule_wins"] else NEGATIVE
            ax.scatter(
                row["gross_return"], row["annualized_vol"], s=70, marker=marker,
                color=colour, edgecolor="white", lw=0.8, zorder=4,
            )
            ax.annotate(
                row["ticker"], (row["gross_return"], row["annualized_vol"]),
                fontsize=7, xytext=(5, 3), textcoords="offset points", color=INK,
            )
        ax.scatter([], [], marker=marker, s=70, color=MUTED, label=label)

    ax.set_xscale("log")
    ax.set_xlim(0.03, 900)
    ax.set_ylim(0, 1.7)
    ax.xaxis.set_major_formatter(_multiples)
    ax.xaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    ax.set_xlabel("Gross return over the period,  R = P_T / P_0   (log scale)")
    ax.set_ylabel("Annualised volatility,  σ")
    ax.set_title(
        "The break-even frontier:  σ* = √( 2·(R − 1 − ln R) / T )\n"
        "Every one of the 40 names, and the line that decides them",
        loc="left",
    )
    ax.legend(loc="upper center", ncol=2, fontsize=8.5)

    return _save(fig, "06_breakeven_frontier.png")


def fig_arithmetic_vs_geometric(study: dict) -> Path:
    """07 — Juro simples contra juro composto. Linear contra exponencial."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 5.4))

    # Painel A: a mecânica, num GBM idealizado.
    years = np.linspace(0, 20.5, 200)
    mu, sigma = study["calibration"]["mu"], study["calibration"]["sigma"]
    anchor = study["config"].portfolio.anchor_per_stock

    compounding = anchor * (np.exp(mu * years) - 1.0)
    simple = anchor * mu * years

    left.plot(years, compounding, color=POSITIVE, lw=2.2,
              label="Buy & hold:   K · (e^(μT) − 1)   — compounds")
    left.plot(years, simple, color=NEGATIVE, lw=2.2,
              label="Constant-dollar:   K · μ · T   — simple interest")
    left.fill_between(years, simple, compounding, color=POSITIVE, alpha=0.10)
    left.yaxis.set_major_formatter(_dollars)
    left.set_xlabel("Years")
    left.set_ylabel("Expected P&L per $100 anchored")
    left.set_title(
        f"Why it loses, in one equation (μ = {mu:.1%}, σ = {sigma:.0%})", loc="left"
    )
    left.legend(loc="upper left")
    left.annotate(
        "the gap IS the compounding\nthe rule refuses to do",
        xy=(17, compounding[-30] * 0.55), fontsize=9, color=POSITIVE, fontweight="bold",
    )

    # Painel B: a mesma coisa, medida nas 20 ações reais.
    frame = study["universes"]["pit2006"]["identity"].sort_values("gross_return")
    x = np.arange(len(frame))
    right.bar(x, frame["buy_hold_pnl"], color=POSITIVE, alpha=0.85, label="Buy & hold (geometric)")
    right.bar(x, frame["exact_pnl"], color=NEGATIVE, width=0.5, label="Constant-dollar (arithmetic)")
    right.axhline(0, color=INK, lw=1.0)
    right.set_xticks(x)
    right.set_xticklabels(frame["ticker"], rotation=45, ha="right", fontsize=8)
    right.yaxis.set_major_formatter(_dollars)
    right.set_title("Measured on the 20 real names (point-in-time)", loc="left")
    right.legend(loc="upper left")

    fig.tight_layout()
    return _save(fig, "07_arithmetic_vs_geometric.png")


def fig_exposure(study: dict) -> Path:
    """08 — A denúncia: as regras 'vencedoras' só estavam mais investidas."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 5.2))

    for ax, key, label in (
        (left, "pit2006", "Point-in-time universe"),
        (right, "today", "Hindsight universe"),
    ):
        data = study["universes"][key]
        for rule, portfolio in data["portfolios"].items():
            ax.plot(
                portfolio.index, portfolio["exposure"] * 100,
                color=RULE_COLORS[rule], lw=1.5,
                label=f"{RULE_LABELS[rule].split(' (')[0]} (avg {data['exposures'][rule]:.0%})",
            )
        ax.axhline(100, color=INK, lw=1.2, ls="--", label="fully invested (100%)")
        ax.set_ylim(0, 115)
        ax.set_ylabel("Equity exposure (% of capital)")
        ax.set_title(label, loc="left")
        ax.legend(loc="lower right", fontsize=7.5)

    fig.suptitle(
        "The accumulators don't beat buy & hold — they just become it. "
        "Any 'edge' that is really an exposure is not an edge.",
        fontsize=12.5, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "08_exposure_over_time.png")


def fig_alpha_vs_mirror(study: dict) -> Path:
    """09 — O placar honesto: cada regra MENOS seu espelho estático.

    Plota-se o alfa direto, não os dois níveis lado a lado. Duas razões: barra em
    escala log codifica razão como comprimento a partir de uma base arbitrária
    (mentira visual), e o que importa aqui é a DIFERENÇA, não o nível — que já é
    contado pelas figuras 02 e 03.
    """
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.6))

    for ax, key, label in (
        (left, "pit2006", "Point-in-time universe (honest)"),
        (right, "today", "Hindsight universe (today's top 20)"),
    ):
        data = study["universes"][key]
        rules = list(data["portfolios"])
        actual = np.array([float(data["portfolios"][r]["sleeve"].iloc[-1]) for r in rules])
        mirror = np.array([float(data["matched_curves"][r].iloc[-1]) for r in rules])
        alpha = actual - mirror

        x = np.arange(len(rules))
        colours = [POSITIVE if a > 0 else NEGATIVE for a in alpha]
        ax.bar(x, alpha, 0.62, color=colours)
        ax.axhline(0, color=INK, lw=1.4)

        span = float(np.abs(alpha).max())
        for i, (a, act, mir) in enumerate(zip(alpha, actual, mirror)):
            offset = span * 0.04
            ax.annotate(
                f"{'+' if a >= 0 else '−'}{money(abs(a))}",
                (i, a + (offset if a >= 0 else -offset)),
                ha="center", va="bottom" if a >= 0 else "top",
                fontsize=9, fontweight="bold", color=POSITIVE if a > 0 else NEGATIVE,
            )
            ax.annotate(
                f"rule {money(act)}\nstatic {money(mir)}",
                (i, a + (offset if a >= 0 else -offset) * 4.2),
                ha="center", va="bottom" if a >= 0 else "top",
                fontsize=7, color=MUTED,
            )

        ax.set_xticks(x)
        ax.set_xticklabels(
            [RULE_LABELS[r].split(" (")[0].replace(" ", "\n", 1) for r in rules],
            fontsize=8.5,
        )
        ax.yaxis.set_major_formatter(_dollars)
        ax.set_ylabel("Rule − static mirror  (final $)")
        ax.set_ylim(-span * 1.45, span * 1.45)
        ax.set_title(label, loc="left")

    fig.suptitle(
        "Alpha after stripping out exposure: hand the same average equity exposure to a "
        "do-nothing static allocation,\nand it wins. The only rule that scores positive "
        "(daily-drop) does so by +0.1% — it simply became buy & hold.",
        fontsize=11.5, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "09_alpha_vs_mirror.png")


def fig_survivorship(study: dict) -> Path:
    """10 — O viés de sobrevivência, medido em dólares."""
    gap = study["survivorship_gap"]

    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 5.2))

    x = np.arange(len(gap))
    width = 0.38
    left.bar(x - width / 2, gap["pit2006_final"], width, color=ACCENT,
             label="point-in-time (honest)")
    left.bar(x + width / 2, gap["today_final"], width, color=NEGATIVE,
             label="today's top 20 (hindsight)")
    left.set_xticks(x)
    left.set_xticklabels([RULE_LABELS[r].split(" (")[0] for r in gap["rule"]],
                         rotation=30, ha="right", fontsize=8)
    left.set_yscale("log")
    left.yaxis.set_major_formatter(_dollars)
    left.set_title("Same rules, same period, two universes", loc="left")
    left.legend(loc="upper left", fontsize=8.5)

    colours = [NEGATIVE if v > 5 else WARN if v > 2 else POSITIVE for v in gap["inflation_x"]]
    right.barh(x, gap["inflation_x"], color=colours)
    right.axvline(1.0, color=INK, lw=1.2, ls="--")
    right.set_yticks(x)
    right.set_yticklabels([RULE_LABELS[r].split(" (")[0] for r in gap["rule"]], fontsize=8)
    right.set_xlabel("Hindsight inflation factor  (×)")
    right.set_title("How much the hindsight universe lies to you", loc="left")

    for i, v in enumerate(gap["inflation_x"]):
        right.annotate(f"{v:.1f}×", (v, i), xytext=(5, 0), textcoords="offset points",
                       va="center", fontsize=9, fontweight="bold")

    fig.suptitle(
        "Survivorship bias, priced: it inflates buy & hold ~11× — and barely touches the rule.\n"
        "A P&L that depends on ln(R) is nearly blind to how good the winners were.",
        fontsize=12, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "10_survivorship_bias.png")


def fig_costs(study: dict) -> Path:
    """11 — A fricção, contada honestamente: o spread é inocente; a corretagem, não.

    A crítica preguiçosa a esta regra é "os custos comem tudo". Ela está ERRADA, e
    o painel da esquerda prova. As ordens são de US$ 1-5; cobrar spread delas custa
    trocados. Se o estudo quisesse condenar a estratégia pelo caminho fácil, era
    aqui — e o dado não deixa.

    O painel da direita mostra o custo que de fato importa, e que não é
    proporcional: a corretagem FIXA por ordem, multiplicada por ~45.000 ordens.
    """
    spread = study["cost_sweep"]
    commission = study["commission_sweep"]
    base = study["universes"]["pit2006"]
    full_cagr = base["full_performance"].cagr * 100

    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.4))

    left.plot(spread["round_trip_bps"], spread["cagr"] * 100, marker="o",
              color=ACCENT, lw=2.2)
    left.axhline(full_cagr, color=POSITIVE, ls="--", lw=1.5,
                 label=f"buy & hold, fully invested ({full_cagr:.1f}%)")
    left.set_ylim(0, full_cagr * 1.25)
    left.set_xlabel("Round-trip spread + slippage (bps)")
    left.set_ylabel("CAGR (%)")
    left.set_title("The red herring: proportional costs", loc="left")
    left.legend(loc="upper right", fontsize=8.5)
    lo, hi = spread["cagr"].iloc[0] * 100, spread["cagr"].iloc[-1] * 100
    left.annotate(
        f"0 → 50 bps costs the rule only\n{lo - hi:.2f} pp of CAGR ({lo:.2f}% → {hi:.2f}%).\n"
        "The orders are $1–5. Spread is trivial.\n"
        "The easy criticism does not hold.",
        xy=(0.5, 0.30), xycoords="axes fraction", fontsize=9, color=ACCENT,
        fontweight="bold",
    )

    fees = commission["commission_per_order"]
    right.plot(fees, commission["cagr"] * 100, marker="o", color=NEGATIVE, lw=2.2)
    right.axhline(0, color=INK, lw=1.2)
    right.axhline(full_cagr, color=POSITIVE, ls="--", lw=1.5,
                  label=f"buy & hold, fully invested ({full_cagr:.1f}%)")
    right.set_xscale("symlog", linthresh=0.005)
    right.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
    right.xaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    right.set_xlabel("Commission per order — log scale")
    right.set_ylabel("CAGR (%)")
    right.set_title("The real killer: fixed cost per order", loc="left")
    right.legend(loc="upper right", fontsize=8.5)

    orders = int(commission["n_orders"].iloc[0])
    dollar_row = commission[commission["commission_per_order"] >= 1.0]
    if not dollar_row.empty:
        row = dollar_row.iloc[0]
        right.annotate(
            f"At $1/order the rule pays {money(row['total_costs'])}\n"
            f"in commission on {money(base['committed_capital'])} of capital.\n"
            f"CAGR: {row['cagr']:.2%}.",
            xy=(row["commission_per_order"], row["cagr"] * 100),
            xytext=(-30, 60), textcoords="offset points",
            fontsize=9, color=NEGATIVE, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=NEGATIVE, lw=1.2),
        )

    fig.suptitle(
        f"The rule fires {orders:,} orders in 20 years. In 2006 a retail order cost $5–10 and "
        "fractional shares did not exist —\nyou could not place a $1 trade at all. "
        "This strategy is an artifact of the zero-commission era, back-tested on 13 years "
        "in which it was impossible to run.",
        fontsize=11, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "11_cost_sensitivity.png")


def fig_band_and_cash(study: dict) -> Path:
    """12 — As duas saídas óbvias, e por que nenhuma salva a regra."""
    bands = study["band_sweep"]
    cash = study["cash_sweep"]
    full_cagr = study["universes"]["pit2006"]["full_performance"].cagr * 100

    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.4))

    axis = left
    axis.plot(bands["band_pct"], bands["cagr"] * 100, marker="o", color=NEGATIVE, lw=2)
    axis.set_xlabel("Rebalancing band (% from the anchor)")
    axis.set_ylabel("CAGR (%)", color=NEGATIVE)
    axis.set_title("'Just rebalance less often'", loc="left")

    twin = axis.twinx()
    twin.bar(bands["band_pct"], bands["n_orders"], width=0.9, color=BAND, alpha=0.55, zorder=1)
    twin.set_ylabel("Orders", color=ACCENT)
    twin.grid(False)
    axis.set_zorder(twin.get_zorder() + 1)
    axis.patch.set_visible(False)

    right.plot(cash["cash_multiple"], cash["cagr"] * 100, marker="o", color=NEGATIVE, lw=2,
               label="CAGR (%)")
    right.set_xlabel("Cash per $100 anchor (×)")
    right.set_ylabel("CAGR (%)")
    right.set_title("'Just hold more cash'", loc="left")

    twin2 = right.twinx()
    twin2.plot(cash["cash_multiple"], cash["n_ruined"], marker="s", color=WARN, lw=1.8, ls="--",
               label="names that ran out of cash")
    twin2.set_ylabel("Names out of cash", color=WARN)
    twin2.grid(False)

    lines = right.get_lines() + twin2.get_lines()
    right.legend(lines, [line.get_label() for line in lines], loc="center right", fontsize=8)

    band_lo = bands["cagr"].iloc[0] * 100
    band_hi = bands["cagr"].iloc[-1] * 100
    orders_lo = int(bands["n_orders"].iloc[0])
    orders_hi = int(bands["n_orders"].iloc[-1])
    axis.annotate(
        f"A 20% band cuts orders {orders_lo / max(orders_hi, 1):.0f}× "
        f"({orders_lo:,} → {orders_hi:,})\n"
        f"and costs only {band_lo - band_hi:.2f} pp of CAGR.\n"
        f"It makes the rule EXECUTABLE.\n"
        f"It does not make it good: {band_hi:.2f}% vs {full_cagr:.2f}%.",
        xy=(0.30, 0.18), xycoords="axes fraction", fontsize=8.5, color=INK,
    )

    fig.suptitle(
        "Both escape hatches work — and neither saves it. A wide band makes the rule cheap to run; "
        "more cash makes it survivable.\nThe CAGR stays around 3–5% against "
        f"{full_cagr:.1f}% for simply owning the stocks. The problem was never friction. "
        "It is the arithmetic.",
        fontsize=11.5, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "12_band_and_cash.png")


def fig_cash_requirement(study: dict) -> Path:
    """13 — O caixa que a regra exige diverge. É a assinatura de quem vende opção."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 5.2))

    drawdowns = np.linspace(0.01, 0.995, 300)
    anchor = study["config"].portfolio.anchor_per_stock
    needs = [required_cash_for_drawdown(anchor, d) for d in drawdowns]

    left.plot(drawdowns * 100, needs, color=NEGATIVE, lw=2.2)
    left.axhline(anchor * 2, color=MUTED, ls=":", lw=1.4)
    left.text(3, anchor * 2 * 1.06, "the $200 this study funds", color=MUTED, fontsize=8.5)

    for dd, label in ((0.50, "−50%"), (0.90, "−90%"), (0.99, "−99%")):
        need = required_cash_for_drawdown(anchor, dd)
        left.scatter([dd * 100], [need], color=INK, s=45, zorder=4)
        left.annotate(f"{label} → {money(need)}", (dd * 100, need),
                      xytext=(-70, 6), textcoords="offset points", fontsize=8.5)

    left.set_xlabel("Peak-to-trough decline (%)")
    left.set_ylabel("Cash needed to hold the anchor")
    left.yaxis.set_major_formatter(_dollars)
    left.set_ylim(0, anchor * 6)
    left.set_title("Cash required  =  K · ln(P₀ / P_min)   →   ∞  as the price → 0",
                   loc="left")

    # O pico de capital LÍQUIDO que cada nome exigiu — não o giro bruto.
    # A regra compra e vende o tempo todo; somar todas as compras (o `invested_usd`)
    # mede turnover, não dinheiro em risco, e daria a impressão falsa de que a AIG
    # consumiu US$ 4.000. O que ela consumiu de fato é o fundo do poço do caixa.
    data = study["universes"]["pit2006"]
    results = data["stock_results"]["constant_dollar"]
    funded_cash = study["config"].portfolio.cash_per_stock

    peak = pd.Series(
        {
            ticker: anchor + (float(r.curve["cash"].iloc[0]) - float(r.curve["cash"].min()))
            for ticker, r in results.items()
        }
    ).sort_values()

    budget = anchor + funded_cash
    colours = [NEGATIVE if v > budget * 0.75 else ACCENT for v in peak]
    right.barh(np.arange(len(peak)), peak.to_numpy(), color=colours)

    right.axvline(anchor, color=MUTED, ls=":", lw=1.2)
    right.axvline(budget, color=INK, ls="--", lw=1.6)
    right.annotate(
        f"the {money(budget)} funded\nper name",
        xy=(budget, len(peak) - 1.5), xytext=(6, 0), textcoords="offset points",
        fontsize=8, color=INK, va="center", fontweight="bold",
    )
    right.annotate("anchor", xy=(anchor, -0.9), xytext=(0, -2), textcoords="offset points",
                   fontsize=7.5, color=MUTED, ha="center", va="top")

    right.set_yticks(np.arange(len(peak)))
    right.set_yticklabels(peak.index, fontsize=8)
    right.set_xlim(0, budget * 1.35)
    right.xaxis.set_major_formatter(_dollars)
    right.set_xlabel("Peak capital the name ever demanded  (anchor + deepest cash draw)")
    right.set_title("How close each name came to exhausting its cash", loc="left")

    fig.suptitle(
        "Buy & hold can lose $100. The rule can lose multiples of it — "
        "it is short an unbounded put on every name it owns.",
        fontsize=12, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "13_cash_requirement.png")


def fig_montecarlo_hazard(study: dict) -> Path:
    """14 — O que a falência faz. O backtest não viu nenhuma; o mundo vê."""
    hazards = study["montecarlo_hazards"]
    sweep = study["montecarlo_sweep"]

    fig, (left, middle, right) = plt.subplots(1, 3, figsize=(14.5, 4.8))

    pct = [h * 100 for h in hazards]

    left.plot(pct, [r.win_rate * 100 for r in sweep], marker="o", color=NEGATIVE, lw=2)
    left.axhline(50, color=MUTED, ls="--", lw=1.2)
    left.set_xlabel("Annual bankruptcy hazard (%)")
    left.set_ylabel("P(rule beats buy & hold) — %")
    left.set_title("The rule's win rate", loc="left")

    middle.plot(pct, [r.ruin_rate * 100 for r in sweep], marker="s", color=WARN, lw=2,
                label="cash sleeve ruined")
    middle.plot(pct, [r.bankruptcy_rate * 100 for r in sweep], marker="^", color=INK, lw=1.6,
                ls="--", label="company went bankrupt")
    middle.set_xlabel("Annual bankruptcy hazard (%)")
    middle.set_ylabel("% of paths")
    middle.set_title("Ruin follows bankruptcy", loc="left")
    middle.legend(loc="upper left", fontsize=8.5)

    right.plot(pct, [r.cd_worst for r in sweep], marker="o", color=NEGATIVE, lw=2,
               label="constant-dollar, worst path")
    right.plot(pct, [r.bh_worst for r in sweep], marker="s", color=POSITIVE, lw=2,
               label="buy & hold, worst path")
    right.axhline(0, color=INK, lw=1.0)
    right.set_xlabel("Annual bankruptcy hazard (%)")
    right.set_ylabel("Terminal value, worst path")
    right.yaxis.set_major_formatter(_dollars)
    right.set_title("The left tail", loc="left")
    right.legend(loc="lower left", fontsize=8.5)

    fig.suptitle(
        "The 20-year backtest contains zero bankruptcies — because the US Treasury "
        "prevented the two it was headed for. This is what they would have cost.",
        fontsize=12, fontweight="bold", x=0.02, ha="left",
    )
    fig.tight_layout()
    return _save(fig, "14_montecarlo_bankruptcy.png")


def fig_montecarlo_distribution(study: dict) -> Path:
    """15 — As distribuições. Upside truncado, downside aberto."""
    mc = study["montecarlo"]

    fig, ax = plt.subplots(figsize=(11.5, 6))

    cap = float(np.percentile(mc.buy_hold_final, 97))
    bins = np.linspace(min(mc.cd_worst, 0), cap, 90)

    ax.hist(np.clip(mc.buy_hold_final, bins[0], bins[-1]), bins=bins, color=POSITIVE,
            alpha=0.55, label=f"Buy & hold  (median {money(mc.bh_median)})")
    ax.hist(np.clip(mc.constant_dollar_final, bins[0], bins[-1]), bins=bins, color=NEGATIVE,
            alpha=0.55, label=f"Constant-dollar  (median {money(mc.cd_median)})")

    ax.axvline(mc.committed, color=INK, ls="--", lw=1.4,
               label=f"capital committed ({money(mc.committed)})")
    ax.axvline(0, color=INK, lw=1.2)

    ax.set_xlabel(f"Terminal value after {mc.years:.0f} years (one name, ${mc.committed:.0f} committed)")
    ax.set_ylabel("Paths")
    ax.set_title(
        f"{mc.n_paths:,} Monte Carlo paths with a {mc.annual_hazard:.1%}/year bankruptcy hazard",
        loc="left",
    )
    ax.legend(loc="upper center")

    # O eixo é cortado no percentil 97 do buy & hold; a barra da borda direita é
    # o empilhamento do que ficou de fora. Sem esta nota, ela pareceria uma moda —
    # e ela é justamente o contrário: é a cauda que a regra não tem.
    ax.annotate(
        "right tail clipped here →\n(buy & hold only; the rule\nhas no paths this far out)",
        xy=(0.965, 0.12), xycoords="axes fraction", ha="right", fontsize=7.5,
        color=POSITIVE, style="italic",
    )
    ax.annotate(
        "the rule's cash\nfed to the corpse",
        xy=(0.012, 0.60), xycoords="axes fraction", ha="left", fontsize=8,
        color=NEGATIVE, fontweight="bold",
    )

    ax.text(
        0.99, 0.55,
        f"Constant-dollar\n"
        f"  worst path:  {money(mc.cd_worst)}\n"
        f"  5th pct:     {money(mc.cd_p05)}\n"
        f"  skew:        {mc.cd_skew:+.2f}\n\n"
        f"Buy & hold\n"
        f"  worst path:  {money(mc.bh_worst)}\n"
        f"  5th pct:     {money(mc.bh_p05)}\n"
        f"  skew:        {mc.bh_skew:+.2f}\n\n"
        f"Rule beats B&H: {mc.win_rate:.0%} of paths",
        transform=ax.transAxes, ha="right", va="top", fontsize=8.5, family="monospace",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="white", edgecolor=GRID),
    )

    return _save(fig, "15_montecarlo_distribution.png")


def fig_aig_case(study: dict) -> Path:
    """16 — A AIG. O melhor trade da regra em 20 anos existiu por causa de um resgate."""
    data = study["universes"]["pit2006"]
    panel = data["panel"]

    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(11.5, 7.5), sharex=True, gridspec_kw={"height_ratios": [1.1, 1]}
    )

    prices = panel["AIG"]["close"]
    top.plot(prices.index, prices / prices.iloc[0] * 100, color=INK, lw=1.5)
    top.set_yscale("log")
    top.set_ylabel("AIG, rebased to $100 (log)")
    top.axvspan(
        pd.Timestamp("2008-09-16"), pd.Timestamp("2009-03-31"),
        color=NEGATIVE, alpha=0.12,
    )
    top.annotate(
        "16 Sep 2008: the US Treasury takes 79.9% of AIG.\n"
        "$182bn of public money stops the price at zero.",
        xy=(pd.Timestamp("2008-11-01"), 12), xytext=(pd.Timestamp("2011-06-01"), 45),
        fontsize=9, color=NEGATIVE, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=NEGATIVE, lw=1.2),
    )
    top.set_title(
        "The rule's single best trade in 20 years — and why it does not count",
        loc="left",
    )

    cd = data["stock_results"]["constant_dollar"]["AIG"]
    bh = data["stock_results"]["buy_hold"]["AIG"]
    committed = study["config"].portfolio.committed_per_stock

    bottom.plot(cd.curve.index, cd.curve["sleeve"] - committed, color=NEGATIVE, lw=1.8,
                label=f"Constant-dollar P&L → {money(cd.curve['sleeve'].iloc[-1] - committed)}")
    bottom.plot(bh.curve.index, bh.curve["sleeve"] - committed, color=POSITIVE, lw=1.8,
                label=f"Buy & hold P&L → {money(bh.curve['sleeve'].iloc[-1] - committed)}")
    bottom.axhline(0, color=INK, lw=1.0)
    bottom.axvspan(
        pd.Timestamp("2008-09-16"), pd.Timestamp("2009-03-31"),
        color=NEGATIVE, alpha=0.12,
    )
    bottom.yaxis.set_major_formatter(_dollars)
    bottom.set_ylabel("P&L on the sleeve")
    bottom.legend(loc="lower left", fontsize=9)
    bottom.text(
        0.99, 0.05,
        f"The rule fed ${cd.invested_usd:,.0f} into a stock that fell "
        f"{(1 - prices.iloc[-1] / prices.iloc[0]) * 100:.0f}%.\n"
        "It profited only because the price never reached zero.\n"
        "Nothing in the rule made that true. Congress did.",
        transform=bottom.transAxes, ha="right", va="bottom", fontsize=9,
        color=NEGATIVE, fontweight="bold",
    )

    fig.tight_layout()
    return _save(fig, "16_aig_case_study.png")


ALL_FIGURES = (
    fig_rule_explained,
    fig_curves_pit2006,
    fig_curves_today,
    fig_identity_check,
    fig_pnl_decomposition,
    fig_breakeven_frontier,
    fig_arithmetic_vs_geometric,
    fig_exposure,
    fig_alpha_vs_mirror,
    fig_survivorship,
    fig_costs,
    fig_band_and_cash,
    fig_cash_requirement,
    fig_montecarlo_hazard,
    fig_montecarlo_distribution,
    fig_aig_case,
)


def build_all(study: dict) -> list[Path]:
    apply_style()
    print("\n  Figuras:")
    return [figure(study) for figure in ALL_FIGURES]
