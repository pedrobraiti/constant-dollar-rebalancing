"""Análises: sensibilidade, viés de sobrevivência e o risco de cauda via Monte Carlo."""

from constdollar.analysis.montecarlo import (
    MonteCarloResult,
    hazard_sweep,
    run_montecarlo,
)
from constdollar.analysis.sensitivity import (
    band_sweep,
    cash_sweep,
    commission_sweep,
    cost_sweep,
    tax_drag,
)
from constdollar.analysis.survivorship import survivorship_gap, winner_concentration

__all__ = [
    "MonteCarloResult",
    "band_sweep",
    "cash_sweep",
    "commission_sweep",
    "cost_sweep",
    "hazard_sweep",
    "run_montecarlo",
    "survivorship_gap",
    "tax_drag",
    "winner_concentration",
]
