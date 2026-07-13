"""Varreduras. Um resultado que só existe num ponto do espaço de parâmetros não é
um resultado — é uma coincidência bem vestida.

Três eixos importam nesta estratégia, e cada um ataca uma defesa diferente que
alguém poderia levantar em favor dela:

- **Custos.** "Mas hoje corretagem é zero." É — o spread não. E a regra manda
  ~5.000 ordens por ação em 20 anos. A varredura mostra em que nível de fricção
  o bônus de volatilidade inteiro é comido.

- **Banda de rebalanceamento.** "Mas é só não rebalancear todo dia." Rebalancear
  com banda corta o custo — e corta também a colheita de variância, que é a
  única fonte de lucro da regra. A varredura mostra que não existe banda mágica:
  o trade-off é estrutural.

- **Múltiplo de caixa.** "Mas é só ter mais caixa." Mais caixa evita a ruína e
  aumenta o denominador. A varredura mostra os dois efeitos ao mesmo tempo, que é
  a única forma honesta de olhar para eles.
"""

from __future__ import annotations

import pandas as pd

from constdollar.config import Config, Costs
from constdollar.engine.backtest import simulate_portfolio
from constdollar.metrics.performance import evaluate


def cost_sweep(
    panel: dict[str, pd.DataFrame],
    rule_name: str,
    config: Config,
    risk_free: pd.Series,
    round_trip_bps_levels: tuple[float, ...] = (0.0, 2.0, 5.0, 10.0, 20.0, 50.0),
) -> pd.DataFrame:
    """Varre o custo de ida-e-volta, de zero (fantasia) a 50 bps (varejo dos anos 2000)."""
    rows = []
    n = len(panel)

    for rt_bps in round_trip_bps_levels:
        tweaked = Config(
            period=config.period,
            portfolio=config.portfolio,
            costs=Costs(
                half_spread_bps=rt_bps / 4.0,
                slippage_bps=rt_bps / 4.0,
                commission_per_order=config.costs.commission_per_order,
                min_order_usd=config.costs.min_order_usd,
            ),
            taxes=config.taxes,
            strategies=config.strategies,
            montecarlo=config.montecarlo,
            data=config.data,
        )
        portfolio, results = simulate_portfolio(panel, rule_name, tweaked, risk_free)
        perf = evaluate(
            portfolio["sleeve"],
            f"{rt_bps:.0f} bps",
            committed_capital=config.portfolio.committed_per_stock * n,
            risk_free=risk_free,
            exposure=portfolio["exposure"],
        )
        rows.append(
            {
                "round_trip_bps": rt_bps,
                "final_value": perf.final_value,
                "cagr": perf.cagr,
                "sharpe": perf.sharpe,
                "max_drawdown": perf.max_drawdown,
                "total_costs": sum(r.total_costs for r in results.values()),
                "n_orders": sum(r.n_orders for r in results.values()),
                "turnover_usd": sum(r.turnover_usd for r in results.values()),
            }
        )

    return pd.DataFrame(rows)


def commission_sweep(
    panel: dict[str, pd.DataFrame],
    rule_name: str,
    config: Config,
    risk_free: pd.Series,
    levels: tuple[float, ...] = (0.0, 0.005, 0.01, 0.05, 1.0, 5.0),
) -> pd.DataFrame:
    """A corretagem POR ORDEM — o custo que realmente mata esta estratégia.

    O spread proporcional é irrelevante aqui, e isso é uma surpresa que merece
    ser dita em voz alta: as ordens são de US$ 1 a US$ 5, então cobrar 50 bps
    delas custa centavos. A crítica fácil ("os custos comem tudo") simplesmente
    não se sustenta, e o estudo não a usa.

    A corretagem FIXA é outra história. A regra manda ~45.000 ordens em 20 anos.
    A US$ 5 por ordem — o padrão do varejo americano até ~2015 — isso são
    US$ 223.000 de corretagem sobre US$ 6.000 de capital. A estratégia não perde:
    ela é aritmeticamente impossível.

    Some-se a isso que ordens de US$ 1 exigem **ações fracionárias**, que só
    chegaram ao varejo americano por volta de 2019-2020, e a conclusão é dura:
    esta regra não era executável em 2006. Ela é um produto da era de corretagem
    zero — e só se tornou possível de rodar depois que 13 dos 20 anos testados
    já tinham passado.
    """
    rows = []
    n = len(panel)

    for fee in levels:
        tweaked = Config(
            period=config.period,
            portfolio=config.portfolio,
            costs=Costs(
                half_spread_bps=config.costs.half_spread_bps,
                slippage_bps=config.costs.slippage_bps,
                commission_per_order=fee,
                min_order_usd=config.costs.min_order_usd,
            ),
            taxes=config.taxes,
            strategies=config.strategies,
            montecarlo=config.montecarlo,
            data=config.data,
        )
        portfolio, results = simulate_portfolio(panel, rule_name, tweaked, risk_free)
        perf = evaluate(
            portfolio["sleeve"],
            f"${fee:.3f}/order",
            committed_capital=config.portfolio.committed_per_stock * n,
            risk_free=risk_free,
            exposure=portfolio["exposure"],
        )
        rows.append(
            {
                "commission_per_order": fee,
                "final_value": perf.final_value,
                "cagr": perf.cagr,
                "sharpe": perf.sharpe,
                "total_costs": sum(r.total_costs for r in results.values()),
                "n_orders": sum(r.n_orders for r in results.values()),
            }
        )

    return pd.DataFrame(rows)


def band_sweep(
    panel: dict[str, pd.DataFrame],
    rule_name: str,
    config: Config,
    risk_free: pd.Series,
    bands_pct: tuple[float, ...] = (0.0, 1.0, 2.5, 5.0, 10.0, 20.0),
) -> pd.DataFrame:
    """Varre a banda de tolerância: de rebalancear todo dia a quase nunca."""
    rows = []
    n = len(panel)

    for band in bands_pct:
        portfolio, results = simulate_portfolio(
            panel, rule_name, config, risk_free, band_pct=band
        )
        perf = evaluate(
            portfolio["sleeve"],
            f"band {band}%",
            committed_capital=config.portfolio.committed_per_stock * n,
            risk_free=risk_free,
            exposure=portfolio["exposure"],
        )
        rows.append(
            {
                "band_pct": band,
                "final_value": perf.final_value,
                "cagr": perf.cagr,
                "sharpe": perf.sharpe,
                "n_orders": sum(r.n_orders for r in results.values()),
                "total_costs": sum(r.total_costs for r in results.values()),
            }
        )

    return pd.DataFrame(rows)


def cash_sweep(
    panel: dict[str, pd.DataFrame],
    rule_name: str,
    config: Config,
    risk_free: pd.Series,
    multiples: tuple[float, ...] = (0.5, 1.0, 2.0, 3.0, 5.0),
) -> pd.DataFrame:
    """Varre o caixa por ação. O dilema: pouco caixa quebra, muito caixa dilui."""
    rows = []
    n = len(panel)

    for multiple in multiples:
        portfolio, results = simulate_portfolio(
            panel, rule_name, config, risk_free, cash_multiple=multiple
        )
        committed = config.portfolio.anchor_per_stock * (1.0 + multiple) * n
        perf = evaluate(
            portfolio["sleeve"],
            f"cash {multiple}x",
            committed_capital=committed,
            risk_free=risk_free,
            exposure=portfolio["exposure"],
        )
        ruined = [r.ticker for r in results.values() if r.ruined]
        rows.append(
            {
                "cash_multiple": multiple,
                "committed_capital": committed,
                "final_value": perf.final_value,
                "cagr": perf.cagr,
                "sharpe": perf.sharpe,
                "avg_exposure": perf.avg_equity_exposure,
                "n_ruined": len(ruined),
                "ruined": ", ".join(ruined) if ruined else "—",
            }
        )

    return pd.DataFrame(rows)


def tax_drag(
    panel: dict[str, pd.DataFrame],
    rule_name: str,
    config: Config,
    risk_free: pd.Series,
) -> dict:
    """O que sobra depois do Leão.

    A regra realiza ganho toda vez que vende na alta — e vende na alta o tempo
    todo. O buy & hold não realiza nada até o dia em que vende, e por isso compõe
    o imposto diferido junto com o principal. Essa vantagem é estrutural, não
    tem nada a ver com esperteza, e vale muito em 20 anos.

    Lotes FIFO: vende-se o mais antigo primeiro, então boa parte do ganho é de
    longo prazo (20%, não 37%). É a hipótese mais FAVORÁVEL à estratégia.
    """
    n = len(panel)
    committed = config.portfolio.committed_per_stock * n

    pre_tax, pre_results = simulate_portfolio(panel, rule_name, config, risk_free, apply_tax=False)
    post_tax, post_results = simulate_portfolio(panel, rule_name, config, risk_free, apply_tax=True)

    pre = evaluate(pre_tax["sleeve"], "pre-tax", committed, risk_free, pre_tax["exposure"])
    post = evaluate(post_tax["sleeve"], "post-tax", committed, risk_free, post_tax["exposure"])

    return {
        "pre_tax": pre,
        "post_tax": post,
        "taxes_paid": sum(r.taxes_paid for r in post_results.values()),
        "realized_short": sum(r.realized_gains_short for r in post_results.values()),
        "realized_long": sum(r.realized_gains_long for r in post_results.values()),
        "cagr_drag_bps": (pre.cagr - post.cagr) * 1e4,
    }
