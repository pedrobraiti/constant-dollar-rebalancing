"""Scorecard de terminal. O veredito em 30 linhas, sem abrir o PDF.

O console do Windows ainda abre em cp1252, que não conhece box-drawing nem "→".
Em vez de rebaixar o scorecard ao ASCII para todo mundo por causa disso, tenta-se
subir o terminal para UTF-8 — e só se isso falhar é que se cai no ASCII.
"""

from __future__ import annotations

import sys

from constdollar.engine.rules import RULE_LABELS
from constdollar.reporting.style import money


def _supports_unicode() -> bool:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError, ValueError):
        pass

    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        "─│╭╯→".encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return False
    return True


UNICODE = _supports_unicode()

BOX = {
    True: {"h": "─", "v": "│", "tl": "╭", "tr": "╮", "bl": "╰", "br": "╯", "arrow": "→"},
    False: {"h": "-", "v": "|", "tl": "+", "tr": "+", "bl": "+", "br": "+", "arrow": "->"},
}[UNICODE]

LINE = BOX["h"] * 78


def print_scorecard(study: dict) -> None:
    pit = study["universes"]["pit2006"]
    today = study["universes"]["today"]
    mc = study["montecarlo"]
    gap = study["survivorship_gap"]

    dash = "—" if UNICODE else "-"
    dot = "·" if UNICODE else "|"
    arrow = BOX["arrow"]

    print()
    print(BOX["tl"] + LINE + BOX["tr"])
    print(BOX["v"] + f"  CONSTANT-DOLLAR REBALANCING {dash} '$1 for every 1% it drops'".ljust(78) + BOX["v"])
    print(BOX["v"] + f"  {study['config'].period.start} {arrow} {study['config'].period.end}"
          f"   {dot}   $100 anchor + $200 cash per name".ljust(78) + BOX["v"])
    print(BOX["bl"] + LINE + BOX["br"])

    for label, data in (("POINT-IN-TIME (top 20 of end-2005)", pit),
                        ("HINDSIGHT (today's top 20)", today)):
        print(f"\n  {label}   —   {money(data['committed_capital'])} committed")
        print(f"  {'strategy':<34}{'final':>11}{'CAGR':>9}{'Sharpe':>8}{'expo':>7}{'vs static':>12}")
        print("  " + "-" * 76)

        for rule, perf in data["performances"].items():
            mirror = data["matched_curves"][rule].iloc[-1]
            alpha = perf.final_value - mirror
            mark = "+" if alpha > 0 else ("−" if UNICODE else "-")
            print(
                f"  {RULE_LABELS[rule].split(' (')[0]:<34}"
                f"{money(perf.final_value):>11}"
                f"{perf.cagr:>8.2%}"
                f"{perf.sharpe:>8.2f}"
                f"{perf.avg_equity_exposure:>7.0%}"
                f"{mark + money(abs(alpha)):>12}"
            )

        full = data["full_performance"]
        print("  " + "-" * 76)
        print(
            f"  {'>> BUY & HOLD, FULLY INVESTED':<34}"
            f"{money(full.final_value):>11}"
            f"{full.cagr:>8.2%}"
            f"{full.sharpe:>8.2f}"
            f"{'100%':>7}"
            f"{dash:>12}"
        )

    print("\n  " + LINE)
    print("  THE THREE THINGS THAT MATTER")
    print("  " + LINE)

    cd_pit = pit["performances"]["constant_dollar"].final_value
    full_pit = pit["full_performance"].final_value
    cd_today = today["performances"]["constant_dollar"].final_value
    full_today = today["full_performance"].final_value

    print(
        f"\n  1. It does not compound.  The rule earns the ARITHMETIC sum of returns;\n"
        f"     buy & hold earns the GEOMETRIC product. Honest universe: "
        f"{money(cd_pit)} vs {money(full_pit)}.\n"
        f"     Today's top 20: {money(cd_today)} vs {money(full_today)} — it captured "
        f"{cd_today / full_today:.1%}."
    )

    winners = [d.ticker for d in pit["decompositions"] if d.rule_wins]
    print(
        f"\n  2. It wins only in the wreckage.  Of 20 point-in-time names it beats buy & hold\n"
        f"     on {len(winners)}: {', '.join(winners)} — and AIG profited only because the\n"
        f"     US Treasury spent $182bn to stop the price at zero."
    )

    print(
        f"\n  3. Its downside has no floor.  Monte Carlo @ {mc.annual_hazard:.0%}/yr bankruptcy hazard:\n"
        f"     buy & hold's worst path ends at {money(mc.bh_worst)} (loses the stock, keeps the cash).\n"
        f"     The rule's worst path ends at {money(mc.cd_worst)} — it feeds the cash into the corpse.\n"
        f"     Skew: {mc.bh_skew:+.1f} (B&H) vs {mc.cd_skew:+.2f} (rule). It sells insurance."
    )

    bh_inf = float(gap[gap["rule"] == "buy_hold"]["inflation_x"].iloc[0])
    cd_inf = float(gap[gap["rule"] == "constant_dollar"]["inflation_x"].iloc[0])
    print(
        f"\n  Bonus — survivorship bias, measured: picking today's winners inflates buy & hold\n"
        f"  {bh_inf:.1f}× and the rule only {cd_inf:.2f}×. A P&L built on ln(R) cannot tell a great\n"
        f"  stock from a legendary one. That immunity is not a feature."
    )

    print("\n  " + LINE)
    print("  VERDICT:  The rule is elegant, intuitive, and wrong. Take the fraction,")
    print("            not the dollar — constant-MIX keeps the harvest AND the compounding.")
    print("  " + LINE + "\n")
