"""Fixtures sintéticas. A suíte inteira roda offline e determinística.

Um teste que baixa dados da internet não é um teste — é um alarme de que o Yahoo
está no ar. Tudo aqui é construído à mão, com propriedades conhecidas, para que
cada asserção tenha uma resposta calculável no papel.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from constdollar.config import (
    Config,
    Costs,
    Data,
    MonteCarlo,
    Period,
    Portfolio,
    Strategies,
    Taxes,
)


def _frame(closes: np.ndarray, opens: np.ndarray | None = None) -> pd.DataFrame:
    """OHLC a partir de uma série de fechamentos. Se `opens` for None, abre no
    fechamento anterior — o caso sem gap, que torna a t+1 exatamente equivalente
    ao rebalanceamento no fechamento e permite testar a identidade na vírgula."""
    n = len(closes)
    index = pd.bdate_range("2010-01-04", periods=n)
    if opens is None:
        opens = np.concatenate([[closes[0]], closes[:-1]])
    return pd.DataFrame(
        {
            "open": opens,
            "high": np.maximum(opens, closes),
            "low": np.minimum(opens, closes),
            "close": closes,
            "volume": np.full(n, 1e6),
        },
        index=index,
    )


@pytest.fixture
def zero_cost_config() -> Config:
    """Sem fricção, sem imposto, sem banda. O laboratório onde a teoria vale."""
    return Config(
        period=Period(start="2010-01-01", end="2020-01-01"),
        portfolio=Portfolio(anchor_per_stock=100.0, cash_multiple=10.0),
        costs=Costs(
            half_spread_bps=0.0,
            slippage_bps=0.0,
            commission_per_order=0.0,
            min_order_usd=0.0,
        ),
        taxes=Taxes(short_term_rate=0.37, long_term_rate=0.20),
        strategies=Strategies(band_pct=0.0, constant_mix_weight=0.5),
        montecarlo=MonteCarlo(n_simulations=200, annual_bankruptcy_hazard=0.01, seed=42),
        data=Data(risk_free_ticker="^IRX", market_ticker="SPY", cache_dir="data/cache"),
    )


@pytest.fixture
def costly_config(zero_cost_config: Config) -> Config:
    """Com fricção realista, para verificar que o custo de fato morde."""
    return Config(
        period=zero_cost_config.period,
        portfolio=zero_cost_config.portfolio,
        costs=Costs(
            half_spread_bps=5.0,
            slippage_bps=5.0,
            commission_per_order=0.0,
            min_order_usd=0.0,
        ),
        taxes=zero_cost_config.taxes,
        strategies=zero_cost_config.strategies,
        montecarlo=zero_cost_config.montecarlo,
        data=zero_cost_config.data,
    )


@pytest.fixture
def flat_stock() -> pd.DataFrame:
    """Termina onde começou (R = 1), mas oscila. O caso puro da colheita de vol:
    o buy & hold ganha zero e a regra a dólar constante DEVE ganhar ½·RV."""
    cycle = np.array([100.0, 110.0, 100.0, 90.909090909, 100.0])
    closes = np.tile(cycle[1:], 40)
    closes = np.concatenate([[100.0], closes])
    return _frame(closes)


@pytest.fixture
def rising_stock() -> pd.DataFrame:
    """Sobe monotonicamente, sem volatilidade. RV ≈ 0: a regra não tem nada para
    colher e o buy & hold vence por uma distância que é exatamente o gap R − ln R."""
    closes = 100.0 * np.exp(np.linspace(0.0, np.log(10.0), 500))
    return _frame(closes)


@pytest.fixture
def collapsing_stock() -> pd.DataFrame:
    """Cai 99% com vol alta. O caso em que a regra vence — e o caso em que ela
    consome uma montanha de caixa para conseguir isso."""
    rng = np.random.default_rng(7)
    n = 500
    drift = np.log(0.01) / n
    shocks = rng.normal(0.0, 0.04, n)
    closes = 100.0 * np.exp(np.cumsum(np.concatenate([[0.0], drift + shocks[:-1]])))
    return _frame(closes)


@pytest.fixture
def gapping_stock() -> pd.DataFrame:
    """Abertura sempre 2% acima do fechamento anterior. Existe para provar que o
    simulador executa em t+1 de verdade: uma regra sem lookahead TEM de sofrer o gap."""
    rng = np.random.default_rng(11)
    n = 300
    closes = 100.0 * np.exp(np.cumsum(rng.normal(0.0002, 0.02, n)))
    opens = np.concatenate([[100.0], closes[:-1] * 1.02])
    return _frame(closes, opens)
