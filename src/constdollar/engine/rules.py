"""As regras. Cada uma responde a mesma pergunta — "quantos dólares eu compro
ou vendo desta ação agora?" — e diferem só na resposta.

A regra descrita informalmente ("se cai 1%, compra US$ 1") admite duas leituras,
e elas NÃO são a mesma estratégia:

  (a) Cair 1% *em relação à âncora*. Uma posição de US$ 100 que cai 1% vale
      US$ 99; comprar US$ 1 a devolve a exatos US$ 100. Iterando, isso mantém
      US$ 100 na ação para sempre. É `constant_dollar` — e, sendo simétrica,
      também vende US$ 1 a cada 1% de alta. Tem forma fechada (ver `theory/`).

  (b) Cair 1% *no dia*. Todo pregão negativo dispara uma compra proporcional à
      queda daquele dia, e nunca se vende. É `daily_drop` — acumulação pura, que
      drena caixa sem teto e termina com uma posição enorme.

As duas leituras cabem na mesma frase em português e divergem por uma ordem de
magnitude no resultado. Em vez de escolher uma e torcer, o estudo roda as duas —
mais a variante que compra na queda mas deixa o vencedor correr (`dip_only`), e
o primo teoricamente correto (`constant_mix`, o Shannon's Demon), que é o que se
deveria fazer se o objetivo fosse de fato colher volatilidade sem matar o juro
composto.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RuleState:
    """O que a regra pode olhar no fechamento de `t` — e nada além disso."""

    equity: float       # valor da posição no fechamento de t
    cash: float         # caixa disponível no fechamento de t
    close: float        # preço de fechamento de t
    prev_close: float   # preço de fechamento de t-1
    anchor: float       # a âncora (US$ 100 por ação)


def buy_hold(_state: RuleState) -> float:
    """Compra na largada e nunca mais toca. O benchmark."""
    return 0.0


def constant_dollar(state: RuleState) -> float:
    """Recompõe a posição à âncora, para cima e para baixo.

    US$ 1 a cada 1% de queda; US$ 1 a cada 1% de alta, vendendo. Mantém exatos
    US$ 100 na ação. Perold & Sharpe (1988) chamam isso de estratégia côncava:
    ela vende força e compra fraqueza.
    """
    return state.anchor - state.equity


def dip_only(state: RuleState) -> float:
    """Compra a queda até a âncora; nunca poda o vencedor.

    A assimetria muda tudo: sem a venda na alta, o teto de ganho volta a existir.
    Numa ação que só sobe, essa regra compra US$ 100 no primeiro dia e nunca mais
    faz nada — ou seja, degenera em buy & hold, que é exatamente o comportamento
    que se quer numa compounder.
    """
    return max(0.0, state.anchor - state.equity)


def daily_drop(state: RuleState) -> float:
    """Compra âncora × (queda percentual do dia) em todo pregão negativo. Nunca vende.

    A leitura literal: "caiu 5% hoje, compro US$ 5". Não há âncora a recompor —
    a posição só cresce. Sobre 20 anos, a soma dos retornos diários negativos de
    uma ação de vol 30% passa de 20 em módulo, então essa regra compra mais de
    20 âncoras (US$ 2.000+) por nome. É uma DCA alavancada disfarçada de regra de
    rebalanceamento.
    """
    if state.prev_close <= 0:
        return 0.0
    daily_return = state.close / state.prev_close - 1.0
    return state.anchor * max(0.0, -daily_return)


def constant_mix(state: RuleState, weight: float = 0.5) -> float:
    """Rebalanceia para um peso FIXO do sleeve (ação + caixa). O Shannon's Demon.

    A diferença com `constant_dollar` é a única que importa em 20 anos: aqui o
    alvo é uma *fração* do patrimônio, não um *número de dólares*. Quando a
    posição cresce, o alvo cresce junto — o juro composto sobrevive. É a versão
    da ideia que a matemática endossa.
    """
    sleeve = state.equity + state.cash
    return weight * sleeve - state.equity


RULES = {
    "buy_hold": buy_hold,
    "constant_dollar": constant_dollar,
    "dip_only": dip_only,
    "daily_drop": daily_drop,
    "constant_mix": constant_mix,
}

# Rótulos para figuras e tabelas (o README é em inglês).
RULE_LABELS = {
    "buy_hold": "Buy & hold",
    "constant_dollar": "Constant-dollar ($1 per 1%, both ways)",
    "dip_only": "Dip-only (buy the dip, never trim)",
    "daily_drop": "Daily-drop (buy $1 per 1% down day)",
    "constant_mix": "Constant-mix 50/50 (Shannon's demon)",
}

# Regras que só compram e nunca vendem: precisam de caixa sem teto e são as
# candidatas naturais à ruína do sleeve.
ACCUMULATORS = frozenset({"dip_only", "daily_drop"})
