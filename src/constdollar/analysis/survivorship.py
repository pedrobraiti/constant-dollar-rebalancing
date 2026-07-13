"""Medindo o viés de sobrevivência em dólares, em vez de citá-lo como ressalva.

Quase todo backtest amador de "top N ações" comete o mesmo pecado: escolhe as
vencedoras de hoje e as testa a partir de ontem. O resultado é bonito e não
significa nada, porque a seleção já embutiu a resposta.

O que salva este estudo de cair na mesma armadilha é ter DOIS universos com o
mesmo período e a mesma regra:

  - `today`   — as 20 maiores de hoje (contaminado por retrospectiva)
  - `pit2006` — as 20 maiores no fim de 2005 (limpo)

A diferença entre os dois não é ruído a ser desculpado. É uma quantidade
mensurável, e este módulo a mede. O achado interessante — que só aparece porque
os dois universos foram rodados — é que o viés atinge as duas estratégias de
formas MUITO diferentes: o buy & hold é inflado várias vezes pela seleção
retrospectiva, enquanto a regra a dólar constante mal se move.

E isso tem uma explicação exata na forma fechada: o lucro da regra depende de
ln(R), não de R. O logaritmo comprime vencedoras espetaculares a números
modestos. Uma regra cujo P&L é logarítmico é, por construção, quase cega para a
diferença entre uma boa ação e uma lendária — que é precisamente o que o viés de
sobrevivência manipula.
"""

from __future__ import annotations

import pandas as pd


def survivorship_gap(results_by_universe: dict[str, dict[str, float]]) -> pd.DataFrame:
    """Confronta as mesmas estratégias nos dois universos.

    `results_by_universe` mapeia chave_do_universo -> {nome_da_regra: valor_final}.
    """
    rows = []
    today = results_by_universe.get("today", {})
    pit = results_by_universe.get("pit2006", {})

    for rule in sorted(set(today) | set(pit)):
        hindsight = today.get(rule)
        honest = pit.get(rule)
        if hindsight is None or honest is None:
            continue
        rows.append(
            {
                "rule": rule,
                "pit2006_final": honest,
                "today_final": hindsight,
                "inflation_x": hindsight / honest if honest else float("nan"),
                "overstatement_usd": hindsight - honest,
            }
        )

    frame = pd.DataFrame(rows)
    return frame.sort_values("inflation_x", ascending=False).reset_index(drop=True)


def winner_concentration(decompositions: list) -> pd.DataFrame:
    """Quanto do lucro do buy & hold vem das poucas ações que explodiram.

    O buy & hold é uma aposta na cauda direita: um punhado de nomes carrega tudo.
    A regra a dólar constante vende exatamente esses nomes durante a subida — ela
    é, literalmente, uma máquina de podar a cauda que gera o retorno do mercado.
    Esta tabela quantifica o que está sendo podado.
    """
    rows = []
    for d in decompositions:
        rows.append(
            {
                "ticker": d.ticker,
                "gross_return": d.gross_return,
                "buy_hold_pnl": d.buy_hold_pnl,
                "constant_dollar_pnl": d.predicted_pnl,
                "forgone_usd": d.buy_hold_pnl - d.predicted_pnl,
            }
        )

    frame = pd.DataFrame(rows).sort_values("buy_hold_pnl", ascending=False).reset_index(drop=True)
    total_bh = frame["buy_hold_pnl"].sum()
    frame["pct_of_bh_pnl"] = frame["buy_hold_pnl"] / total_bh * 100 if total_bh else 0.0
    frame["cumulative_pct"] = frame["pct_of_bh_pnl"].cumsum()
    return frame
