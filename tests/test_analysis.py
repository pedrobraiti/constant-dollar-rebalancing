"""Testes da camada de análise: benchmark justo, Monte Carlo e métricas.

O benchmark de exposição casada é a peça que decide o veredito do estudo. Se ele
estiver errado, o estudo está errado — então ele é testado como se fosse código
de produção, porque é.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from constdollar.analysis.montecarlo import run_montecarlo
from constdollar.metrics.performance import (
    evaluate,
    full_investment_benchmark,
    matched_exposure_benchmark,
)


@pytest.fixture
def zero_rate() -> pd.Series:
    index = pd.bdate_range("2010-01-04", periods=500)
    return pd.Series(0.0, index=index, name="risk_free")


def test_benchmark_100pct_e_apenas_o_buy_and_hold(rising_stock, zero_rate):
    """Exposição alvo = 100%, juro zero: o benchmark TEM de ser o buy & hold puro.

    Uma ação que faz 10x, com US$ 300 comprometidos e tudo em ação, termina em
    US$ 3.000. Se este número não sair, o benchmark está mentindo — e todo o
    veredito ("nada bate comprar as ações") ruiria com ele.
    """
    panel = {"UP": rising_stock}
    curve = full_investment_benchmark(panel, committed_per_stock=300.0, risk_free=zero_rate)

    assert curve.iloc[0] == pytest.approx(300.0, rel=1e-9)
    assert curve.iloc[-1] == pytest.approx(3000.0, rel=1e-3)


def test_benchmark_de_exposicao_casada_interpola_linearmente(rising_stock, zero_rate):
    """Exposição alvo = 50%: metade em ação (10x), metade em caixa (juro zero).

    Resultado esperado: 150 × 10 + 150 = 1.650. É uma conta de uma linha, e é
    esse tipo de conta que um benchmark tem de acertar antes de ser usado para
    julgar qualquer estratégia.
    """
    panel = {"UP": rising_stock}
    curve = matched_exposure_benchmark(
        panel, target_exposure=0.5, committed_per_stock=300.0, risk_free=zero_rate
    )

    assert curve.iloc[0] == pytest.approx(300.0, rel=1e-9)
    assert curve.iloc[-1] == pytest.approx(150.0 * 10.0 + 150.0, rel=1e-3)


def test_benchmark_com_exposicao_zero_e_so_o_caixa(rising_stock):
    """Exposição alvo = 0%: o benchmark é T-bill puro, cego para a ação."""
    index = rising_stock.index
    daily = pd.Series(0.0001, index=index, name="risk_free")  # ~2,5% a.a.

    panel = {"UP": rising_stock}
    curve = matched_exposure_benchmark(
        panel, target_exposure=0.0, committed_per_stock=300.0, risk_free=daily
    )

    expected = 300.0 * (1.0001 ** (len(index) - 1))
    assert curve.iloc[-1] == pytest.approx(expected, rel=1e-6)


def test_capital_pre_ipo_rende_igual_nos_dois_lados(rising_stock, zero_rate):
    """Um nome que só existe na metade do período não pode ter o capital sumindo.

    Se o benchmark rendesse juro no capital pré-IPO e a estratégia não (ou
    vice-versa), a comparação estaria viciada por construção — e a favor de quem
    o autor quisesse. O teste trava as duas pontas na mesma regra.
    """
    late = rising_stock.iloc[250:].copy()
    panel = {"LATE": late}

    curve = full_investment_benchmark(panel, committed_per_stock=300.0, risk_free=zero_rate)

    # Com juro zero, o capital fica intacto até o IPO e só então entra na ação.
    assert curve.iloc[0] == pytest.approx(300.0, rel=1e-9)
    growth = float(late["close"].iloc[-1] / late["close"].iloc[0])
    assert curve.iloc[-1] == pytest.approx(300.0 * growth, rel=1e-3)


def test_montecarlo_sem_hazard_nao_produz_falencia():
    """Hazard = 0: nenhuma empresa quebra, nenhum caminho pode registrar falência."""
    result = run_montecarlo(
        n_paths=500,
        years=10.0,
        mu=0.08,
        sigma=0.25,
        annual_hazard=0.0,
        anchor=100.0,
        cash_multiple=2.0,
        seed=1,
        risk_free=0.02,
    )
    assert result.bankruptcy_rate == 0.0
    assert np.all(result.constant_dollar_final > 0.0)


def test_montecarlo_hazard_alto_gera_falencias_e_ruina():
    """Hazard alto: empresas morrem, e a regra fica sem caixa tentando salvá-las."""
    result = run_montecarlo(
        n_paths=2000,
        years=20.0,
        mu=0.08,
        sigma=0.30,
        annual_hazard=0.05,
        anchor=100.0,
        cash_multiple=2.0,
        seed=2,
        risk_free=0.02,
    )
    # ~5%/ano por 20 anos -> a maioria dos caminhos deve ver uma falência.
    assert result.bankruptcy_rate > 0.50
    assert result.ruin_rate > 0.0

    # E a cauda esquerda da regra tem de ser pior que a do buy & hold: o buy &
    # hold perde a âncora, a regra perde a âncora MAIS o caixa que despejou nela.
    assert result.cd_worst < result.bh_worst


def test_montecarlo_e_deterministico_na_semente():
    """Mesma semente, mesmo resultado. Sem isso o estudo não é reproduzível."""
    kwargs = dict(
        n_paths=300, years=10.0, mu=0.08, sigma=0.25, annual_hazard=0.01,
        anchor=100.0, cash_multiple=2.0, risk_free=0.02,
    )
    first = run_montecarlo(seed=42, **kwargs)
    second = run_montecarlo(seed=42, **kwargs)

    np.testing.assert_allclose(
        first.constant_dollar_final, second.constant_dollar_final, rtol=0, atol=0
    )


def test_metricas_basicas_fecham_na_mao(zero_rate):
    """CAGR e drawdown, conferidos contra a aritmética."""
    index = pd.bdate_range("2010-01-04", periods=253)
    curve = pd.Series(np.linspace(1000.0, 2000.0, 253), index=index)

    perf = evaluate(curve, "test", committed_capital=1000.0, risk_free=None)

    assert perf.total_return == pytest.approx(1.0, rel=1e-9)

    # Dobrou em `years` anos (253 pregões ~ 0,97 ano, não 1,00 — a diferença entre
    # dia útil e dia de calendário é exatamente o tipo de detalhe que, ignorado,
    # vira erro de 5% num CAGR).
    years = (index[-1] - index[0]).days / 365.25
    assert perf.cagr == pytest.approx(2.0 ** (1.0 / years) - 1.0, rel=1e-9)

    # Monotonicamente crescente: sem drawdown.
    assert perf.max_drawdown == pytest.approx(0.0, abs=1e-9)
