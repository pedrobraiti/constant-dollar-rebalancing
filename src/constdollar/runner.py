"""O pipeline ponta a ponta. Uma função, um dicionário de resultados, zero surpresas.

Ordem: dados -> teoria -> simulação -> comparação justa -> análises -> veredito.
A teoria vem ANTES da simulação de propósito. A forma fechada é uma previsão
registrada: ela diz o que a regra deveria render antes de o simulador rodar. Se
os dois discordassem, um dos dois estaria errado — e valeria muito mais saber
disso do que publicar o número bonito.
"""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from constdollar.analysis.montecarlo import hazard_sweep, run_montecarlo
from constdollar.analysis.sensitivity import (
    band_sweep,
    cash_sweep,
    commission_sweep,
    cost_sweep,
    tax_drag,
)
from constdollar.analysis.survivorship import survivorship_gap, winner_concentration
from constdollar.config import Config, Costs, load_config
from constdollar.data.loader import load_panel, load_risk_free
from constdollar.data.universe import UNIVERSES, Universe
from constdollar.engine.backtest import simulate_portfolio
from constdollar.engine.rules import RULES
from constdollar.metrics.performance import (
    buy_hold_with_cash,
    evaluate,
    full_investment_benchmark,
    matched_exposure_benchmark,
)
from constdollar.theory.decomposition import (
    decompose_panel,
    identity_check,
    overnight_gap_stats,
)

OUTPUT_DIR = Path("output")
STUDY_PATH = OUTPUT_DIR / "study.pkl"

MAIN_RULES = ("buy_hold", "constant_dollar", "dip_only", "daily_drop", "constant_mix")


def run_universe(
    universe: Universe,
    config: Config,
    risk_free: pd.Series,
) -> dict:
    """Roda todas as regras num universo e devolve tudo o que o relatório precisa."""
    print(f"\n  [{universe.key}] {universe.label}")
    panel = load_panel(
        universe.tickers,
        config.period.start,
        config.period.end,
        config.data.cache_dir,
    )
    print(f"  {len(panel)} ações carregadas.")

    n = len(panel)
    committed = config.portfolio.committed_per_stock * n
    anchor = config.portfolio.anchor_per_stock

    # --- Teoria: a previsão registrada, antes de simular ---
    decompositions = decompose_panel(panel, anchor)

    # --- Simulação de cada regra ---
    portfolios: dict[str, pd.DataFrame] = {}
    stock_results: dict[str, dict] = {}
    performances: dict[str, object] = {}

    for rule in MAIN_RULES:
        portfolio, results = simulate_portfolio(panel, rule, config, risk_free)
        portfolios[rule] = portfolio
        stock_results[rule] = results
        performances[rule] = evaluate(
            portfolio["sleeve"],
            rule,
            committed_capital=committed,
            risk_free=risk_free,
            exposure=portfolio["exposure"],
        )
        print(
            f"    {rule:16s} final={portfolio['sleeve'].iloc[-1]:>12,.0f}  "
            f"CAGR={performances[rule].cagr:6.2%}  Sharpe={performances[rule].sharpe:5.2f}  "
            f"orders={sum(r.n_orders for r in results.values()):>7,}"
        )

    # --- A forma fechada bate com o simulador? ---
    # Teste limpo: a forma fechada prevê o P&L da AÇÃO — sem juro de caixa e sem
    # custos. Comparar contra o sleeve completo misturaria três efeitos e não
    # testaria nenhum. Roda-se, portanto, uma simulação sem fricção e sem juro,
    # onde a única coisa que sobra é a mecânica do rebalanceamento.
    frictionless = Config(
        period=config.period,
        portfolio=config.portfolio,
        costs=Costs(
            half_spread_bps=0.0,
            slippage_bps=0.0,
            commission_per_order=0.0,
            min_order_usd=0.0,
        ),
        taxes=config.taxes,
        strategies=config.strategies,
        montecarlo=config.montecarlo,
        data=config.data,
    )
    # Caixa ILIMITADO no teste da identidade. Com os US$ 200 reais, a AIG e o
    # Citigroup zeram o caixa em 2009 e o motor fica IMPEDIDO de seguir a regra —
    # medir o erro ali seria medir a ruína, não a teoria. (Que a restrição de caixa
    # exista é o assunto da seção de risco; ela só não pode contaminar a aferição
    # da matemática.)
    unlimited_cash = 1_000.0
    _, clean_results = simulate_portfolio(
        panel, "constant_dollar", frictionless, risk_free=None,
        cash_multiple=unlimited_cash,
    )
    clean_committed = config.portfolio.anchor_per_stock * (1.0 + unlimited_cash)
    clean_pnl = {
        t: float(r.curve["sleeve"].iloc[-1] - clean_committed)
        for t, r in clean_results.items()
    }
    identity = identity_check(decompositions, clean_pnl)

    starved = [t for t, r in clean_results.items() if r.ruined]
    assert not starved, f"o teste da identidade ainda esbarrou em caixa: {starved}"

    # O resíduo que sobra é o GAP OVERNIGHT: a forma fechada rebalanceia no
    # fechamento; um motor honesto só pode negociar na abertura seguinte. Onde o
    # gap é pequeno (JNJ, ~0,4%/dia) a teoria acerta na casa do 1%. Onde ele é
    # violento (AIG chegou a 61% num pregão) as duas coisas se descolam — e é
    # justamente nas financeiras da crise, os únicos nomes em que a regra "vence".
    identity["mean_abs_gap"] = [
        overnight_gap_stats(panel[t])["mean_abs_gap"] for t in identity["ticker"]
    ]

    max_error = identity["error_pct"].abs().max()
    median_error = identity["error_pct"].abs().median()
    worst = identity.loc[identity["error_pct"].abs().idxmax(), "ticker"]
    print(
        f"    forma fechada vs simulador (sem fricção, caixa livre): erro MEDIANO "
        f"{median_error:.2f}%."
    )
    print(
        f"      (pior caso: {worst}, {max_error:.0f}% — gap overnight, não bug. "
        f"Ver figura 04.)"
    )

    # E quanto a fricção real (custos + execução em t+1) come do previsto:
    real_pnl = {
        t: float(r.curve["equity"].iloc[-1] + r.curve["cash"].iloc[-1]
                 - config.portfolio.committed_per_stock)
        for t, r in stock_results["constant_dollar"].items()
    }
    friction = {
        "predicted_total": sum(d.predicted_pnl for d in decompositions),
        "frictionless_total": sum(clean_pnl.values()),
        "with_costs_total": sum(real_pnl.values()),
        "cost_bite_usd": sum(r.total_costs for r in stock_results["constant_dollar"].values()),
    }

    # --- O benchmark que decide a questão: comprar as ações com TODO o capital ---
    full = full_investment_benchmark(
        panel, config.portfolio.committed_per_stock, risk_free
    )
    full_perf = evaluate(
        full, "buy & hold (fully invested)", committed_capital=committed, risk_free=risk_free
    )
    print(
        f"    {'FULL buy & hold':16s} final={full.iloc[-1]:>12,.0f}  "
        f"CAGR={full_perf.cagr:6.2%}  Sharpe={full_perf.sharpe:5.2f}  "
        f"<- o que um investidor de verdade faria com o mesmo dinheiro"
    )

    # --- Comparação justa por regra: mesma exposição média, alocação estática ---
    # Cada regra toma um nível de exposição diferente. Comparar todas ao mesmo
    # benchmark misturaria "a regra é boa?" com "essa exposição é boa?". Cada uma
    # ganha, portanto, o seu próprio espelho estático.
    matched_curves: dict[str, pd.Series] = {}
    matched_perfs: dict[str, object] = {}
    exposures: dict[str, float] = {}

    for rule in MAIN_RULES:
        exposure = float(portfolios[rule]["exposure"].mean())
        exposures[rule] = exposure
        curve = matched_exposure_benchmark(
            panel,
            target_exposure=exposure,
            committed_per_stock=config.portfolio.committed_per_stock,
            risk_free=risk_free,
        )
        matched_curves[rule] = curve
        matched_perfs[rule] = evaluate(
            curve,
            f"static {exposure:.0%} equity",
            committed_capital=committed,
            risk_free=risk_free,
        )

    print("\n    Regra vs. seu espelho estático (mesma exposição média, zero esperteza):")
    for rule in MAIN_RULES:
        actual = float(portfolios[rule]["sleeve"].iloc[-1])
        mirror = float(matched_curves[rule].iloc[-1])
        alpha = actual - mirror
        verdict = "GANHA" if alpha > 0 else "PERDE"
        print(
            f"      {rule:16s} exp={exposures[rule]:5.0%}  regra={actual:>11,.0f}  "
            f"estático={mirror:>11,.0f}  alfa={alpha:>+11,.0f}  {verdict}"
        )

    bh_cash = buy_hold_with_cash(
        panel, anchor, config.portfolio.cash_multiple, risk_free
    )
    bh_cash_perf = evaluate(
        bh_cash, "buy & hold + cash", committed_capital=committed, risk_free=risk_free
    )

    # --- Ruína: quantas ações ficaram sem caixa, por regra ---
    ruin = {
        rule: [r.ticker for r in stock_results[rule].values() if r.ruined]
        for rule in MAIN_RULES
    }

    return {
        "universe": universe,
        "panel_tickers": tuple(panel),
        "n_stocks": n,
        "committed_capital": committed,
        "decompositions": decompositions,
        "identity": identity,
        "friction": friction,
        "portfolios": portfolios,
        "stock_results": stock_results,
        "performances": performances,
        "matched_curves": matched_curves,
        "matched_performances": matched_perfs,
        "exposures": exposures,
        "full_curve": full,
        "full_performance": full_perf,
        "buy_hold_cash_curve": bh_cash,
        "buy_hold_cash_performance": bh_cash_perf,
        "ruin": ruin,
        "concentration": winner_concentration(decompositions),
        "panel": panel,
    }


def calibrate_from_panel(panel: dict[str, pd.DataFrame]) -> tuple[float, float]:
    """Calibra (mu, sigma) do GBM no universo real — média das ações, anualizada."""
    mus, sigmas = [], []
    for frame in panel.values():
        log_returns = np.log(frame["close"] / frame["close"].shift(1)).dropna()
        sigma = float(log_returns.std() * np.sqrt(252))
        # mu aritmético = mu_log + sigma^2/2
        mu = float(log_returns.mean() * 252 + 0.5 * sigma**2)
        mus.append(mu)
        sigmas.append(sigma)
    return float(np.mean(mus)), float(np.mean(sigmas))


def run_study(config_path: str | Path | None = None) -> dict:
    config = load_config(config_path) if config_path else load_config()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print("  CONSTANT-DOLLAR REBALANCING — '$1 for every 1% it drops'")
    print(f"  {config.period.start} -> {config.period.end}")
    print(
        f"  Anchor ${config.portfolio.anchor_per_stock:.0f}/stock + "
        f"${config.portfolio.cash_per_stock:.0f} cash = "
        f"${config.portfolio.committed_per_stock:.0f} committed per name"
    )
    print("=" * 78)

    risk_free = load_risk_free(
        config.data.risk_free_ticker,
        config.period.start,
        config.period.end,
        config.data.cache_dir,
    )
    print(f"\n  Risk-free ({config.data.risk_free_ticker}): "
          f"{risk_free.mean() * 252:.2%} a.a. médio no período.")

    universes = {}
    for key in ("pit2006", "today", "pit2006_top25"):
        universes[key] = run_universe(UNIVERSES[key], config, risk_free)

    # --- Viés de sobrevivência, em dólares ---
    finals = {
        key: {
            rule: float(data["portfolios"][rule]["sleeve"].iloc[-1])
            for rule in MAIN_RULES
        }
        for key, data in universes.items()
    }
    gap = survivorship_gap(finals)

    print("\n  Viés de sobrevivência (today vs pit2006):")
    for _, row in gap.iterrows():
        print(f"    {row['rule']:16s} inflação = {row['inflation_x']:5.2f}x")

    # --- Sensibilidades (no universo honesto) ---
    honest = universes["pit2006"]
    panel = honest["panel"]

    print("\n  Varreduras de sensibilidade...")
    costs = cost_sweep(panel, "constant_dollar", config, risk_free)
    commissions = commission_sweep(panel, "constant_dollar", config, risk_free)
    bands = band_sweep(panel, "constant_dollar", config, risk_free)
    cash = cash_sweep(panel, "constant_dollar", config, risk_free)
    taxes = tax_drag(panel, "constant_dollar", config, risk_free)
    print(f"    imposto: arrasto de {taxes['cagr_drag_bps']:.0f} bps de CAGR "
          f"(US$ {taxes['taxes_paid']:,.0f} pagos)")
    lethal = commissions[commissions["commission_per_order"] >= 1.0]
    if not lethal.empty:
        row = lethal.iloc[0]
        print(f"    corretagem a US$ {row['commission_per_order']:.2f}/ordem: "
              f"US$ {row['total_costs']:,.0f} de custo sobre "
              f"{row['n_orders']:,.0f} ordens -> CAGR {row['cagr']:.2%}")

    # --- Monte Carlo com falência ---
    mu, sigma = calibrate_from_panel(panel)
    years = float(np.mean([d.years for d in honest["decompositions"]]))
    avg_rf = float(risk_free.mean() * 252)

    print(f"\n  Monte Carlo: mu={mu:.2%}, sigma={sigma:.2%}, T={years:.1f}a, "
          f"{config.montecarlo.n_simulations:,} caminhos...")

    mc_base = run_montecarlo(
        n_paths=config.montecarlo.n_simulations,
        years=years,
        mu=mu,
        sigma=sigma,
        annual_hazard=config.montecarlo.annual_bankruptcy_hazard,
        anchor=config.portfolio.anchor_per_stock,
        cash_multiple=config.portfolio.cash_multiple,
        seed=config.montecarlo.seed,
        risk_free=avg_rf,
    )
    print(f"    ruína do caixa em {mc_base.ruin_rate:.1%} dos caminhos; "
          f"regra vence o B&H em {mc_base.win_rate:.1%}")

    hazards = [0.0, 0.005, 0.01, 0.02, 0.03, 0.05]
    mc_sweep = hazard_sweep(
        hazards,
        n_paths=config.montecarlo.n_simulations,
        years=years,
        mu=mu,
        sigma=sigma,
        anchor=config.portfolio.anchor_per_stock,
        cash_multiple=config.portfolio.cash_multiple,
        seed=config.montecarlo.seed,
        risk_free=avg_rf,
    )

    study = {
        "config": config,
        "risk_free": risk_free,
        "universes": universes,
        "survivorship_gap": gap,
        "cost_sweep": costs,
        "commission_sweep": commissions,
        "band_sweep": bands,
        "cash_sweep": cash,
        "tax_drag": taxes,
        "montecarlo": mc_base,
        "montecarlo_sweep": mc_sweep,
        "montecarlo_hazards": hazards,
        "calibration": {"mu": mu, "sigma": sigma, "years": years, "risk_free": avg_rf},
    }

    with STUDY_PATH.open("wb") as handle:
        pickle.dump(study, handle)
    print(f"\n  Estudo salvo em {STUDY_PATH}")

    return study


def load_study(path: Path = STUDY_PATH) -> dict:
    with path.open("rb") as handle:
        return pickle.load(handle)
