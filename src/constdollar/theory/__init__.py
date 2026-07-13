"""A teoria: a forma fechada do rebalanceamento a dólar constante e sua fronteira."""

from constdollar.theory.decomposition import (
    Decomposition,
    breakeven_vol_curve,
    decompose,
    decompose_panel,
    identity_check,
    overnight_gap_stats,
    required_cash_for_drawdown,
)

__all__ = [
    "Decomposition",
    "breakeven_vol_curve",
    "decompose",
    "decompose_panel",
    "identity_check",
    "overnight_gap_stats",
    "required_cash_for_drawdown",
]
