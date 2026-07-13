"""Camada de dados: universos e carregamento com cache."""

from constdollar.data.loader import load_panel, load_prices, load_risk_free
from constdollar.data.universe import (
    BOUNDARY_2006,
    HINDSIGHT_TODAY,
    PIT_2006,
    UNIVERSES,
    Universe,
)

__all__ = [
    "BOUNDARY_2006",
    "HINDSIGHT_TODAY",
    "PIT_2006",
    "UNIVERSES",
    "Universe",
    "load_panel",
    "load_prices",
    "load_risk_free",
]
