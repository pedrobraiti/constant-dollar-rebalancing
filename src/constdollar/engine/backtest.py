"""O simulador. Uma ação, um sleeve (âncora + caixa), um dia de cada vez.

Regras de ouro, aplicadas sem exceção:

- **Sem lookahead.** O sinal lê o fechamento de `t`. A ordem executa na
  ABERTURA de `t+1`. O gap overnight é do simulador, não do simulado — e é por
  isso que a posição nunca fica em exatos US$ 100: ela fica em US$ 100 mais o
  gap. Essa imprecisão é real e aparece medida no teste da forma fechada.

- **Caixa é finito.** O sleeve nasce com âncora + caixa e nada mais entra. Se o
  caixa acaba no meio de uma queda, a compra é truncada ao que sobrou e o dia é
  marcado como ruína. Uma estratégia que precisa de crédito infinito para
  funcionar precisa dizer isso em voz alta.

- **Custos em toda ordem**, e ordens de poeira não são enviadas.

- **Lotes FIFO** para o imposto: vender o lote mais antigo primeiro é o default
  fiscal americano e é o mais favorável à estratégia (ganho de longo prazo, não
  de curto). O imposto é calculado sempre, mas só cobrado se `apply_tax=True` —
  o resultado-base é PRÉ-imposto, que é o cenário generoso.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from constdollar.config import Config
from constdollar.engine.costs import is_tradeable, trade_cost
from constdollar.engine.rules import RULES, RuleState

LONG_TERM_DAYS = 365


@dataclass
class Lot:
    """Um lote de compra: quantas ações, a que preço, em que dia."""

    shares: float
    price: float
    day: int


@dataclass
class StockResult:
    """O que sobrou de simular uma ação, do primeiro pregão ao último."""

    ticker: str
    curve: pd.DataFrame          # equity, cash, sleeve, position_value por dia
    n_orders: int
    turnover_usd: float
    total_costs: float
    realized_gains_short: float
    realized_gains_long: float
    taxes_paid: float
    peak_cash_deficit: float     # o caixa mais fundo que a regra exigiu
    ruin_days: int               # dias em que uma compra desejada foi truncada
    first_ruin_date: pd.Timestamp | None
    invested_usd: float          # total de dólares que ENTRARAM na ação
    metadata: dict = field(default_factory=dict)

    @property
    def final_sleeve(self) -> float:
        return float(self.curve["sleeve"].iloc[-1])

    @property
    def ruined(self) -> bool:
        return self.ruin_days > 0


def _classify_and_pop(lots: deque[Lot], shares_to_sell: float, sell_day: int) -> tuple[float, float, float]:
    """Consome `shares_to_sell` dos lotes mais antigos (FIFO).

    Devolve (base_de_custo, ganho_curto_prazo_por_dolar_de_preço, ganho_longo_...)
    — na prática, devolve (custo_total, shares_curto, shares_longo) para o
    chamador aplicar o preço de venda.
    """
    cost_basis = 0.0
    shares_short = 0.0
    shares_long = 0.0
    remaining = shares_to_sell

    while remaining > 1e-12 and lots:
        lot = lots[0]
        take = min(lot.shares, remaining)
        cost_basis += take * lot.price

        held_days = sell_day - lot.day
        if held_days >= LONG_TERM_DAYS:
            shares_long += take
        else:
            shares_short += take

        lot.shares -= take
        remaining -= take
        if lot.shares <= 1e-12:
            lots.popleft()

    return cost_basis, shares_short, shares_long


def simulate_stock(
    ticker: str,
    prices: pd.DataFrame,
    rule_name: str,
    config: Config,
    risk_free: pd.Series | None = None,
    apply_tax: bool = False,
    band_pct: float | None = None,
    cash_multiple: float | None = None,
) -> StockResult:
    """Simula um sleeve (uma ação + seu caixa) sob uma regra, do início ao fim."""
    rule = RULES[rule_name]
    anchor = config.portfolio.anchor_per_stock
    band = config.strategies.band_pct if band_pct is None else band_pct
    multiple = config.portfolio.cash_multiple if cash_multiple is None else cash_multiple
    band_usd = band / 100.0 * anchor

    opens = prices["open"].to_numpy(dtype=float)
    closes = prices["close"].to_numpy(dtype=float)
    dates = prices.index
    n = len(closes)

    rf = (
        risk_free.reindex(dates).ffill().fillna(0.0).to_numpy(dtype=float)
        if risk_free is not None
        else np.zeros(n)
    )

    # Dia 0: a posição inicial entra na ABERTURA do primeiro pregão.
    entry_price = opens[0]
    shares = anchor / entry_price
    entry_cost = trade_cost(anchor, config.costs)
    cash = anchor * multiple - entry_cost

    lots: deque[Lot] = deque([Lot(shares=shares, price=entry_price, day=0)])

    equity_series = np.zeros(n)
    cash_series = np.zeros(n)

    n_orders = 0
    turnover = 0.0
    total_costs = entry_cost
    gains_short = 0.0
    gains_long = 0.0
    taxes_paid = 0.0
    peak_deficit = 0.0
    ruin_days = 0
    first_ruin: pd.Timestamp | None = None
    invested = anchor

    # Imposto é apurado por ano-calendário e pago no primeiro pregão do ano seguinte.
    pending_short = 0.0
    pending_long = 0.0
    current_year = dates[0].year

    equity_series[0] = shares * closes[0]
    cash_series[0] = cash

    for t in range(1, n):
        # --- 1. Caixa rende (ou custa, se estiver negativo) ---
        cash *= 1.0 + rf[t]

        # --- 2. Virada de ano: paga o imposto apurado ---
        if apply_tax and dates[t].year != current_year:
            due = (
                pending_short * config.taxes.short_term_rate
                + pending_long * config.taxes.long_term_rate
            )
            due = max(0.0, due)
            cash -= due
            taxes_paid += due
            pending_short = 0.0
            pending_long = 0.0
            current_year = dates[t].year

        # --- 3. Sinal: lido no fechamento de t-1. Nada de t entra aqui. ---
        state = RuleState(
            equity=shares * closes[t - 1],
            cash=cash,
            close=closes[t - 1],
            prev_close=closes[t - 2] if t >= 2 else closes[t - 1],
            anchor=anchor,
        )
        if rule_name == "constant_mix":
            desired = rule(state, config.strategies.constant_mix_weight)
        else:
            desired = rule(state)

        # --- 4. Filtros: banda de tolerância e ordem mínima ---
        if abs(desired) < band_usd or not is_tradeable(desired, config.costs):
            desired = 0.0

        # --- 5. Restrição de caixa: não se compra com dinheiro que não existe ---
        if desired > 0.0:
            affordable = max(0.0, cash)
            if desired > affordable:
                if affordable < config.costs.min_order_usd:
                    # Caixa acabou: a compra desejada não acontece. Ruína do sleeve.
                    peak_deficit = max(peak_deficit, desired - affordable)
                    ruin_days += 1
                    if first_ruin is None:
                        first_ruin = dates[t]
                    desired = 0.0
                else:
                    peak_deficit = max(peak_deficit, desired - affordable)
                    ruin_days += 1
                    if first_ruin is None:
                        first_ruin = dates[t]
                    # Compra truncada ao que sobrou (guardando espaço p/ o custo).
                    desired = affordable / (1.0 + config.costs.round_trip_bps * 1e-4) - 1e-9

        # --- 6. Execução na ABERTURA de t ---
        if desired != 0.0:
            fill = opens[t]
            traded_shares = desired / fill
            cost = trade_cost(desired, config.costs)

            if desired > 0.0:
                lots.append(Lot(shares=traded_shares, price=fill, day=t))
                invested += desired
            else:
                sell_shares = min(-traded_shares, shares)
                basis, sh_short, sh_long = _classify_and_pop(lots, sell_shares, t)
                proceeds = sell_shares * fill
                gain = proceeds - basis
                if sell_shares > 1e-12:
                    gains_short += gain * (sh_short / sell_shares)
                    gains_long += gain * (sh_long / sell_shares)
                    pending_short += gain * (sh_short / sell_shares)
                    pending_long += gain * (sh_long / sell_shares)
                traded_shares = -sell_shares
                desired = traded_shares * fill

            shares += traded_shares
            cash -= desired + cost
            total_costs += cost
            turnover += abs(desired)
            n_orders += 1

        equity_series[t] = shares * closes[t]
        cash_series[t] = cash

    curve = pd.DataFrame(
        {
            "equity": equity_series,
            "cash": cash_series,
            "sleeve": equity_series + cash_series,
        },
        index=dates,
    )

    return StockResult(
        ticker=ticker,
        curve=curve,
        n_orders=n_orders,
        turnover_usd=turnover,
        total_costs=total_costs,
        realized_gains_short=gains_short,
        realized_gains_long=gains_long,
        taxes_paid=taxes_paid,
        peak_cash_deficit=peak_deficit,
        ruin_days=ruin_days,
        first_ruin_date=first_ruin,
        invested_usd=invested,
        metadata={
            "rule": rule_name,
            "start": dates[0],
            "end": dates[-1],
            "years": (dates[-1] - dates[0]).days / 365.25,
            "gross_return": float(closes[-1] / closes[0]),
            "committed": anchor * (1.0 + multiple),
        },
    )


def simulate_portfolio(
    panel: dict[str, pd.DataFrame],
    rule_name: str,
    config: Config,
    risk_free: pd.Series | None = None,
    apply_tax: bool = False,
    band_pct: float | None = None,
    cash_multiple: float | None = None,
) -> tuple[pd.DataFrame, dict[str, StockResult]]:
    """Roda a regra em cada ação e soma os sleeves numa curva de carteira.

    A carteira é a soma direta dos sleeves: cada ação tem seu próprio caixa e não
    empresta para a vizinha. É a leitura fiel da estratégia descrita ("US$ 100 em
    cada ação") e evita que o caixa liberado por um vencedor mascare a ruína de
    um perdedor — o cruzamento de subsídios entre nomes é justamente o que
    esconderia o risco.
    """
    results: dict[str, StockResult] = {}
    for ticker, prices in panel.items():
        results[ticker] = simulate_stock(
            ticker, prices, rule_name, config, risk_free, apply_tax, band_pct, cash_multiple
        )

    all_dates = sorted({d for r in results.values() for d in r.curve.index})
    index = pd.DatetimeIndex(all_dates)

    multiple = config.portfolio.cash_multiple if cash_multiple is None else cash_multiple
    committed_each = config.portfolio.anchor_per_stock * (1.0 + multiple)

    # Antes de a ação existir (IPO tardio), o capital dela rende T-bill — exatamente
    # como no benchmark. Deixá-lo parado a zero aqui e rendendo lá seria uma
    # trapaça silenciosa no denominador, e do tipo que ninguém audita.
    if risk_free is not None:
        rf = risk_free.reindex(index).ffill().fillna(0.0)
        cash_growth = (1.0 + rf).cumprod()
    else:
        cash_growth = pd.Series(1.0, index=index)

    sleeve = pd.DataFrame(index=index)
    equity = pd.DataFrame(index=index)
    for ticker, result in results.items():
        s = result.curve["sleeve"].reindex(index)
        e = result.curve["equity"].reindex(index).fillna(0.0)

        first_day = result.curve.index[0]
        before = index < first_day
        if before.any():
            s[before] = committed_each * (cash_growth[before] / cash_growth.iloc[0])

        sleeve[ticker] = s.ffill()
        equity[ticker] = e.ffill()

    portfolio = pd.DataFrame(
        {
            "sleeve": sleeve.sum(axis=1),
            "equity": equity.sum(axis=1),
        },
        index=index,
    )
    portfolio["cash"] = portfolio["sleeve"] - portfolio["equity"]
    portfolio["exposure"] = portfolio["equity"] / portfolio["sleeve"]

    return portfolio, results
