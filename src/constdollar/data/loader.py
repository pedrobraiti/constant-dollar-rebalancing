"""A única camada que toca a rede.

Baixa OHLC ajustado do Yahoo via yfinance, com retry e cache em Parquet. Depois
do primeiro run, o estudo inteiro roda offline — o que é um requisito, não um
conforto: um backtest cujos números mudam quando o provedor tosse não é um
backtest, é uma leitura de tarô.

Duas escolhas que importam:

1. `auto_adjust=True`. O preço ajustado incorpora splits, reverse splits e
   dividendos. É o que faz a série da AIG (reverse split de 1:20 em 2009) e a do
   Citigroup (1:10 em 2011) refletirem a experiência real do acionista — uma
   perda de ~90%+, e não a ilusão de um preço que "voltou" após o grupamento.
   Sem isso, os dois piores desastres do universo point-in-time apareceriam como
   investimentos medianos.

2. Precisamos de Open *e* Close. O sinal lê o fechamento de `t`; a ordem executa
   na abertura de `t+1`. Um backtest que executa no mesmo fechamento que decidiu
   está negociando com informação que ainda não existia.
"""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import yfinance as yf

MAX_ATTEMPTS = 3
TRADING_DAYS_PER_YEAR = 252


def _cache_path(cache_dir: Path, ticker: str, start: str, end: str) -> Path:
    safe = ticker.replace("=", "_").replace("^", "_").replace(".", "_").replace("-", "_")
    return cache_dir / f"{safe}_{start}_{end}.parquet"


def _download(ticker: str, start: str, end: str) -> pd.DataFrame:
    last_error: Exception | None = None

    for attempt in range(MAX_ATTEMPTS):
        try:
            frame = yf.download(
                ticker,
                start=start,
                end=end,
                auto_adjust=True,
                progress=False,
                threads=False,
                multi_level_index=False,
            )
            if frame is not None and not frame.empty:
                return frame
            last_error = RuntimeError("provedor devolveu série vazia")
        except Exception as error:  # noqa: BLE001 — queremos o retry em qualquer falha de rede
            last_error = error

        time.sleep(1.5 * (attempt + 1))

    raise RuntimeError(f"falha ao baixar {ticker} após {MAX_ATTEMPTS} tentativas: {last_error}")


def load_prices(
    ticker: str,
    start: str,
    end: str,
    cache_dir: Path | str = "data/cache",
) -> pd.DataFrame:
    """OHLC ajustado de um ticker, com cache. Colunas: open, high, low, close, volume."""
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    path = _cache_path(cache, ticker, start, end)

    if path.exists():
        frame = pd.read_parquet(path)
    else:
        frame = _download(ticker, start, end)
        frame.to_parquet(path)

    frame = frame.rename(columns=str.lower)
    keep = [c for c in ("open", "high", "low", "close", "volume") if c in frame.columns]
    frame = frame[keep].dropna(subset=["close"])
    frame.index = pd.to_datetime(frame.index).tz_localize(None)
    frame.index.name = "date"
    return frame


def load_panel(
    tickers: tuple[str, ...] | list[str],
    start: str,
    end: str,
    cache_dir: Path | str = "data/cache",
    min_days: int = 252,
) -> dict[str, pd.DataFrame]:
    """Carrega vários tickers. Cada um mantém seu próprio calendário.

    Nomes com histórico curto (IPO depois do início do estudo — META em 2012,
    TSLA em 2010, V em 2008) NÃO são descartados nem preenchidos para trás. Cada
    posição simplesmente começa na primeira data em que a ação existiu. Descartar
    esses nomes reintroduziria viés de seleção pela porta dos fundos; preencher
    para trás inventaria preços.
    """
    panel: dict[str, pd.DataFrame] = {}

    for ticker in tickers:
        frame = load_prices(ticker, start, end, cache_dir)
        if len(frame) < min_days:
            print(f"[AVISO] {ticker}: só {len(frame)} pregões — descartado (< {min_days}).")
            continue
        panel[ticker] = frame

    if not panel:
        raise RuntimeError("nenhum ticker carregado — verifique o período e a conexão.")

    return panel


def load_risk_free(
    ticker: str,
    start: str,
    end: str,
    cache_dir: Path | str = "data/cache",
) -> pd.Series:
    """Taxa livre de risco diária (fração decimal por pregão), a partir do T-bill de 13 semanas.

    O ^IRX é cotado como taxa de desconto anualizada em pontos percentuais (ex.: 4.75
    significa 4,75% a.a.). O caixa da estratégia não fica embaixo do colchão — ele
    rende. Ignorar isso seria punir a estratégia por uma escolha que ela não fez.
    """
    frame = load_prices(ticker, start, end, cache_dir)
    annual = frame["close"] / 100.0
    daily = annual / TRADING_DAYS_PER_YEAR
    return daily.rename("risk_free")
