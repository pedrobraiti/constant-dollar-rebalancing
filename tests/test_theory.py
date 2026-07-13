"""A teoria é uma alegação. Estes testes são a cobrança.

Se a forma fechada não bate com o simulador num mundo sem fricção, então ou a
matemática está errada ou o motor está errado — e publicar o número seria
publicar um dos dois erros.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from constdollar.engine.backtest import simulate_stock
from constdollar.theory.decomposition import (
    breakeven_vol_curve,
    decompose,
    required_cash_for_drawdown,
)


def test_identidade_exata_bate_na_virgula(zero_cost_config, flat_stock):
    """P&L = K · Σ(retornos simples), exatamente.

    Sem custo, sem juro de caixa e sem gap (a abertura é o fechamento anterior),
    o simulador TEM de reproduzir a identidade discreta com precisão de máquina.
    Uma folga aqui seria um bug escondido no motor.
    """
    result = simulate_stock(
        "FLAT", flat_stock, "constant_dollar", zero_cost_config, risk_free=None
    )
    committed = zero_cost_config.portfolio.committed_per_stock
    simulated = float(result.curve["sleeve"].iloc[-1]) - committed

    theory = decompose("FLAT", flat_stock["close"], zero_cost_config.portfolio.anchor_per_stock)

    assert simulated == pytest.approx(theory.exact_pnl, rel=1e-9)


def test_taylor_aproxima_a_identidade_exata(zero_cost_config, flat_stock):
    """ln R + ½·RV é a expansão de 2ª ordem da soma dos retornos simples.

    Não é igual — é aproximado, com erro de 3ª ordem. O teste garante que a
    aproximação é boa (é o que autoriza a INTERPRETAÇÃO econômica), sem fingir
    que é exata.
    """
    theory = decompose("FLAT", flat_stock["close"], 100.0)
    assert theory.predicted_pnl == pytest.approx(theory.exact_pnl, rel=0.05)


def test_acao_parada_e_volatil_gera_lucro_do_nada(zero_cost_config, flat_stock):
    """R = 1: o buy & hold ganha exatamente zero. A regra ganha ½·RV > 0.

    Este é o bônus de rebalanceamento, isolado. Quem afirma que rebalancear não
    cria retorno está errado, e este teste é a prova. (O que ele NÃO prova é que
    o bônus supera o juro composto — isso é o resto do estudo.)
    """
    theory = decompose("FLAT", flat_stock["close"], 100.0)

    assert theory.gross_return == pytest.approx(1.0, abs=1e-6)
    assert theory.buy_hold_pnl == pytest.approx(0.0, abs=1e-4)
    assert theory.variance_term > 0.0
    assert theory.exact_pnl > 0.0
    assert theory.rule_wins


def test_compounder_sem_volatilidade_destroi_a_regra(rising_stock):
    """Sobe 10x sem oscilar: RV ≈ 0, nada a colher, e o log corta o ganho a 1/4."""
    theory = decompose("UP", rising_stock["close"], 100.0)

    assert theory.gross_return == pytest.approx(10.0, rel=1e-6)
    assert theory.variance_term == pytest.approx(0.0, abs=1.0)
    assert theory.buy_hold_pnl == pytest.approx(900.0, rel=1e-3)
    # A regra ganha ~K·ln(10) = ~230, contra 900 do buy & hold.
    assert theory.exact_pnl < 0.35 * theory.buy_hold_pnl
    assert not theory.rule_wins


def test_perda_da_regra_e_ILIMITADA_no_colapso_rapido(collapsing_stock):
    """O risco central da estratégia, isolado num teste.

    O buy & hold tem perda LIMITADA: põe-se US$ 100, perde-se no máximo US$ 100.
    A regra a dólar constante não tem esse teto. Ela recompõe a âncora a cada
    queda, então uma ação que despenca 99,9% em dois anos consome
    K·ln(P₀/P_min) de caixa — e aqui isso são **múltiplos** da âncora.

    Este teste era, na primeira versão, uma asserção de que a regra VENCE no
    colapso. Ela falhou, e a falha é o achado: a regra só vence quando o colapso
    é lento o bastante para acumular variância (o caso AIG, 20 anos). Num colapso
    RÁPIDO, a variância não tem tempo de compensar o log, e a regra perde várias
    vezes o que o buy & hold perde.

    Condição exata: a regra vence sse RV > 2·(R − 1 − ln R). Aqui a queda é brutal
    (R ≈ 0,0008 -> o gap de composição passa de 6) e a variância acumulada não
    chega perto disso.
    """
    theory = decompose("DEAD", collapsing_stock["close"], 100.0)

    assert theory.gross_return < 0.01, "a fixture tem de ser um colapso quase total"

    # O buy & hold perde no máximo a âncora. Sempre. É um piso matemático.
    assert theory.buy_hold_pnl > -100.0
    assert theory.buy_hold_pnl < -99.0

    # A regra perde MÚLTIPLOS da âncora. Não há piso.
    assert theory.exact_pnl < -5 * 100.0
    assert theory.exact_pnl < theory.buy_hold_pnl
    assert not theory.rule_wins

    # E a condição de fronteira explica exatamente por quê.
    assert theory.realized_variance < 2.0 * theory.compounding_gap


def test_a_regra_vence_no_colapso_LENTO_e_volatil():
    """O caso AIG: cai muito, mas devagar e com vol enorme — aí a regra vence.

    A diferença com o teste anterior é só o TEMPO. Mesma queda, espalhada por 20
    anos em vez de 2: a variância acumulada (RV ≈ σ²T) cresce com T, o gap de
    composição não. Em algum ponto a colheita de vol ultrapassa o buraco do log —
    e é exatamente aí que a AIG caiu.
    """
    rng = np.random.default_rng(21)
    n = 252 * 20
    drift = np.log(0.09) / n          # termina a ~9% do valor inicial, como a AIG
    shocks = rng.normal(0.0, 0.60 / np.sqrt(252), n)
    closes = pd.Series(100.0 * np.exp(np.cumsum(np.concatenate([[0.0], drift + shocks[:-1]]))))
    closes.index = pd.bdate_range("2006-01-02", periods=n)

    theory = decompose("AIG-LIKE", closes, 100.0)

    # Uma ruína de acionista: perde-se a maior parte do capital no buy & hold.
    assert theory.gross_return < 0.30
    assert theory.buy_hold_pnl < -70.0

    # E ainda assim a regra sai LUCRANDO — a colheita de vol pagou o buraco do log.
    assert theory.exact_pnl > 0.0
    assert theory.exact_pnl > theory.buy_hold_pnl
    assert theory.rule_wins
    assert theory.realized_variance > 2.0 * theory.compounding_gap


def test_fronteira_de_breakeven_e_monotona_e_zero_na_acao_parada():
    """σ*(R) = sqrt(2(R − 1 − ln R)/T): zero em R = 1, crescendo dos dois lados.

    Numa ação que termina onde começou, qualquer volatilidade basta para a regra
    vencer. Quanto mais a ação anda (para cima OU para baixo), mais volatilidade
    ela precisa ter para compensar.
    """
    returns = np.array([0.1, 0.5, 1.0, 2.0, 10.0, 100.0])
    frontier = breakeven_vol_curve(returns, years=20.0)

    at_flat = breakeven_vol_curve(np.array([1.0]), years=20.0)[0]
    assert at_flat == pytest.approx(0.0, abs=1e-9)

    rising = frontier[2:]
    assert np.all(np.diff(rising) > 0), "a fronteira tem de subir com R > 1"

    # Numa 100-bagger, a vol exigida é absurda — o que é o ponto.
    assert frontier[-1] > 3.0


def test_caixa_exigido_diverge_na_falencia():
    """Sustentar a âncora numa queda de 100% custa caixa infinito.

    Caixa = K · ln(P₀/P_min). Vai a infinito quando P_min → 0. Não é uma perda
    grande: é uma perda sem teto. Toda a tese de risco do estudo mora aqui.
    """
    assert required_cash_for_drawdown(100.0, 0.50) == pytest.approx(69.31, rel=1e-3)
    assert required_cash_for_drawdown(100.0, 0.90) == pytest.approx(230.26, rel=1e-3)
    assert required_cash_for_drawdown(100.0, 0.99) == pytest.approx(460.52, rel=1e-3)
    assert np.isinf(required_cash_for_drawdown(100.0, 1.0))

    # Monotônico: quanto mais fundo o buraco, mais caro é insistir.
    depths = [0.1, 0.3, 0.5, 0.7, 0.9, 0.99]
    needs = [required_cash_for_drawdown(100.0, d) for d in depths]
    assert all(b > a for a, b in zip(needs, needs[1:]))


def test_soma_aritmetica_supera_o_produto_geometrico_com_vol():
    """AM ≥ GM: a soma dos retornos simples é sempre ≥ o log do produto.

    A diferença é ½·RV. Esta desigualdade É o bônus de rebalanceamento, e ela
    nunca tem o sinal invertido — é uma verdade matemática, não um resultado
    empírico que pode virar.
    """
    rng = np.random.default_rng(3)
    for _ in range(50):
        returns = rng.normal(0.0005, 0.02, 500)
        closes = pd.Series(100.0 * np.exp(np.cumsum(returns)))
        closes.index = pd.bdate_range("2010-01-04", periods=len(closes))

        theory = decompose("X", closes, 100.0)
        assert theory.arithmetic_sum >= theory.log_return
