"""Guardas anti-fraude do motor.

Todo backtest que "funciona" merece desconfiança até provar que não está
trapaceando. Estes testes tentam pegar o simulador roubando: lendo o futuro,
gastando dinheiro que não tem, ou esquecendo de cobrar custos.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from constdollar.engine.backtest import simulate_stock
from constdollar.engine.costs import trade_cost
from constdollar.engine.rules import RuleState, constant_dollar, daily_drop, dip_only


@pytest.mark.parametrize("rule", ["constant_dollar", "dip_only", "daily_drop", "constant_mix"])
def test_o_futuro_nao_pode_mexer_no_passado(zero_cost_config, gapping_stock, rule):
    """O teste de causalidade — o padrão-ouro contra lookahead.

    Pega-se a série, TRIPLICAM-SE todos os preços a partir do dia k, e roda-se de
    novo. Se o motor for causal, tudo o que aconteceu ANTES de k tem de ficar
    byte a byte idêntico: nenhuma decisão anterior a k pode saber que o mundo
    mudou em k.

    Se qualquer curva antes de k se mexer, existe lookahead em algum lugar — e
    nenhum outro resultado do estudo vale nada. Por isso o teste roda em TODAS as
    regras, não só na principal.
    """
    k = 150
    tampered = gapping_stock.copy()
    tampered.iloc[k:] = tampered.iloc[k:] * 3.0

    honest = simulate_stock("X", gapping_stock, rule, zero_cost_config, risk_free=None)
    altered = simulate_stock("X", tampered, rule, zero_cost_config, risk_free=None)

    for column in ("equity", "cash", "sleeve"):
        np.testing.assert_allclose(
            honest.curve[column].iloc[:k].to_numpy(),
            altered.curve[column].iloc[:k].to_numpy(),
            rtol=1e-12,
            atol=1e-9,
            err_msg=f"[{rule}] a coluna '{column}' antes do dia {k} mudou quando o "
                    f"FUTURO mudou — o motor está lendo o futuro",
        )


def test_ordem_e_dimensionada_no_fechamento_e_executada_na_abertura(
    zero_cost_config, gapping_stock
):
    """A mecânica do t+1, verificada na unha.

    A ordem em dólares é calculada com o fechamento de t−1; as AÇÕES compradas
    saem da divisão pela ABERTURA de t. Com um gap de +2% todo dia, isso significa
    receber ~2% menos ações do que receberia executando no fechamento — e é essa
    diferença que separa um backtest honesto de um que se paga com informação que
    não tinha.
    """
    result = simulate_stock(
        "GAP", gapping_stock, "constant_dollar", zero_cost_config, risk_free=None
    )

    closes = gapping_stock["close"].to_numpy()
    opens = gapping_stock["open"].to_numpy()
    equity = result.curve["equity"].to_numpy()

    # Reconstrói o dia 1 na mão e compara com o motor.
    shares_0 = 100.0 / opens[0]
    desired = 100.0 - shares_0 * closes[0]        # decidido no fechamento de t=0
    shares_1 = shares_0 + desired / opens[1]      # executado na abertura de t=1
    assert equity[1] == pytest.approx(shares_1 * closes[1], rel=1e-12)

    # A conta que um motor com lookahead faria (executando no fechamento de t=1)
    # daria outro número — e o motor NÃO pode bater com ela.
    cheating_shares = shares_0 + desired / closes[1]
    assert equity[1] != pytest.approx(cheating_shares * closes[1], rel=1e-6)


def test_caixa_nunca_fica_negativo(zero_cost_config, collapsing_stock):
    """A regra não pode gastar dinheiro que não tem.

    Numa ação que cai 99%, a âncora exige ~460 dólares de caixa por 100 de
    posição. Com caixa finito, a compra TEM de ser truncada e o sleeve marcado
    como arruinado — nunca financiado por mágica.
    """
    result = simulate_stock(
        "DEAD",
        collapsing_stock,
        "constant_dollar",
        zero_cost_config,
        risk_free=None,
        cash_multiple=1.0,
    )

    assert (result.curve["cash"] >= -1e-6).all(), "o motor gastou caixa que não existia"
    assert result.ruined, "caiu 99% com caixa de 1x e não registrou ruína"
    assert result.first_ruin_date is not None


def test_caixa_suficiente_evita_a_ruina(zero_cost_config, collapsing_stock):
    """Com caixa folgado (10x), a mesma queda de 99% é sustentável.

    O contraste com o teste anterior é o ponto: a ruína não é uma propriedade da
    ação, é uma propriedade do CAIXA. A regra só funciona se financiada.
    """
    result = simulate_stock(
        "DEAD",
        collapsing_stock,
        "constant_dollar",
        zero_cost_config,
        risk_free=None,
        cash_multiple=10.0,
    )
    assert not result.ruined


def test_custos_sao_cobrados_e_reduzem_o_resultado(
    zero_cost_config, costly_config, flat_stock
):
    """A mesma ação, o mesmo caminho: com custo tem de render menos. Sempre."""
    free = simulate_stock("F", flat_stock, "constant_dollar", zero_cost_config, risk_free=None)
    paid = simulate_stock("F", flat_stock, "constant_dollar", costly_config, risk_free=None)

    assert paid.total_costs > 0.0
    assert free.total_costs == pytest.approx(0.0, abs=1e-9)
    assert paid.final_sleeve < free.final_sleeve
    assert paid.n_orders == free.n_orders


def test_buy_hold_nao_negocia(zero_cost_config, flat_stock):
    """O benchmark tem de ser realmente passivo — uma ordem, no primeiro dia."""
    result = simulate_stock("F", flat_stock, "buy_hold", zero_cost_config, risk_free=None)
    assert result.n_orders == 0
    assert result.turnover_usd == 0.0


def test_constant_dollar_ancora_enquanto_buy_hold_decola(zero_cost_config, rising_stock):
    """A propriedade que define a regra — e que a condena.

    Numa ação que faz 10x, o buy & hold termina com US$ 1.000 na posição. A regra
    a dólar constante termina com US$ 100: ela vendeu a subida inteira. A posição
    fica ancorada por construção, e é exatamente por isso que ela troca juro
    composto por juro simples.

    (A âncora vale no MOMENTO do rebalanceamento; medida no fechamento, a posição
    carrega ainda o movimento do próprio dia. Por isso a tolerância é o tamanho de
    um passo diário, não zero.)
    """
    anchored = simulate_stock(
        "UP", rising_stock, "constant_dollar", zero_cost_config, risk_free=None
    )
    passive = simulate_stock("UP", rising_stock, "buy_hold", zero_cost_config, risk_free=None)

    final_anchored = float(anchored.curve["equity"].iloc[-1])
    final_passive = float(passive.curve["equity"].iloc[-1])

    assert final_anchored == pytest.approx(100.0, rel=0.02)
    assert final_passive == pytest.approx(1000.0, rel=0.02)

    # A posição nunca escapa da âncora, do primeiro ao último dia.
    equity = anchored.curve["equity"].iloc[1:]
    assert equity.max() < 105.0
    assert equity.min() > 95.0


def test_dip_only_nunca_vende(zero_cost_config, rising_stock):
    """Numa ação que só sobe, `dip_only` compra uma vez e some — vira buy & hold.

    É a propriedade que salva a regra: sem a venda na alta, o vencedor corre.
    """
    result = simulate_stock("UP", rising_stock, "dip_only", zero_cost_config, risk_free=None)

    assert result.n_orders == 0, "dip_only negociou numa ação que nunca caiu"
    assert result.curve["equity"].iloc[-1] == pytest.approx(1000.0, rel=1e-3)


def test_daily_drop_so_compra(zero_cost_config, flat_stock):
    """`daily_drop` acumula e nunca vende: a posição só cresce, o caixa só cai."""
    result = simulate_stock(
        "F", flat_stock, "daily_drop", zero_cost_config, risk_free=None
    )

    assert result.realized_gains_short == pytest.approx(0.0, abs=1e-9)
    assert result.realized_gains_long == pytest.approx(0.0, abs=1e-9)
    assert result.invested_usd > zero_cost_config.portfolio.anchor_per_stock
    assert result.curve["cash"].iloc[-1] < result.curve["cash"].iloc[0]


def test_banda_reduz_o_numero_de_ordens(zero_cost_config, flat_stock):
    """Banda larga = menos ordens. Monotônico, sem exceção."""
    counts = [
        simulate_stock(
            "F", flat_stock, "constant_dollar", zero_cost_config,
            risk_free=None, band_pct=band,
        ).n_orders
        for band in (0.0, 2.0, 5.0, 20.0)
    ]
    assert all(b <= a for a, b in zip(counts, counts[1:])), counts
    assert counts[0] > counts[-1]


def test_ordem_minima_bloqueia_poeira(zero_cost_config, flat_stock):
    """Ordens abaixo do mínimo não são enviadas — nem aqui, nem numa corretora."""
    from constdollar.config import Config, Costs

    with_minimum = Config(
        period=zero_cost_config.period,
        portfolio=zero_cost_config.portfolio,
        costs=Costs(
            half_spread_bps=0.0,
            slippage_bps=0.0,
            commission_per_order=0.0,
            min_order_usd=50.0,
        ),
        taxes=zero_cost_config.taxes,
        strategies=zero_cost_config.strategies,
        montecarlo=zero_cost_config.montecarlo,
        data=zero_cost_config.data,
    )
    blocked = simulate_stock("F", flat_stock, "constant_dollar", with_minimum, risk_free=None)
    free = simulate_stock("F", flat_stock, "constant_dollar", zero_cost_config, risk_free=None)

    assert blocked.n_orders < free.n_orders


def test_regras_isoladas_fazem_o_que_dizem():
    """As regras, testadas na unha, sem motor no meio."""
    below = RuleState(equity=95.0, cash=200.0, close=95.0, prev_close=100.0, anchor=100.0)
    above = RuleState(equity=105.0, cash=200.0, close=105.0, prev_close=100.0, anchor=100.0)

    # Constant-dollar: recompõe nos dois sentidos.
    assert constant_dollar(below) == pytest.approx(5.0)
    assert constant_dollar(above) == pytest.approx(-5.0)

    # Dip-only: compra a queda, ignora a alta.
    assert dip_only(below) == pytest.approx(5.0)
    assert dip_only(above) == pytest.approx(0.0)

    # Daily-drop: US$ 1 por 1% de queda NO DIA. Caiu 5% -> compra US$ 5.
    assert daily_drop(below) == pytest.approx(5.0)
    assert daily_drop(above) == pytest.approx(0.0)


def test_custo_e_proporcional_ao_notional(zero_cost_config, costly_config):
    """10 bps de ida-e-volta sobre US$ 1.000 = US$ 1,00 por ponta."""
    assert trade_cost(1000.0, costly_config.costs) == pytest.approx(1.0)
    assert trade_cost(-1000.0, costly_config.costs) == pytest.approx(1.0)
    assert trade_cost(0.0, costly_config.costs) == 0.0
