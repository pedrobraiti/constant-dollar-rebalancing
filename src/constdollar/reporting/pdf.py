"""Relatório técnico em PDF. Mesmo conteúdo do README, formato de paper.

Existe para ser lido offline e citado por página — e para forçar a disciplina de
escrever a conclusão por extenso, que é onde erros de raciocínio costumam
aparecer.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from constdollar.engine.rules import RULE_LABELS
from constdollar.reporting.figures import FIGURES_DIR
from constdollar.reporting.style import money

PDF_PATH = Path("output/constant_dollar_study.pdf")

INK = colors.HexColor("#1b1f24")
ACCENT = colors.HexColor("#1f6feb")
NEGATIVE = colors.HexColor("#cf222e")
POSITIVE = colors.HexColor("#2da44e")
GRID = colors.HexColor("#d7dde3")
MUTED = colors.HexColor("#57606a")


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title", parent=base["Title"], fontSize=21, leading=25, textColor=INK,
            spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", parent=base["Normal"], fontSize=12, leading=16, textColor=MUTED,
            spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontSize=15, leading=19, textColor=INK,
            spaceBefore=16, spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontSize=12, leading=16, textColor=ACCENT,
            spaceBefore=12, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontSize=9.5, leading=14, textColor=INK,
            alignment=TA_JUSTIFY, spaceAfter=7,
        ),
        "caption": ParagraphStyle(
            "caption", parent=base["Normal"], fontSize=8, leading=11, textColor=MUTED,
            alignment=TA_JUSTIFY, spaceAfter=12,
        ),
        "verdict": ParagraphStyle(
            "verdict", parent=base["Normal"], fontSize=11, leading=15,
            textColor=NEGATIVE, spaceBefore=8, spaceAfter=10, leftIndent=10,
            borderPadding=6,
        ),
        "formula": ParagraphStyle(
            "formula", parent=base["Normal"], fontSize=11, leading=16, textColor=INK,
            alignment=1, spaceBefore=8, spaceAfter=8, fontName="Courier-Bold",
        ),
    }


def _table(rows: list[list[str]], widths: list[float]) -> Table:
    table = Table(rows, colWidths=widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("TEXTCOLOR", (0, 0), (-1, 0), INK),
                ("LINEBELOW", (0, 0), (-1, 0), 0.9, INK),
                ("GRID", (0, 1), (-1, -1), 0.25, GRID),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ]
        )
    )
    return table


def _figure(name: str, width: float = 16.5 * cm) -> Image:
    path = FIGURES_DIR / name
    image = Image(str(path))
    ratio = image.imageHeight / image.imageWidth
    image.drawWidth = width
    image.drawHeight = width * ratio
    return image


def build_pdf(study: dict, path: Path = PDF_PATH) -> Path:
    style = _styles()
    config = study["config"]
    story: list = []
    add = story.append

    pit = study["universes"]["pit2006"]
    today = study["universes"]["today"]
    mc = study["montecarlo"]

    # ---------------- Capa ----------------
    add(Paragraph("Constant-Dollar Rebalancing", style["title"]))
    add(
        Paragraph(
            "“Put $100 in every stock. Every 1% it drops, buy $1.”<br/>"
            "A closed form, a 20-year backtest on two universes, and an honest verdict.",
            style["subtitle"],
        )
    )

    add(Paragraph("The rule, and what it really is", style["h1"]))
    add(
        Paragraph(
            "A $100 position that falls 1% is worth $99. Buying $1 restores it to exactly $100. "
            "Iterate, and the rule is revealed: it holds a <b>constant dollar amount</b> in every "
            "name, forever. This is not a new idea — it is the extreme <i>concave</i> strategy of "
            "Perold &amp; Sharpe (1988), and it has a closed form.",
            style["body"],
        )
    )
    add(
        Paragraph(
            "P&amp;L  =  K · Σ ( P_t / P_t-1 − 1 )  =  K · [ ln(P_T/P_0) + ½ · RV ]",
            style["formula"],
        )
    )
    add(
        Paragraph(
            "Exactly: the rule earns the <b>arithmetic sum</b> of returns. Buy &amp; hold earns the "
            "<b>geometric product</b>. The second-order reading (right-hand side) says the same thing "
            "in the language of options: the rule collects the log return <i>plus half the realized "
            "variance</i> — the same decomposition that prices a variance swap and underpins the VIX. "
            "The volatility harvest is real. It is also, as the next 20 years of data show, not nearly "
            "enough.",
            style["body"],
        )
    )

    verdict_rows = [
        ["", "Point-in-time (honest)", "Hindsight top-20"],
        [
            "Buy & hold, fully invested",
            money(pit["full_performance"].final_value),
            money(today["full_performance"].final_value),
        ],
        [
            "Constant-dollar rule",
            money(pit["performances"]["constant_dollar"].final_value),
            money(today["performances"]["constant_dollar"].final_value),
        ],
        [
            "Capital committed",
            money(pit["committed_capital"]),
            money(today["committed_capital"]),
        ],
    ]
    add(Spacer(1, 6))
    add(_table(verdict_rows, [6.2 * cm, 5.2 * cm, 5.2 * cm]))

    add(
        Paragraph(
            "<b>The verdict.</b> The rule does not beat buying the stocks. It is not close. On the "
            "honest universe it turns $6,000 into "
            f"{money(pit['performances']['constant_dollar'].final_value)} while simply owning the "
            f"same 20 names turns it into {money(pit['full_performance'].final_value)}. On today's "
            "top 20 — the greatest compounders in market history — it captures "
            f"{today['performances']['constant_dollar'].final_value / today['full_performance'].final_value:.1%} "
            "of what buy &amp; hold captured. It sells NVDA, one dollar at a time, from $0.05 to $180.",
            style["verdict"],
        )
    )

    add(PageBreak())

    # ---------------- 1. The rule ----------------
    add(Paragraph("1. The mechanic", style["h1"]))
    add(_figure("01_the_rule_explained.png"))
    add(
        Paragraph(
            "The anchor holds. That is the whole point of the rule, and the whole problem with it: "
            "a position that is always worth $100 is a position that never compounds.",
            style["caption"],
        )
    )

    add(Paragraph("2. The closed form is not a metaphor", style["h1"]))
    add(_figure("04_identity_check.png"))
    add(
        Paragraph(
            "The theory was written before the engine was run. Frictionless, the day-by-day simulator "
            "reproduces K · Σ(simple returns) to the dollar on all 40 names. When a prediction and an "
            "independent implementation agree this precisely, both are probably right — and everything "
            "downstream inherits that confidence.",
            style["caption"],
        )
    )

    add(PageBreak())
    add(Paragraph("3. Why it loses: arithmetic vs. geometric", style["h1"]))
    add(_figure("07_arithmetic_vs_geometric.png"))
    add(
        Paragraph(
            "Under GBM the rule's expected profit is K·μ·T — <b>simple interest on a fixed base</b>. "
            "Buy &amp; hold earns K·(e^(μT) − 1) — <b>compound interest</b>. The volatility harvest "
            "(+½σ²) exactly cancels the variance drag (−½σ²) in the log return, leaving the arithmetic "
            "mean. It restores what volatility took; it does not create compounding. Over 20 years, "
            "linear versus exponential is not a contest.",
            style["caption"],
        )
    )

    add(Paragraph("4. The break-even frontier", style["h1"]))
    add(_figure("06_breakeven_frontier.png"))
    add(
        Paragraph(
            "The rule beats buy &amp; hold if and only if RV &gt; 2·(R − 1 − ln R), i.e. "
            "σ &gt; √(2(R − 1 − ln R)/T). The right-hand side is the compounding gap: zero for a flat "
            "stock, explosive for a winner. On a stock that goes nowhere, <i>any</i> volatility suffices. "
            "On a 10-bagger you would need 81% annualised vol for 20 years. On NVDA, 814% — which does "
            "not exist. Of the 40 names tested, the rule wins on exactly three: Citigroup, Bank of "
            "America and AIG. All three are financial-crisis wreckage.",
            style["caption"],
        )
    )

    add(PageBreak())
    add(Paragraph("5. The honest universe", style["h1"]))
    add(_figure("02_equity_curves_pit2006.png"))
    add(
        Paragraph(
            "Twenty names chosen with 2005 information and held for 20 years — survivors and casualties "
            "alike. Every rule gets the same $6,000. The dashed black line is a person who simply bought "
            "the twenty stocks and went away.",
            style["caption"],
        )
    )

    perf_rows = [["Strategy", "Final", "CAGR", "Sharpe", "Max DD", "Exposure", "Orders"]]
    for rule in ("buy_hold", "constant_dollar", "dip_only", "daily_drop", "constant_mix"):
        perf = pit["performances"][rule]
        orders = sum(r.n_orders for r in pit["stock_results"][rule].values())
        perf_rows.append(
            [
                RULE_LABELS[rule].split(" (")[0],
                money(perf.final_value),
                f"{perf.cagr:.2%}",
                f"{perf.sharpe:.2f}",
                f"{perf.max_drawdown:.1%}",
                f"{perf.avg_equity_exposure:.0%}",
                f"{orders:,}",
            ]
        )
    full = pit["full_performance"]
    perf_rows.append(
        [
            "Buy & hold, FULLY INVESTED",
            money(full.final_value),
            f"{full.cagr:.2%}",
            f"{full.sharpe:.2f}",
            f"{full.max_drawdown:.1%}",
            "100%",
            "20",
        ]
    )
    add(_table(perf_rows, [4.6 * cm, 2.3 * cm, 1.9 * cm, 1.7 * cm, 1.9 * cm, 1.9 * cm, 2.2 * cm]))

    add(PageBreak())
    add(Paragraph("6. The trap: exposure masquerading as edge", style["h1"]))
    add(_figure("08_exposure_over_time.png"))
    add(
        Paragraph(
            "The accumulating variants appear to crush buy &amp; hold. They do not. They simply deploy "
            "the idle cash into stocks over time and end up ~95% invested, while the naive benchmark sits "
            "at 33%. In a market that went up, more exposure wins. That is not an edge — it is a bigger bet.",
            style["caption"],
        )
    )
    add(_figure("09_alpha_vs_mirror.png"))
    add(
        Paragraph(
            "Hand each rule's average equity exposure to a static, do-nothing allocation and let it trade "
            "<i>once</i>. It beats every rule. The single positive number (daily-drop, +0.1%) is noise: that "
            "rule spends its cash in the first years and becomes buy &amp; hold, which is exactly what its "
            "mirror already is.",
            style["caption"],
        )
    )

    add(PageBreak())
    add(Paragraph("7. Survivorship bias, priced", style["h1"]))
    add(_figure("10_survivorship_bias.png"))
    gap = study["survivorship_gap"]
    bh_inflation = float(gap[gap["rule"] == "buy_hold"]["inflation_x"].iloc[0])
    cd_inflation = float(gap[gap["rule"] == "constant_dollar"]["inflation_x"].iloc[0])
    add(
        Paragraph(
            f"Running both universes turns a caveat into a measurement. Choosing the top 20 with hindsight "
            f"inflates buy &amp; hold by <b>{bh_inflation:.1f}×</b> — and the constant-dollar rule by only "
            f"<b>{cd_inflation:.2f}×</b>. The asymmetry has an exact cause: the rule's P&amp;L depends on "
            "ln(R), and the logarithm is nearly blind to the difference between a good stock and a legendary "
            "one. A strategy immune to survivorship bias sounds like a virtue. It is the same property that "
            "makes it immune to <i>success</i>.",
            style["caption"],
        )
    )

    add(PageBreak())
    add(Paragraph("8. The unbounded downside", style["h1"]))
    add(_figure("13_cash_requirement.png"))
    add(
        Paragraph(
            "Holding the anchor through a decline from P₀ to P_min costs K · ln(P₀/P_min) in cash — which "
            "<b>diverges</b> as the price approaches zero. Buy &amp; hold has a floor: you cannot lose more "
            "than you put in. The rule has none; it keeps buying. In the real backtest, AIG and Citigroup "
            "drove their cash sleeves to exactly $0.00 in February and March 2009 — the bottom of the crisis. "
            "The rule ran out of money at the precise moment its thesis was about to pay.",
            style["caption"],
        )
    )
    add(_figure("16_aig_case_study.png"))
    add(
        Paragraph(
            "AIG is the rule's best trade in twenty years — and it is disqualified. The strategy profits "
            "there only because the price never reached zero, and the price never reached zero because the "
            "US Treasury injected $182 billion and took 79.9% of the company. Nothing in the rule produced "
            "that outcome. A backtest that counts this as a win is measuring fiscal policy, not a strategy.",
            style["caption"],
        )
    )

    add(PageBreak())
    add(Paragraph("9. What a bankruptcy actually costs", style["h1"]))
    add(_figure("14_montecarlo_bankruptcy.png"))
    add(_figure("15_montecarlo_distribution.png"))
    add(
        Paragraph(
            f"The 20-year window contains zero bankruptcies among the top 20 — because the two it was headed "
            f"for were prevented by bailout. Monte Carlo restores them. At a {mc.annual_hazard:.0%}/year hazard "
            f"over {mc.years:.0f} years, {mc.bankruptcy_rate:.0%} of paths see a default and {mc.ruin_rate:.0%} "
            f"exhaust the cash sleeve. Buy &amp; hold's worst path ends at {money(mc.bh_worst)} — it loses the "
            f"stock but keeps the cash. The rule's worst path ends at <b>{money(mc.cd_worst)}</b>: it feeds the "
            f"cash into the dying company and loses everything. Skew: {mc.bh_skew:+.1f} for buy &amp; hold, "
            f"{mc.cd_skew:+.2f} for the rule. One is a lottery ticket; the other sells insurance and is short "
            "the tail.",
            style["caption"],
        )
    )

    add(PageBreak())
    add(Paragraph("10. Costs: the easy criticism fails, the real one lands", style["h1"]))
    add(_figure("11_cost_sensitivity.png"))
    add(
        Paragraph(
            "It would be convenient to say costs kill the rule. They do not — the orders are $1–5, so even "
            "50 bps of round-trip spread costs it only a fraction of a percent of CAGR. That criticism is "
            "wrong and this study does not make it. What <i>is</i> lethal is fixed commission: ~45,000 orders "
            "at $1 each destroys the strategy outright. And in 2006 a retail order cost $5–10, with no "
            "fractional shares to place a $1 trade at all. The rule is an artifact of the zero-commission era, "
            "back-tested across 13 years in which it could not have been run.",
            style["caption"],
        )
    )

    add(Paragraph("11. Conclusions", style["h1"]))
    conclusions = [
        (
            "The rule has a name and a closed form.",
            "It is constant-dollar rebalancing, and it earns K·Σ(simple returns) — the arithmetic sum, "
            "not the geometric product. Everything else follows from that one line.",
        ),
        (
            "The rebalancing bonus is real, and it is a trap.",
            "The +½·RV volatility harvest exists and is measurable. It cancels the variance drag and "
            "hands back the arithmetic mean. What it cannot do is compound — and compounding is the "
            "entire reason to own equities for 20 years.",
        ),
        (
            "It wins exactly where the mathematics says it must.",
            "High volatility, going nowhere: Citigroup, Bank of America, AIG. Three names out of forty, "
            "all of them disasters. If a strategy's edge lives only in the wreckage, it is not an equity "
            "strategy — it is a distressed one, and it should be priced as such.",
        ),
        (
            "Its best trade was underwritten by the taxpayer.",
            "The AIG profit exists because the price never hit zero, and it never hit zero because "
            "Congress prevented it. The rule is short an unbounded put on every name it owns, and in the "
            "one instance where that put nearly paid, the strike was defended by $182 billion of public money.",
        ),
        (
            "What looks like alpha is exposure.",
            "The accumulating variants beat a cash-heavy benchmark by holding more stock, not by trading "
            "well. Against a static allocation with the same average exposure, every rule loses.",
        ),
        (
            "If you want the volatility harvest, take the fraction, not the dollar.",
            "Constant-<i>mix</i> rebalancing (Shannon's demon) targets a fixed share of wealth rather than "
            "a fixed number of dollars. The anchor grows with the portfolio, compounding survives, and the "
            "harvest is still collected. It is the same idea, correctly specified.",
        ),
    ]
    for index, (headline, detail) in enumerate(conclusions, 1):
        add(Paragraph(f"<b>{index}. {headline}</b> {detail}", style["body"]))

    add(Spacer(1, 8))
    add(
        Paragraph(
            "The deliverable is the method, not the money. The rule is elegant, intuitive, and wrong — "
            "and it is wrong for a reason that can be written on one line and checked against twenty years "
            "of data. That is worth more than a strategy that works for reasons nobody can state.",
            style["verdict"],
        )
    )

    add(Spacer(1, 10))
    add(
        Paragraph(
            f"Period {config.period.start} → {config.period.end} · "
            f"${config.portfolio.anchor_per_stock:.0f} anchor + "
            f"${config.portfolio.cash_per_stock:.0f} cash per name · "
            f"{mc.n_paths:,} Monte Carlo paths, seed {config.montecarlo.seed} · "
            "Data: Yahoo Finance, adjusted. Educational research; not investment advice.",
            style["caption"],
        )
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.0 * cm,
        bottomMargin=2.0 * cm,
        title="Constant-Dollar Rebalancing — A Backtesting Study",
        author="Pedro Braiti",
    )
    document.build(story)
    print(f"\n  PDF: {path}")
    return path
