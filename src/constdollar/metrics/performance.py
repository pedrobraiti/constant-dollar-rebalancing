"""A ficha de desempenho — e a briga sobre qual é o denominador certo.

Aqui mora a decisão metodológica mais importante do estudo. A regra a dólar
constante mantém US$ 100 na ação e uma pilha de caixa ao lado, ociosa, esperando
a queda. Comparar o retorno dela "sobre os US$ 100" com o buy & hold "sobre os
US$ 100" seria fraude contábil: o caixa parado é capital comprometido, não pode
ser usado em outro lugar, e é a razão pela qual a estratégia consegue comprar na
queda. **Todo retorno aqui é calculado sobre o capital TOTAL comprometido**
(âncora + caixa), para todas as estratégias, inclusive o buy & hold — que, sendo
justo, também fica com o caixa sobrando rendendo T-bill.

O buy & hold, portanto, não é um espantalho: ele recebe o mesmo capital, o mesmo
caixa, o mesmo juro de caixa. A única diferença entre as curvas é a regra.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

TRADING_DAYS = 252


@dataclass(frozen=True)
class Performance:
    label: str
    committed_capital: float
    final_value: float
    total_return: float
    cagr: float
    volatility: float
    sharpe: float
    sortino: float
    max_drawdown: float
    calmar: float
    avg_equity_exposure: float
    years: float

    def as_row(self) -> dict:
        return asdict(self)


def _drawdown(series: pd.Series) -> pd.Series:
    return series / series.cummax() - 1.0


def evaluate(
    curve: pd.Series,
    label: str,
    committed_capital: float,
    risk_free: pd.Series | None = None,
    exposure: pd.Series | None = None,
) -> Performance:
    """Ficha completa de uma curva de patrimônio."""
    curve = curve.dropna()
    years = (curve.index[-1] - curve.index[0]).days / 365.25
    returns = curve.pct_change().dropna()

    final = float(curve.iloc[-1])
    total_return = final / committed_capital - 1.0
    cagr = (final / committed_capital) ** (1.0 / years) - 1.0 if years > 0 and final > 0 else -1.0

    vol = float(returns.std() * np.sqrt(TRADING_DAYS))

    if risk_free is not None:
        rf = risk_free.reindex(returns.index).ffill().fillna(0.0)
        excess = returns - rf
    else:
        excess = returns

    sharpe = (
        float(excess.mean() / excess.std() * np.sqrt(TRADING_DAYS))
        if excess.std() > 0
        else 0.0
    )

    downside = excess[excess < 0]
    sortino = (
        float(excess.mean() / downside.std() * np.sqrt(TRADING_DAYS))
        if len(downside) > 1 and downside.std() > 0
        else 0.0
    )

    max_dd = float(_drawdown(curve).min())
    calmar = cagr / abs(max_dd) if max_dd < 0 else 0.0

    avg_exposure = float(exposure.mean()) if exposure is not None else 1.0

    return Performance(
        label=label,
        committed_capital=committed_capital,
        final_value=final,
        total_return=total_return,
        cagr=cagr,
        volatility=vol,
        sharpe=sharpe,
        sortino=sortino,
        max_drawdown=max_dd,
        calmar=calmar,
        avg_equity_exposure=avg_exposure,
        years=years,
    )


def matched_exposure_benchmark(
    panel: dict[str, pd.DataFrame],
    target_exposure: float,
    committed_per_stock: float,
    risk_free: pd.Series,
) -> pd.Series:
    """O benchmark que torna a comparação honesta.

    A regra a dólar constante fica, em média, com uma fração `target_exposure` do
    capital em ações e o resto em caixa. Compará-la ao buy & hold 100% comprado
    mistura duas perguntas: "a regra é boa?" e "menos exposição é melhor?".

    Este benchmark separa as duas. É uma carteira ESTÁTICA — compra
    `target_exposure` do capital em ações no primeiro dia, deixa o resto em
    T-bill, e nunca mais negocia. Mesma exposição média, zero esperteza.

    Se a estratégia não bate isto, ela não está entregando nada que uma alocação
    preguiçosa de uma linha não entregasse — e todo o turnover foi teatro.
    """
    all_dates = sorted({d for f in panel.values() for d in f.index})
    index = pd.DatetimeIndex(all_dates)

    rf = risk_free.reindex(index).ffill().fillna(0.0)
    cash_growth = (1.0 + rf).cumprod()

    total = pd.Series(0.0, index=index)

    for prices in panel.values():
        closes = prices["close"].reindex(index).ffill()
        first_day = prices.index[0]

        before = index < first_day
        after = index >= first_day

        # Antes de a ação existir (IPO tardio), o capital do nome fica em caixa,
        # rendendo T-bill. Não some e não fica parado — as duas alternativas
        # seriam formas silenciosas de trapacear no denominador.
        capital_at_entry = committed_per_stock * float(
            cash_growth[after].iloc[0] / cash_growth.iloc[0]
        )

        leg = pd.Series(0.0, index=index)
        leg[before] = committed_per_stock * (cash_growth[before] / cash_growth.iloc[0])

        entry_price = float(closes[after].iloc[0])
        equity_capital = capital_at_entry * target_exposure
        cash_capital = capital_at_entry * (1.0 - target_exposure)

        stock_leg = equity_capital * (closes[after] / entry_price)
        cash_leg = cash_capital * (cash_growth[after] / cash_growth[after].iloc[0])
        leg[after] = stock_leg + cash_leg

        total += leg

    total.name = f"static_{target_exposure:.0%}_equity"
    return total


def buy_hold_with_cash(
    panel: dict[str, pd.DataFrame],
    anchor: float,
    cash_multiple: float,
    risk_free: pd.Series,
) -> pd.Series:
    """Buy & hold recebendo exatamente o mesmo capital e o mesmo caixa da regra.

    US$ 100 em ação no primeiro dia + US$ 200 de caixa rendendo T-bill, por nome.
    Nenhuma outra ordem, nunca. Isola o efeito da REGRA mantendo a estrutura de
    capital fixa — mas não é o que um investidor de verdade faria, porque deixa
    2/3 do dinheiro parado. Para isso existe `full_investment_benchmark`.
    """
    return matched_exposure_benchmark(
        panel,
        target_exposure=1.0 / (1.0 + cash_multiple),
        committed_per_stock=anchor * (1.0 + cash_multiple),
        risk_free=risk_free,
    )


def full_investment_benchmark(
    panel: dict[str, pd.DataFrame],
    committed_per_stock: float,
    risk_free: pd.Series,
) -> pd.Series:
    """A alternativa que o investidor de verdade tem: comprar as ações com TODO o dinheiro.

    Este é o benchmark que decide a questão. As regras acumuladoras (`dip_only`,
    `daily_drop`) parecem espetaculares contra um buy & hold que ficou com 2/3 em
    caixa — mas elas só ganham porque despejam esse caixa em ações ao longo do
    tempo. Não é esperteza: é exposição.

    Contra ESTE benchmark — mesmos US$ 300 por nome, 100% em ação desde o dia 1,
    zero ordens depois — a pergunta passa a ser a certa: a regra entrega algo que
    simplesmente comprar as ações com todo o capital não entregaria?
    """
    return matched_exposure_benchmark(
        panel,
        target_exposure=1.0,
        committed_per_stock=committed_per_stock,
        risk_free=risk_free,
    )
