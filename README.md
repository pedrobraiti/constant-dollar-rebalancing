# Constant-Dollar Rebalancing — Why "$1 for Every 1% It Drops" Cannot Work

[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-33%20passing-brightgreen.svg)](tests/)
[![Data](https://img.shields.io/badge/data-Yahoo%20Finance-orange.svg)](https://finance.yahoo.com/)
[![Report](https://img.shields.io/badge/report-PDF-red.svg)](output/constant_dollar_study.pdf)

There is a strategy that circulates in trading videos and sounds like free money: put **$100 into
every stock**, and whenever one drops, buy the dip in proportion — *falls 1%, buy $1; falls 5%, buy
$5*. Spread it across thousands of names and let the volatility pay you.

It has an intuition behind it that is not stupid. It buys weakness, sells strength, and harvests
oscillation. It even has a real, measurable edge inside it — one that most of its critics get wrong.

It also has a name, a closed-form solution, and a fatal flaw. **This study finds all three.**

The answer, told without spin, is below.

---

## TL;DR

- 🎯 **The rule is not new — it is *constant-dollar rebalancing*.** A $100 position that falls 1% is
  worth $99; buying $1 restores it to exactly $100. The rule holds a fixed *dollar* amount in every
  name, forever. Perold & Sharpe (1988) called this the extreme *concave* strategy.

- 🧮 **It has an exact closed form**, and this study verifies it against a day-by-day engine to a
  **median error of 1.4%**:
  > **P&L = K · Σ(simple returns) = K · [ ln(P_T/P_0) + ½ · realized variance ]**

- ⚡ **The rebalancing bonus is REAL.** That `+½·RV` term is a genuine volatility harvest — the same
  quantity that prices a variance swap and underpins the VIX. Anyone telling you rebalancing creates
  nothing is wrong. It creates exactly ½·RV.

- 💀 **And it is a trap.** The harvest only cancels the variance drag, handing back the *arithmetic*
  mean. The rule earns **simple interest on a fixed base**; buy & hold **compounds**. Over 20 years,
  linear versus exponential is not a contest. On today's top 20, the rule captured **3.2%** of what
  buy & hold did — it sold NVDA, one dollar at a time, the entire way from $0.05 to $180.

- 📉 **It wins on exactly 3 of 40 names** — Citigroup, Bank of America and AIG. All three are
  financial-crisis wreckage, and the mathematics says in advance that these are the *only* kind it
  can win on: high volatility, going nowhere.

- 🏛️ **Its single best trade was underwritten by the taxpayer.** The rule profits on AIG only because
  the price never reached zero — and the price never reached zero because the US Treasury injected
  **$182 billion**. A backtest that books this as a win is measuring fiscal policy, not a strategy.

- 🕳️ **Its downside has no floor.** Buy & hold can lose the $100 you put in. The rule keeps buying,
  so it can lose the cash too. In Monte Carlo with a 1%/year bankruptcy hazard, buy & hold's worst
  path ends at **$281**; the rule's worst path ends at **$0**.

- 🪤 **And the "fixed" versions are an illusion.** The dip-buying variants appear to crush buy & hold.
  They don't — they just end up ~95% invested instead of 33%. Against a static allocation with the
  same average exposure, **every rule loses**.

> **One-sentence verdict:** the volatility harvest is real, the rule that collects it is broken, and
> the fix is to anchor on a *fraction* of your wealth instead of a *number of dollars*.

📄 **Full technical report:** [`output/constant_dollar_study.pdf`](output/constant_dollar_study.pdf)

---

## Table of contents

- [The rule, and what it actually is](#the-rule-and-what-it-actually-is)
- [Data & methodology](#data--methodology)
- [Results](#results)
  - [1. The mechanic: an anchor that never moves](#1-the-mechanic-an-anchor-that-never-moves)
  - [2. The closed form, and where it breaks](#2-the-closed-form-and-where-it-breaks)
  - [3. Arithmetic vs. geometric — the whole story](#3-arithmetic-vs-geometric--the-whole-story)
  - [4. The break-even frontier](#4-the-break-even-frontier)
  - [5. The honest universe](#5-the-honest-universe)
  - [6. The trap: exposure masquerading as edge](#6-the-trap-exposure-masquerading-as-edge)
  - [7. Survivorship bias, measured in dollars](#7-survivorship-bias-measured-in-dollars)
  - [8. The unbounded downside](#8-the-unbounded-downside)
  - [9. AIG: the trade that doesn't count](#9-aig-the-trade-that-doesnt-count)
  - [10. What a bankruptcy actually costs](#10-what-a-bankruptcy-actually-costs)
  - [11. Costs: the easy criticism fails](#11-costs-the-easy-criticism-fails)
  - [12. The escape hatches that don't save it](#12-the-escape-hatches-that-dont-save-it)
- [Conclusions](#conclusions)
- [What you should do instead](#what-you-should-do-instead)
- [Reproduce it](#reproduce-it)
- [Project structure](#project-structure)
- [Reference document](#reference-document)
- [Disclaimer](#disclaimer)

---

## The rule, and what it actually is

Start with $100 in a stock. It falls 1% — the position is now worth $99. The rule says buy $1. You
are back to exactly $100. It falls 5% — worth $95, buy $5, back to $100. Symmetrically, it rises 1%
to $101, sell $1, back to $100.

Iterate that and the disguise falls off:

```
The rule holds a CONSTANT DOLLAR AMOUNT in every stock, forever.
```

This is a known strategy. Perold & Sharpe (1988), *Dynamic Strategies for Asset Allocation*,
classify it as the extreme **concave** strategy: it sells strength and buys weakness, the mirror
image of CPPI. And because the position size is a known function of price — `n(t) = K / P(t)` — the
P&L can be solved in closed form rather than merely simulated.

Holding `K/P` shares means the gain on day *t* is `(K/P_{t-1}) · (P_t − P_{t-1}) = K · r_t`, where
`r_t` is the **simple** return. Summing:

$$\text{P\&L} \;=\; K \sum_{t} \left( \frac{P_t}{P_{t-1}} - 1 \right) \;=\; K\left[\, \ln\!\frac{P_T}{P_0} \;+\; \tfrac{1}{2}\,\mathrm{RV} \,\right] + O(r^3)$$

Two readings of the same fact, and both matter:

- **Exact (left):** the rule earns the **arithmetic sum** of returns. Buy & hold earns the
  **geometric product**. Everything in this study is a consequence of that sentence.
- **Interpretive (right):** the rule earns the **log return plus half the realized variance**. That
  second term is the *volatility harvest* — the identical decomposition used to replicate a log
  contract and price a variance swap (Neuberger 1994; Demeterfi–Derman–Kamal–Zou 1999), and the
  foundation of the VIX.

So the folk intuition is half right. There *is* free money in the oscillation, and it is worth
exactly ½·RV. The problem is what you give up to collect it.

---

## Data & methodology

| | |
|---|---|
| **Source** | [Yahoo Finance](https://finance.yahoo.com/) via `yfinance`, adjusted, cached as Parquet |
| **Period** | Daily, **2006-01-01 → 2026-07-01** (20.5 years) |
| **Universe A — *point-in-time*** | The 20 largest S&P 500 companies **as of end-2005**, chosen with 2005 information and held throughout. Includes Citigroup, Bank of America and AIG — the three names a hindsight ranking would never list. **This is the honest test.** |
| **Universe B — *hindsight*** | Today's top 20 by market cap (NVDA, AAPL, GOOGL, MSFT, AMZN, AVGO, META, TSLA, MU, BRK-B, LLY, AMD, WMT, JPM, V, JNJ, XOM, INTC, CSCO, MA). This was the original request. Every name is here *because it went up* — and the gap between A and B **measures** the survivorship bias rather than apologising for it. |
| **Capital** | **$100 anchor + $200 cash per name = $300 committed × 20 = $6,000.** The cash is not free: it is capital that cannot be used elsewhere, it earns T-bills (`^IRX`), and it sits in the **denominator of every return**, including the benchmark's. |
| **The five rules** | `buy_hold` · `constant_dollar` (the literal symmetric rule) · `dip_only` (buy the dip, never trim) · `daily_drop` (buy $1 per 1% *down day*, never sell) · `constant_mix` 50/50 (Shannon's demon — the theoretically correct cousin) |
| **Benchmarks** | (i) **Buy & hold, fully invested** — all $300/name in stock, the thing a real person would do with the same money; (ii) a **matched-exposure static mirror** for each rule, holding its *average* equity exposure with zero trading, to separate "is the rule good?" from "was that exposure good?" |
| **No lookahead** | Signal reads the close of *t*; the order fills at the **open of t+1**. Enforced by a causality test: tripling all prices from day *k* onward must leave every value before *k* bit-identical. |
| **Costs** | Spread + slippage + commission on **every** order, plus a $1 minimum order size. Fractional shares assumed (see §11 — they did not exist for most of this period). |
| **Cash is finite** | When a sleeve runs out of cash it **cannot buy**, the purchase is truncated, and the day is flagged as ruin. A strategy that needs infinite credit must say so out loud. |
| **Tax** | FIFO lots with holding-period classification — the assumption most *favourable* to the rule. |
| **Validation** | Closed-form identity check · causality (anti-lookahead) test · matched-exposure benchmarks · cost, commission, band and cash sweeps · 10,000-path Monte Carlo with a bankruptcy death-spiral · boundary-robustness on the universe cut-off |
| **Reproducibility** | Fixed seed (42). Every figure and number below is produced by the pipeline — nothing is hand-edited. |

All numbers come from `scripts/run_study.py`; the figures from `scripts/build_report.py`.

---

## Results

### 1. The mechanic: an anchor that never moves

![The rule explained](output/figures/01_the_rule_explained.png)

*NVDA ran **686×** over the period. The constant-dollar position ended at **$100** — the same $100 it
started with. Every 1% the stock rose, the rule sold $1. It did this for twenty years, all the way
from $0.05 to $180. The anchor holding is not a bug in the implementation; it is the definition of the
strategy. And it is the entire problem.*

---

### 2. The closed form, and where it breaks

![Identity check](output/figures/04_identity_check.png)

The theory was written **before** the engine was run. Frictionless and with unconstrained cash, the
day-by-day simulator reproduces `K · Σ(simple returns)` with a **median error of 1.4%** across the 20
point-in-time names. When an analytical prediction and an independent implementation agree that
closely, both are probably right — and everything downstream inherits that confidence.

But look at the right panel, because it is the more interesting one. **The residual is not noise — it
is the overnight gap.** The closed form implicitly rebalances at the *close*; a strategy you could
actually run only trades at the next *open*. Where that gap is small (JNJ: 0.4%/day) theory and engine
agree within ~1%. Where it is violent — the crisis financials, with AIG gapping **61% in a single
session** — they diverge by more than 100%.

*Which means AIG's "victory" is not even the victory the theory promises. Its magnitude is dominated by
overnight-gap luck, not by the logic of the strategy. Hold that thought until §9.*

---

### 3. Arithmetic vs. geometric — the whole story

![Arithmetic vs geometric](output/figures/07_arithmetic_vs_geometric.png)

Under geometric Brownian motion with drift μ, the log return has expectation `(μ − ½σ²)T`. Add the
harvest `+½σ²T` and the σ² cancels exactly:

$$\mathbb{E}[\text{rule}] = K\,\mu\,T \qquad\qquad \mathbb{E}[\text{buy \& hold}] = K\left(e^{\mu T} - 1\right)$$

There it is. The volatility harvest is real, and all it does is **give back what volatility took**,
leaving the arithmetic mean. It pays you **simple interest on a fixed base**. Buy & hold **compounds**.

Over twenty years at the universe's own μ = 12.6%, that is **$257 versus $1,213** per $100 anchored.
The rule is not losing to buy & hold because of costs, or taxes, or bad luck. It is losing because it
refuses to let the position grow — and letting the position grow is the only reason to own equities
for two decades.

---

### 4. The break-even frontier

![Break-even frontier](output/figures/06_breakeven_frontier.png)

Set the rule's P&L equal to buy & hold's and solve. The rule wins **if and only if**

$$\mathrm{RV} > 2\,(R - 1 - \ln R) \qquad\Longleftrightarrow\qquad \sigma > \sqrt{\frac{2\,(R - 1 - \ln R)}{T}}$$

The right-hand side is the **compounding gap** — zero for a stock that goes nowhere, explosive for a
winner. This single line, which contains no fitted parameter, decides everything:

| Stock's gross return R | Volatility needed to break even (T = 20.5y) |
|---|---|
| **1× (flat)** | **0% — any volatility wins** |
| 2× | 17% |
| 10× | 81% |
| 100× | 304% |
| **686× (NVDA)** | **814% — does not exist** |

*The green region is where the rule lives: high volatility, going nowhere. Of the 40 names tested,
exactly **three** land there — Citigroup, Bank of America and AIG. Every other name, in both
universes, sits in the red. The frontier predicted this before a single backtest was run, and the data
placed each dot exactly where the mathematics said it would go.*

And here is the same fact as an autopsy, name by name — the two terms of the closed form stacked
against what buy & hold earned on the identical stock:

![P&L decomposition](output/figures/05_pnl_decomposition.png)

*The blue bar is the log return the rule keeps; the gold bar on top of it is the volatility harvest it
collects. Together they are the rule's entire P&L. The green bar beside them is buy & hold. On the
three financial-crisis names the gold bar is enormous — AIG's harvest alone is **+$369** per $100 —
and that is precisely where the rule wins. Everywhere else the green bar simply towers over both.*

---

### 5. The honest universe

![Equity curves, point-in-time](output/figures/02_equity_curves_pit2006.png)

Twenty companies chosen with **2005 information** — survivors and casualties alike — each given the
same $300. The dashed black line is a person who bought the twenty stocks and went to sleep.

| Strategy | Final value | CAGR | Sharpe | Max DD | Avg exposure | Orders | Names out of cash | Alpha vs. static mirror |
|---|---|---|---|---|---|---|---|---|
| Buy & hold (anchor + idle cash) | $19,466 | 5.91% | 0.56 | −17.4% | 48% | 0 | 0/20 | **−$4,631** |
| **Constant-dollar ($1 per 1%)** | **$13,802** | **4.15%** | 0.47 | −19.9% | 24% | 44,615 | **2/20** | **−$2,317** |
| Dip-only (never trim) | $28,227 | 7.85% | 0.55 | −27.7% | 65% | 350 | 3/20 | **−$1,582** |
| Daily-drop (buy every red day) | $40,537 | 9.77% | 0.53 | −46.9% | 95% | 2,142 | **20/20** | +$1,097 |
| Constant-mix 50/50 (Shannon) | $21,506 | 6.43% | 0.54 | −28.6% | 50% | 50,125 | 0/20 | **−$3,260** |
| ***Buy & hold, fully invested*** | ***$41,088*** | ***9.85%*** | ***0.53*** | ***−48.2%*** | ***100%*** | ***20*** | ***—*** | ***(is the mirror)*** |

*The literal rule turns $6,000 into $13,802. Simply owning the same twenty stocks turns it into
$41,088 — **three times as much**, with twenty orders instead of forty-four thousand. And on today's
top 20 the gap becomes obscene: $19,128 versus $603,600. The rule captured **3.2%** of what buying the
stocks captured.*

Two things in that table deserve to be said out loud, because they cut in opposite directions and an
honest study reports both:

- **In the rule's favour:** its maximum drawdown is −19.9%, far shallower than the −48.2% of a fully
  invested portfolio. It is a genuinely calmer ride.
- **Against it:** that calm is bought with cash, not skill. It holds only 24% equity on average. And
  note the row above it — passive buy & hold, at **twice** the exposure (48%), drew down **less**
  (−17.4%). *The rule takes a deeper drawdown than a passive book holding twice as much stock*,
  because when the market falls the rule is buying into it while a passive book is simply shrinking.
  Per unit of risk taken, it is the worse instrument: Sharpe 0.47 against 0.56.

![Equity curves, hindsight](output/figures/03_equity_curves_today.png)

---

### 6. The trap: exposure masquerading as edge

Look again at the table above and you will notice something that should stop you: **`daily_drop`
returned 9.77% and appears to beat buy & hold.** If the study ended there, it would end with a lie.

![Exposure over time](output/figures/08_exposure_over_time.png)

It does not beat buy & hold. **It *becomes* buy & hold.** It shovels the idle $200 into the stock over
the first few years, ends up **95% invested**, and rides the same market — while the naive `buy_hold`
row it is being compared against is sitting at 33% equity with two-thirds of its money in T-bills. In
a market that went up, more exposure wins. That is not an edge; it is a bigger bet.

The tell is right there in the table: `daily_drop` ran out of cash on **20 of 20 names**. It is not
rebalancing. It is a lump-sum purchase wearing a rebalancing costume.

![Alpha vs mirror](output/figures/09_alpha_vs_mirror.png)

*So we strip the exposure out. Give each rule's **average equity exposure** to a static allocation that
buys once and never trades again, and let them race. The static mirror wins **every time**. The one
positive number — `daily_drop`, +$627 on $565,000, or +0.1% — is noise, and it is noise for a reason:
that rule's mirror is a fully-invested buy & hold, which is what the rule already turned itself into.*

**Not one of these rules produces alpha. Every apparent win is exposure.**

---

### 7. Survivorship bias, measured in dollars

![Survivorship bias](output/figures/10_survivorship_bias.png)

Running both universes converts a caveat into a measurement. Picking the top 20 with hindsight and
back-testing from 2006 inflates buy & hold by **10.8×** — and the constant-dollar rule by only
**1.39×**.

That asymmetry has an exact cause, and it is the sharpest thing in this study. **The rule's P&L depends
on `ln(R)`, and the logarithm is nearly blind to the difference between a good stock and a legendary
one.** NVDA returning 686× instead of 6× moves buy & hold by a factor of a hundred and moves the rule
by a factor of two.

A strategy immune to survivorship bias sounds like a virtue. It is the *same property* that makes it
immune to success.

---

### 8. The unbounded downside

![Cash requirement](output/figures/13_cash_requirement.png)

Holding the anchor through a decline from `P₀` to `P_min` consumes

$$\text{cash} = K \cdot \ln\!\left(\frac{P_0}{P_{\min}}\right) \;\longrightarrow\; \infty \quad \text{as } P_{\min} \to 0$$

−50% costs 0.7×K. −90% costs 2.3×K. −99% costs 4.6×K. **Bankruptcy costs infinity.** Buy & hold has a
floor — you cannot lose more than you put in. The rule has none, because it keeps buying.

This is not hypothetical. In the real backtest, **AIG and Citigroup drove their cash sleeves to exactly
$0.00** — on 17 February and 2 March 2009, the bottom of the crisis. The rule ran out of money at the
precise moment its thesis was about to pay off. That is the classic martingale death: right, and broke.

---

### 9. AIG: the trade that doesn't count

![AIG case study](output/figures/16_aig_case_study.png)

AIG is the rule's single best trade in twenty years. It is also disqualified.

The stock fell **91%**. Buy & hold lost $91 of its $100. The rule *made* money — the volatility harvest
(½·RV = 369) overwhelmed the collapse (K·ln R = −241). On paper it is a triumph, and it is exactly what
the break-even frontier predicts.

**It happened only because the price never reached zero. And the price never reached zero because on 16
September 2008 the US Treasury injected $182 billion and took 79.9% of the company.**

Nothing in the rule produced that outcome. No parameter, no insight, no risk control. A backtest that
books this as a win is not measuring a strategy — it is measuring an act of Congress. Change that one
decision and the rule's best trade becomes an unbounded loss, because it would have kept buying all the
way into the zero.

---

### 10. What a bankruptcy actually costs

The 20-year window contains **zero bankruptcies** among the top 20 — because the two it was heading for
were prevented by bailout. Monte Carlo puts them back.

![Monte Carlo, bankruptcy](output/figures/14_montecarlo_bankruptcy.png)
![Monte Carlo, distribution](output/figures/15_montecarlo_distribution.png)

Bankruptcy is modelled as a **death spiral** — a year of collapse the rule averages down into — rather
than a merciful jump to zero, because the merciful version would be *generous*: it would deny the rule
the chance to throw its cash into the grave, which is exactly what it would do.

At a 1%/year hazard over 20.5 years:

| | Buy & hold | Constant-dollar |
|---|---|---|
| Bankruptcies seen | 19.1% of paths | 19.1% of paths |
| Cash sleeve wiped out | — | **9.1% of paths** |
| Median outcome | $627 | $642 |
| **5th percentile** | **$281** | **$0** |
| **Worst path** | **$281** | **$0** |
| **Skew** | **+10.5** | **−0.76** |
| Rule beats B&H | — | 34.1% of paths |

*Read the last three rows slowly. Buy & hold's worst case is **$281**: the company dies, you lose the
$100 of stock, and you still have the $200 of cash. The rule's worst case is **$0**: it feeds the cash
into the corpse and loses everything. And the skew tells you what kind of animal each one is — buy &
hold is a lottery ticket (+10.5, a few enormous winners carry it); the rule is an insurance seller
(−0.76, many small wins and a catastrophic tail). It is picking up pennies in front of a steamroller,
and the steamroller is called Chapter 11.*

---

### 11. Costs: the easy criticism fails

![Cost sensitivity](output/figures/11_cost_sensitivity.png)

It would be *convenient* to say that 44,615 orders get eaten by trading costs. **That criticism is
wrong, and this study does not make it.** The orders are $1–$5 each; charging even 50 bps of round-trip
spread on them costs the rule **0.12 percentage points** of CAGR over twenty years. The proportional
cost objection simply does not hold, and it is worth saying so plainly rather than reaching for the
cheap kill.

What *is* lethal is **fixed cost per order**:

| Commission per order | Total commission paid | CAGR |
|---|---|---|
| $0.00 (today) | $21 | 4.15% |
| $0.01 | $467 | 3.94% |
| $0.05 | $2,251 | 3.00% |
| **$1.00** | **$7,937** | **−5.96%** |
| **$5.00 (retail, 2006)** | **$14,386** | **−100% (account destroyed)** |

And there is a harder problem than money. A $1 order requires **fractional shares**, which did not
reach US retail until around 2019–2020. Commissions did not hit zero until late 2019.

> **This strategy could not have been executed for 13 of the 20 years it is being back-tested on.** It
> is an artifact of the zero-commission era, and the backtest that flatters it is running on a market
> that did not exist.

---

### 12. The escape hatches that don't save it

![Band and cash](output/figures/12_band_and_cash.png)

Two obvious rescues, and the honest result is that **both work — and neither matters**.

- *"Just rebalance less often."* A 20% band cuts orders **60×** (44,615 → 744) and costs only **0.06 pp**
  of CAGR. It genuinely fixes the commission problem and makes the rule executable. The CAGR goes from
  4.15% to 4.09%.
- *"Just hold more cash."* Going from 0.5× to 5× cash eliminates ruin entirely (6 names → 0) and lifts
  the Sharpe from 0.44 to 0.50. The CAGR goes from 5.37% to 3.07%.

Every dial you turn lands the rule somewhere between **3% and 5% CAGR**, against **9.85%** for simply
owning the stocks. The tuning is not the problem. **The arithmetic is the problem**, and no parameter
reaches it.

Tax makes it worse, and structurally so: the rule realises gains every time it trims, paying **101 bps
of CAGR** per year to the IRS, while buy & hold defers its entire tax bill for twenty years and
compounds the deferral. That advantage has nothing to do with cleverness and cannot be traded away.

---

## Conclusions

1. **The rule has a name and a closed form.** It is constant-dollar rebalancing, and it earns
   `K · Σ(simple returns)` — the arithmetic sum, not the geometric product. Every other finding in this
   study is a corollary of that one line, and the line was verified against the engine to a 1.4% median
   error before any conclusion was drawn.

2. **The rebalancing bonus is real, and it is a trap.** The `+½·RV` volatility harvest exists, is
   measurable, and is the same object that prices a variance swap. What it does is cancel the variance
   drag and hand back the arithmetic mean. What it cannot do is **compound** — and compounding is the
   entire reason to hold equities for twenty years. An edge that is real and insufficient is far more
   dangerous than one that is obviously fake, because it survives every naive test you throw at it.

3. **It wins exactly where the mathematics says it must, and nowhere else.** High volatility, going
   nowhere: Citigroup, Bank of America, AIG. Three names out of forty, all of them disasters. If a
   strategy's entire edge lives in the wreckage, it is not an equity strategy — it is a distressed one,
   and it should be capitalised, hedged and priced like one.

4. **Its best trade was underwritten by the taxpayer.** The AIG profit exists because the price never
   hit zero, and it never hit zero because Congress spent $182 billion. The rule is short an unbounded
   put on every name it owns; in the one case where that put nearly paid, the strike was defended with
   public money. You cannot underwrite a strategy on the assumption that the Treasury will show up.

5. **What looks like alpha is exposure.** The dip-buying variants beat a cash-heavy benchmark by holding
   more stock, not by trading well. Measured against a static allocation with the same average exposure,
   **every rule in this study loses**. Any backtest that reports a return without reporting the exposure
   that produced it is not a result — it is a press release.

6. **Survivorship bias cuts both ways, and it is measurable.** Choosing today's winners inflates buy &
   hold 10.8× and the rule 1.39×. The rule's immunity is not robustness; it is the logarithm refusing to
   distinguish a great company from a legendary one — the same reason it fails.

---

## What you should do instead

The intuition behind the rule is not worthless. It is *mis-specified*. Anchor on a **fraction of your
wealth** rather than a **number of dollars**, and the idea survives:

```
constant-DOLLAR:    target = $100                    → anchor is fixed → no compounding
constant-FRACTION:  target = w × (stock + cash)      → anchor grows    → compounding survives
```

That is **constant-mix rebalancing** — Shannon's demon — and it collects the same volatility harvest
while letting the position grow with the portfolio. In this study it returned **6.43%** at 50% average
equity exposure, versus **4.15%** for the constant-dollar rule at 24%.

It still does not beat its own matched-exposure mirror (−$3,260; rebalancing bonus ≠ alpha, and this
study will not pretend otherwise). But it is the version of the idea that the mathematics endorses,
and the difference between the two is the difference between a good instinct and a working strategy.

> The backtester *measures* an edge; it does not *create* one. What it can do — and did here — is tell
> you exactly which part of your intuition was right, which part was wrong, and why.

---

## Reproduce it

The first run downloads and caches the data; later runs are offline. The tables
([`output/RESULTS.md`](output/RESULTS.md)), all 16 figures and the PDF are committed, so you can read
the whole study without running anything. (The raw `output/study.pkl` is *not* committed — it is 60 MB
of cached DataFrames and regenerates in about two minutes.)

```powershell
# Windows / PowerShell (Python 3.12+)
py -3.12 -m venv .venv
& ".venv\Scripts\Activate.ps1"          # if blocked: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt
pip install -e .

pytest -q                                # 33 tests, offline, synthetic fixtures
python scripts/run_study.py              # study → output/study.pkl + output/RESULTS.md
python scripts/build_report.py           # 16 figures + PDF + terminal scorecard
```

```bash
# macOS / Linux
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
pytest -q
python scripts/run_study.py && python scripts/build_report.py
```

Or run the whole thing end to end with `python main.py`.

Universes, period, anchor, cash, costs, taxes, bands and Monte Carlo settings all live in
[`config.yaml`](config.yaml); nothing requires touching code.

---

## Project structure

```
├── config.yaml                  # every parameter of the study
├── main.py                      # end-to-end: study → figures → PDF → scorecard
├── BACKTEST_BRIEF.md            # the original request, its ambiguities, and the decisions taken
├── src/constdollar/
│   ├── config.py                # typed, frozen config loaded from YAML
│   ├── data/
│   │   ├── universe.py          # the two universes — and why there must be two
│   │   └── loader.py            # yfinance + Parquet cache (the only networked layer)
│   ├── theory/
│   │   └── decomposition.py     # the closed form, the break-even frontier, the cash divergence
│   ├── engine/
│   │   ├── rules.py             # the five rules
│   │   ├── costs.py             # spread, slippage, commission, minimum order
│   │   └── backtest.py          # t+1 execution, FIFO tax lots, finite cash, ruin
│   ├── metrics/
│   │   └── performance.py       # scorecards + the matched-exposure benchmarks
│   ├── analysis/
│   │   ├── sensitivity.py       # cost, commission, band, cash and tax sweeps
│   │   ├── survivorship.py      # the bias, priced in dollars
│   │   └── montecarlo.py        # GBM + bankruptcy death-spiral
│   ├── reporting/               # style, 16 figures, PDF, terminal scorecard, RESULTS.md
│   └── runner.py                # the pipeline
├── scripts/
│   ├── run_study.py
│   └── build_report.py
├── tests/                       # 33 tests: causality, identity, ruin, benchmarks, Monte Carlo
└── output/
    ├── figures/*.png            # committed, so the README renders on GitHub
    ├── RESULTS.md               # every table, generated
    └── constant_dollar_study.pdf
```

---

## Reference document

The original brief, the ambiguities it contained, and the decisions taken to make it testable:
[`BACKTEST_BRIEF.md`](BACKTEST_BRIEF.md).

Academic anchors: Perold & Sharpe (1988), *Dynamic Strategies for Asset Allocation*, FAJ 44(1) ·
Neuberger (1994), *The Log Contract* · Demeterfi, Derman, Kamal & Zou (1999), *More Than You Ever
Wanted to Know About Volatility Swaps*, Goldman Sachs Quantitative Strategies.

---

## Disclaimer

This is an educational and research project. **Nothing here is investment advice.** The strategy
analysed is a real strategy that real people advocate, and it is analysed here in order to be
understood — not endorsed. Retail day trading has a negative base rate (≈97% of participants lose
money — Chague & De-Losso, USP/FGV), and strategies with unbounded downside carry the risk of total
loss. Past performance does not guarantee future results.

Licensed under the [MIT License](LICENSE).
