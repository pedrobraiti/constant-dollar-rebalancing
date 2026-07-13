"""A forma fechada — o motivo pelo qual este estudo não é só um backtest.

Manter K dólares constantes numa ação significa carregar n(t) = K / P(t) ações.
O P&L acumulado é então

    dV = n dP = K · (dP/P)

e, pelo lema de Itô, dP/P = d(ln P) + ½σ² dt. Integrando:

    ┌────────────────────────────────────────────────┐
    │  Lucro = K · [ ln(P_T / P_0)  +  ½ · RV ]      │
    └────────────────────────────────────────────────┘

com RV = variância realizada acumulada = Σ (log-retornos)². Ou seja, o
rebalanceador a dólar constante recebe o **log-retorno** da ação mais **metade da
variância realizada**. Nada mais, nada menos.

Três consequências, todas testáveis e todas testadas aqui:

1. **O bônus de rebalanceamento é real.** O termo +½·RV é a "colheita de
   volatilidade" — o mesmo termo que replica um variance swap (Neuberger 1994;
   Demeterfi-Derman-Kamal-Zou 1999) e que está por trás da construção do VIX.
   Quem diz que rebalancear não gera nada está errado: gera exatamente ½·RV.

2. **Mas ele só devolve o que a volatilidade tirou.** Sob GBM com drift μ,
   E[ln(P_T/P_0)] = (μ − ½σ²)T, então o lucro esperado é K·μ·T. Isso é **juro
   simples** sobre uma base FIXA. O buy & hold ganha K·(e^{μT} − 1) — juro
   COMPOSTO. Em 20 anos, linear contra exponencial não é uma disputa.

3. **Existe uma fronteira exata** onde a regra vence o buy & hold. Comparando
   K·(ln R + ½RV) com K·(R − 1), a regra vence se e somente se

       RV  >  2 · (R − 1 − ln R)

   O lado direito é o "gap de composição" (sempre ≥ 0, zero só em R = 1). Em vol
   anualizada e T anos: σ > sqrt( 2(R − 1 − ln R) / T ). Numa ação parada (R = 1)
   qualquer volatilidade basta. Numa que fez 10x, seriam necessários ~81% de vol
   ao ano por 20 anos. Numa NVDA (686x), ~814% — que não existe.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Decomposition:
    """A anatomia do P&L de um sleeve a dólar constante, por ação."""

    ticker: str
    gross_return: float          # R = P_T / P_0
    log_return: float            # ln R
    realized_variance: float     # RV = Σ r²  (acumulada, não anualizada)
    arithmetic_sum: float        # Σ (P_t/P_{t-1} − 1) — a soma dos retornos SIMPLES
    annualized_vol: float
    years: float

    anchor: float

    @property
    def log_term(self) -> float:
        """A parcela do lucro que vem da direção do preço."""
        return self.anchor * self.log_return

    @property
    def variance_term(self) -> float:
        """A colheita de volatilidade: +½·RV. Sempre positiva."""
        return self.anchor * 0.5 * self.realized_variance

    @property
    def exact_pnl(self) -> float:
        """A identidade EXATA, em tempo discreto.

        Rebalanceando a K dólares todo fechamento, carrega-se K/P_{t-1} ações no
        dia t, então o ganho do dia é (K/P_{t-1})·(P_t − P_{t-1}) = K·r_t, com r_t
        o retorno SIMPLES. Somando:

            P&L = K · Σ (P_t/P_{t-1} − 1)

        Sem aproximação, sem Itô, sem limite contínuo. A regra ganha a **soma
        aritmética** dos retornos. O buy & hold ganha o **produto geométrico**.
        A distância entre soma e produto — a desigualdade das médias — é o estudo
        inteiro em uma linha.
        """
        return self.anchor * self.arithmetic_sum

    @property
    def predicted_pnl(self) -> float:
        """A leitura contínua: ln R + ½·RV.

        É a expansão de Taylor de segunda ordem de `exact_pnl` (pois
        Σ(e^{r}−1) = Σr + ½Σr² + O(r³) = ln R + ½·RV + O(r³)). Vale menos como
        cálculo — para isso existe `exact_pnl` — e mais como *significado*: diz
        que o lucro é o log-retorno mais metade da variância realizada, que é a
        mesma decomposição de um variance swap.
        """
        return self.log_term + self.variance_term

    @property
    def buy_hold_pnl(self) -> float:
        return self.anchor * (self.gross_return - 1.0)

    @property
    def compounding_gap(self) -> float:
        """R − 1 − ln R: quanto o log deixa na mesa. Zero só numa ação parada."""
        return self.gross_return - 1.0 - self.log_return

    @property
    def breakeven_vol(self) -> float:
        """A vol anualizada que a ação precisaria ter para a regra empatar com o B&H."""
        if self.years <= 0:
            return np.inf
        return float(np.sqrt(2.0 * self.compounding_gap / self.years))

    @property
    def rule_wins(self) -> bool:
        """A regra bate o buy & hold nesta ação? Comparação exata, sem aproximação.

        (A condição RV > 2·(R − 1 − ln R) é a versão aproximada da mesma coisa, e
        é ela que desenha a fronteira do gráfico — mas o veredito por ação usa a
        identidade exata.)
        """
        return self.exact_pnl > self.buy_hold_pnl


def decompose(ticker: str, closes: pd.Series, anchor: float) -> Decomposition:
    """Extrai R, ln R, RV e a soma dos retornos simples de uma série de fechamentos."""
    closes = closes.dropna()
    simple_returns = (closes / closes.shift(1) - 1.0).dropna()
    log_returns = np.log(closes / closes.shift(1)).dropna()

    gross = float(closes.iloc[-1] / closes.iloc[0])
    years = (closes.index[-1] - closes.index[0]).days / 365.25
    realized_variance = float((log_returns**2).sum())
    vol = float(log_returns.std() * np.sqrt(252)) if len(log_returns) > 1 else 0.0

    return Decomposition(
        ticker=ticker,
        gross_return=gross,
        log_return=float(np.log(gross)),
        realized_variance=realized_variance,
        arithmetic_sum=float(simple_returns.sum()),
        annualized_vol=vol,
        years=years,
        anchor=anchor,
    )


def decompose_panel(panel: dict[str, pd.DataFrame], anchor: float) -> list[Decomposition]:
    return [decompose(t, f["close"], anchor) for t, f in panel.items()]


def overnight_gap_stats(prices: pd.DataFrame) -> dict[str, float]:
    """Tamanho do salto entre o fechamento de t−1 e a abertura de t.

    Importa porque a forma fechada assume rebalanceamento NO fechamento, e uma
    estratégia executável só consegue negociar na abertura seguinte. Quanto maior
    o gap, mais a realidade se afasta da teoria — e o gap não é uniforme entre as
    ações: numa JNJ ele é de 0,4% em média; numa AIG em 2008, chegou a 61% num
    único pregão.
    """
    gap = (prices["open"] / prices["close"].shift(1) - 1.0).dropna()
    return {
        "mean_abs_gap": float(gap.abs().mean()),
        "max_abs_gap": float(gap.abs().max()),
        "gap_std": float(gap.std()),
    }


def breakeven_vol_curve(gross_returns: np.ndarray, years: float) -> np.ndarray:
    """A fronteira σ*(R) = sqrt( 2(R − 1 − ln R) / T ).

    Abaixo dela (vol menor), o buy & hold vence. Acima, a regra vence. É a única
    coisa que separa as duas estratégias — e não depende de nenhum parâmetro
    ajustado, só da matemática.
    """
    gap = gross_returns - 1.0 - np.log(gross_returns)
    return np.sqrt(2.0 * np.maximum(gap, 0.0) / years)


def required_cash_for_drawdown(anchor: float, drawdown_pct: float) -> float:
    """Caixa necessário para sustentar a regra através de uma queda de `drawdown_pct`.

    Recompor K dólares enquanto o preço cai de P₀ a P_min consome

        Caixa = K · ln(P₀ / P_min) = −K · ln(1 − dd)

    Para uma queda de 90%: 2,3·K. De 99%: 4,6·K. De 99,9%: 6,9·K. Para P_min → 0
    (falência): **infinito**. Essa é a assinatura de quem está vendido em opção —
    e é o risco que a estratégia carrega em cada um dos 20 nomes, todo dia.
    """
    if drawdown_pct >= 1.0:
        return np.inf
    return -anchor * np.log(1.0 - drawdown_pct)


def identity_check(
    decompositions: list[Decomposition],
    simulated_pnl: dict[str, float],
) -> pd.DataFrame:
    """Confronta a forma fechada com o que o simulador realmente produziu.

    Não devem bater na vírgula, e é importante que não batam: o simulador tem
    custos, executa na abertura de t+1 (não no fechamento de t) e rebalanceia em
    passos diários discretos, não continuamente. O erro que sobra É a fricção da
    vida real — e medi-lo é a diferença entre uma teoria e uma alegação.
    """
    rows = []
    for d in decompositions:
        actual = simulated_pnl.get(d.ticker)
        if actual is None:
            continue
        rows.append(
            {
                "ticker": d.ticker,
                "gross_return": d.gross_return,
                "log_term": d.log_term,
                "variance_term": d.variance_term,
                "predicted_pnl": d.predicted_pnl,
                "exact_pnl": d.exact_pnl,
                "simulated_pnl": actual,
                "error_usd": actual - d.exact_pnl,
                "error_pct": (actual - d.exact_pnl) / abs(d.exact_pnl) * 100
                if d.exact_pnl != 0
                else np.nan,
                "taylor_error_usd": d.predicted_pnl - d.exact_pnl,
                "buy_hold_pnl": d.buy_hold_pnl,
                "annualized_vol": d.annualized_vol,
                "breakeven_vol": d.breakeven_vol,
                "rule_wins": d.rule_wins,
            }
        )
    return pd.DataFrame(rows)
