"""Fricção. Cobrada em toda ordem, sem exceção e sem desconto.

Esta regra negocia TODO dia em TODA ação — é a estratégia com maior turnover que
se pode desenhar sem ser um day trader. Se os custos forem tratados como
detalhe, o backtest vira ficção. Três componentes:

- **Meio-spread**: paga-se metade do spread bid-ask em cada ponta. Mega caps
  americanas negociam com spread de 1-2 bps; 1 bp de meio-spread é otimista para
  quem manda ordem a mercado.
- **Slippage**: o preço de execução não é o do meio do book.
- **Corretagem**: US$ 0 no caso base (era pós-2019). Antes disso eram US$ 5-10
  por ordem — e a análise de sensibilidade mostra o que isso faz com uma regra
  que manda ~5.000 ordens por ação.

Um detalhe que não é detalhe: a regra manda ordens de US$ 1-5. Isso exige **ações
fracionárias**, que só ficaram amplamente disponíveis no varejo americano por
volta de 2019-2020. Rodar essa estratégia em 2006 era, literalmente, impossível —
e o estudo diz isso em vez de fingir que não.
"""

from __future__ import annotations

from constdollar.config import Costs

BPS = 1e-4


def execution_price(mid_price: float, notional: float, costs: Costs) -> float:
    """Preço efetivo de execução: pior que o mid, sempre, na direção da ordem."""
    friction = (costs.half_spread_bps + costs.slippage_bps) * BPS
    direction = 1.0 if notional > 0 else -1.0
    return mid_price * (1.0 + direction * friction)


def trade_cost(notional: float, costs: Costs) -> float:
    """Custo em dólares de negociar `notional` (com sinal). Sempre >= 0."""
    if notional == 0.0:
        return 0.0
    friction = (costs.half_spread_bps + costs.slippage_bps) * BPS
    return abs(notional) * friction + costs.commission_per_order


def is_tradeable(notional: float, costs: Costs) -> bool:
    """Ordens de poeira não são enviadas — nem na vida real, nem aqui."""
    return abs(notional) >= costs.min_order_usd
