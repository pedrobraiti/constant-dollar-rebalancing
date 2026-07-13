"""Configuração tipada, carregada de `config.yaml`.

As chaves do YAML são em português (é a língua de trabalho do projeto); os
atributos Python são em inglês (é a língua do código e do README público).
`load_config()` é o único ponto de tradução entre os dois — se uma chave mudar
de nome, ela muda aqui e em lugar nenhum mais.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config.yaml"


@dataclass(frozen=True)
class Period:
    start: str
    end: str


@dataclass(frozen=True)
class Portfolio:
    anchor_per_stock: float
    cash_multiple: float

    @property
    def cash_per_stock(self) -> float:
        return self.anchor_per_stock * self.cash_multiple

    @property
    def committed_per_stock(self) -> float:
        """Capital total imobilizado por ação: a âncora mais o caixa que a sustenta."""
        return self.anchor_per_stock + self.cash_per_stock


@dataclass(frozen=True)
class Costs:
    half_spread_bps: float
    slippage_bps: float
    commission_per_order: float
    min_order_usd: float

    @property
    def round_trip_bps(self) -> float:
        return 2.0 * (self.half_spread_bps + self.slippage_bps)


@dataclass(frozen=True)
class Taxes:
    short_term_rate: float
    long_term_rate: float


@dataclass(frozen=True)
class Strategies:
    band_pct: float
    constant_mix_weight: float


@dataclass(frozen=True)
class MonteCarlo:
    n_simulations: int
    annual_bankruptcy_hazard: float
    seed: int


@dataclass(frozen=True)
class Data:
    risk_free_ticker: str
    market_ticker: str
    cache_dir: str


@dataclass(frozen=True)
class Config:
    period: Period
    portfolio: Portfolio
    costs: Costs
    taxes: Taxes
    strategies: Strategies
    montecarlo: MonteCarlo
    data: Data


def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> Config:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

    return Config(
        period=Period(start=raw["periodo"]["inicio"], end=raw["periodo"]["fim"]),
        portfolio=Portfolio(
            anchor_per_stock=float(raw["carteira"]["ancora_por_acao"]),
            cash_multiple=float(raw["carteira"]["multiplo_caixa"]),
        ),
        costs=Costs(
            half_spread_bps=float(raw["custos"]["meio_spread_bps"]),
            slippage_bps=float(raw["custos"]["slippage_bps"]),
            commission_per_order=float(raw["custos"]["corretagem_por_ordem"]),
            min_order_usd=float(raw["custos"]["ordem_minima_usd"]),
        ),
        taxes=Taxes(
            short_term_rate=float(raw["impostos"]["aliquota_curto_prazo"]),
            long_term_rate=float(raw["impostos"]["aliquota_longo_prazo"]),
        ),
        strategies=Strategies(
            band_pct=float(raw["estrategias"]["banda_pct"]),
            constant_mix_weight=float(raw["estrategias"]["peso_constant_mix"]),
        ),
        montecarlo=MonteCarlo(
            n_simulations=int(raw["montecarlo"]["n_simulacoes"]),
            annual_bankruptcy_hazard=float(raw["montecarlo"]["hazard_falencia_anual"]),
            seed=int(raw["montecarlo"]["semente"]),
        ),
        data=Data(
            risk_free_ticker=raw["dados"]["ticker_risk_free"],
            market_ticker=raw["dados"]["ticker_mercado"],
            cache_dir=raw["dados"]["diretorio_cache"],
        ),
    )
