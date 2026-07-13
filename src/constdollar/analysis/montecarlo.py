"""O risco que o backtest histórico NÃO consegue mostrar: a falência.

O universo point-in-time de 2005 tem um problema afortunado — nenhuma das 20
maiores empresas americanas foi a zero. AIG chegou a −99% e sobreviveu por um
resgate de US$ 182 bilhões do Tesouro americano. Citigroup sobreviveu ao TARP.
Um backtest de 20 anos, portanto, testa a regra num mundo onde o governo impediu
os dois zeros que ela teria enfrentado.

Isso não é robustez. É sorte, e sorte de um tipo particularmente caro: a forma
fechada diz que sustentar K dólares constantes enquanto o preço cai de P₀ a
P_min consome **K · ln(P₀/P_min)** de caixa — que diverge quando P_min → 0. Uma
falência não é uma perda grande. É uma perda **sem teto**.

O Monte Carlo existe para pôr número nisso. Cada caminho é um GBM calibrado no
universo real, mais um hazard de falência. Quando o hazard dispara, a ação NÃO
salta para zero — ela entra em espiral da morte: ~1 ano de deriva fortemente
negativa e vol alta até o delisting. Essa escolha é deliberada e desfavorável à
estratégia, porque é a realista: um salto instantâneo para zero seria *generoso*,
já que negaria à regra a chance de despejar caixa na queda o caminho inteiro.
É exatamente o que ela faria.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

TRADING_DAYS = 252
DISTRESS_DAYS = 252
DISTRESS_TERMINAL_PRICE_RATIO = 0.02  # a ação termina a ~2% do valor pré-crise


@dataclass(frozen=True)
class MonteCarloResult:
    n_paths: int
    years: float
    annual_hazard: float

    constant_dollar_final: np.ndarray
    buy_hold_final: np.ndarray
    committed: float

    ruin_rate: float          # fração de caminhos em que o caixa acabou
    bankruptcy_rate: float    # fração de caminhos com falência
    win_rate: float           # fração em que a regra bateu o buy & hold

    @property
    def cd_mean(self) -> float:
        return float(self.constant_dollar_final.mean())

    @property
    def bh_mean(self) -> float:
        return float(self.buy_hold_final.mean())

    @property
    def cd_median(self) -> float:
        return float(np.median(self.constant_dollar_final))

    @property
    def bh_median(self) -> float:
        return float(np.median(self.buy_hold_final))

    @property
    def cd_p05(self) -> float:
        return float(np.percentile(self.constant_dollar_final, 5))

    @property
    def bh_p05(self) -> float:
        return float(np.percentile(self.buy_hold_final, 5))

    @property
    def cd_worst(self) -> float:
        return float(self.constant_dollar_final.min())

    @property
    def bh_worst(self) -> float:
        return float(self.buy_hold_final.min())

    @property
    def cd_skew(self) -> float:
        x = self.constant_dollar_final
        return float(((x - x.mean()) ** 3).mean() / x.std() ** 3) if x.std() > 0 else 0.0

    @property
    def bh_skew(self) -> float:
        x = self.buy_hold_final
        return float(((x - x.mean()) ** 3).mean() / x.std() ** 3) if x.std() > 0 else 0.0


def _simulate_paths(
    n_paths: int,
    n_days: int,
    mu: float,
    sigma: float,
    annual_hazard: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Gera caminhos de preço GBM com espiral da morte por falência.

    Devolve (preços [n_paths, n_days+1], flag_de_falência [n_paths]).
    """
    dt = 1.0 / TRADING_DAYS
    drift = (mu - 0.5 * sigma**2) * dt
    diffusion = sigma * np.sqrt(dt)

    shocks = rng.standard_normal((n_paths, n_days))
    log_paths = drift + diffusion * shocks

    # Quando (e se) cada caminho quebra. Hazard constante -> tempo exponencial.
    daily_hazard = 1.0 - (1.0 - annual_hazard) ** dt
    default_day = np.full(n_paths, n_days + 1, dtype=int)
    survives = rng.random((n_paths, n_days)) > daily_hazard
    first_default = np.argmin(survives, axis=1)
    has_default = ~survives.all(axis=1)
    default_day[has_default] = first_default[has_default]

    # Espiral da morte: a partir do default, ~1 ano de deriva brutal até o delisting.
    distress_drift = np.log(DISTRESS_TERMINAL_PRICE_RATIO) / DISTRESS_DAYS
    distress_vol = 1.0 * np.sqrt(dt)

    for path in np.where(has_default)[0]:
        start = default_day[path]
        stop = min(start + DISTRESS_DAYS, n_days)
        length = stop - start
        if length <= 0:
            continue
        log_paths[path, start:stop] = distress_drift + distress_vol * rng.standard_normal(length)
        # Delistada: preço congela no chão (a posição vira pó e para de negociar).
        if stop < n_days:
            log_paths[path, stop:] = 0.0

    prices = np.ones((n_paths, n_days + 1))
    prices[:, 1:] = np.exp(np.cumsum(log_paths, axis=1))

    # Após o delisting o preço é escrito a zero — a posição não vale nada.
    delisted = np.zeros((n_paths, n_days + 1), dtype=bool)
    for path in np.where(has_default)[0]:
        stop = min(default_day[path] + DISTRESS_DAYS, n_days)
        delisted[path, stop + 1 :] = True
    prices[delisted] = 0.0

    return prices, has_default


def run_montecarlo(
    n_paths: int,
    years: float,
    mu: float,
    sigma: float,
    annual_hazard: float,
    anchor: float,
    cash_multiple: float,
    seed: int = 42,
    risk_free: float = 0.02,
) -> MonteCarloResult:
    """Roda a regra a dólar constante e o buy & hold sobre os mesmos caminhos.

    Mesmo capital comprometido nos dois (âncora + caixa). O buy & hold também
    recebe juro no caixa — a comparação não é armada.
    """
    rng = np.random.default_rng(seed)
    n_days = int(years * TRADING_DAYS)
    committed = anchor * (1.0 + cash_multiple)

    prices, bankrupt = _simulate_paths(n_paths, n_days, mu, sigma, annual_hazard, rng)

    daily_rf = risk_free / TRADING_DAYS

    shares = np.full(n_paths, anchor / prices[:, 0])
    cash = np.full(n_paths, anchor * cash_multiple)
    ruined = np.zeros(n_paths, dtype=bool)

    for t in range(1, n_days + 1):
        cash *= 1.0 + daily_rf

        price = prices[:, t]
        alive = price > 0.0

        equity = shares * price
        desired = np.where(alive, anchor - equity, 0.0)

        # Comprar exige caixa; a falta dele é a ruína do sleeve.
        wants_to_buy = desired > 0.0
        short_of_cash = wants_to_buy & (desired > cash)
        ruined |= short_of_cash
        desired = np.where(short_of_cash, np.maximum(cash, 0.0), desired)

        # Numa ação delistada não há mais o que negociar.
        traded = np.where(alive & (price > 0), desired, 0.0)
        shares += np.where(price > 0, traded / np.where(price > 0, price, 1.0), 0.0)
        cash -= traded

        # A posição de uma empresa quebrada vale zero — e fica zerada.
        shares = np.where(alive, shares, 0.0)

    cd_final = shares * prices[:, -1] + cash

    # Buy & hold: mesma âncora, mesmo caixa, zero ordens depois do dia 1.
    bh_shares = anchor / prices[:, 0]
    bh_cash = anchor * cash_multiple * (1.0 + daily_rf) ** n_days
    bh_final = bh_shares * prices[:, -1] + bh_cash

    return MonteCarloResult(
        n_paths=n_paths,
        years=years,
        annual_hazard=annual_hazard,
        constant_dollar_final=cd_final,
        buy_hold_final=bh_final,
        committed=committed,
        ruin_rate=float(ruined.mean()),
        bankruptcy_rate=float(bankrupt.mean()),
        win_rate=float((cd_final > bh_final).mean()),
    )


def hazard_sweep(
    hazards: list[float],
    n_paths: int,
    years: float,
    mu: float,
    sigma: float,
    anchor: float,
    cash_multiple: float,
    seed: int = 42,
    risk_free: float = 0.02,
) -> list[MonteCarloResult]:
    """Varre o hazard de falência de 0% a alguns por cento ao ano.

    O ponto: a 0% de hazard (o mundo que o backtest histórico viu, graças ao
    Tesouro americano) a regra parece razoável. A pergunta é quão rápido ela
    apodrece quando as empresas podem, de fato, morrer.
    """
    return [
        run_montecarlo(
            n_paths, years, mu, sigma, h, anchor, cash_multiple, seed + i, risk_free
        )
        for i, h in enumerate(hazards)
    ]
