"""Camada de execução: regras, custos e o simulador dia a dia."""

from constdollar.engine.backtest import StockResult, simulate_portfolio, simulate_stock
from constdollar.engine.costs import execution_price, is_tradeable, trade_cost
from constdollar.engine.rules import ACCUMULATORS, RULE_LABELS, RULES, RuleState

__all__ = [
    "ACCUMULATORS",
    "RULES",
    "RULE_LABELS",
    "RuleState",
    "StockResult",
    "execution_price",
    "is_tradeable",
    "simulate_portfolio",
    "simulate_stock",
    "trade_cost",
]
