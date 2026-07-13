"""Os dois universos do estudo — e por que são exatamente dois.

O pedido original era "as 20 maiores do S&P hoje". Esse universo existe aqui
(`TODAYS_TOP20`), mas ele é escolhido *com* o benefício da retrospectiva: uma
empresa só está no topo hoje porque subiu muito. Testar uma regra que vende na
alta contra uma cesta selecionada por ter subido é um julgamento com o júri
comprado.

A correção é um universo *point-in-time*: as 20 maiores do S&P 500 no fim de
2005, escolhidas com a informação disponível naquela data e mantidas até hoje,
sobreviventes e cadáveres juntos (`TOP20_END_2005`). É o universo que um
investidor de 2006 realmente teria conseguido montar.

Rodar os dois com o mesmo período e a mesma regra não é redundância: a diferença
entre eles *é* o viés de sobrevivência, medido em dólares em vez de citado como
ressalva.

Nota sobre a ponderação: a estratégia aloca a mesma âncora (US$ 100) em cada
nome, então só a *pertinência* ao top 20 importa — a ordem exata do ranking, não.
Isso torna o estudo robusto a imprecisão de poucos bilhões no market cap de
fronteira, que é justamente onde a memória histórica é menos confiável.
"""

from __future__ import annotations

from dataclasses import dataclass

# As 20 maiores do S&P 500 por valor de mercado no fim de 2005, conforme
# rankings contemporâneos (FT Global 500 de 2006, edição baseada em caps de
# 2005/2006). Escolhidas SEM saber o que viria — inclui os três desastres da
# crise (C, BAC, AIG) que um ranking de hoje jamais listaria.
TOP20_END_2005: tuple[str, ...] = (
    "GE",    # ~US$ 370 bi — a maior empresa do mundo em 2005; perde ~80% até 2018
    "XOM",   # ~US$ 350 bi
    "MSFT",  # ~US$ 280 bi
    "C",     # ~US$ 240 bi — Citigroup; ~-90% e reverse split 1:10 em 2011
    "PG",    # ~US$ 200 bi — pós-fusão com a Gillette
    "WMT",   # ~US$ 195 bi
    "BAC",   # ~US$ 185 bi
    "JNJ",   # ~US$ 180 bi
    "AIG",   # ~US$ 177 bi — resgate de US$ 182 bi em 2008; reverse split 1:20
    "PFE",   # ~US$ 172 bi
    "MO",    # ~US$ 155 bi — Altria (ainda com Kraft e Philip Morris Intl dentro)
    "INTC",  # ~US$ 150 bi
    "JPM",   # ~US$ 140 bi
    "CVX",   # ~US$ 127 bi
    "IBM",   # ~US$ 130 bi
    "T",     # ~US$ 97 bi — AT&T (a SBC renomeada)
    "CSCO",  # ~US$ 105 bi
    "WFC",   # ~US$ 105 bi
    "PEP",   # ~US$ 98 bi
    "AMGN",  # ~US$ 97 bi
)

# Pool de candidatas para o ranking de hoje. É um superconjunto folgado das 20
# maiores: o ranking real é resolvido em tempo de execução pelo market cap vindo
# do provedor, então a lista abaixo só precisa *conter* o top 20, não ordená-lo.
MEGACAP_POOL: tuple[str, ...] = (
    "NVDA", "MSFT", "AAPL", "GOOGL", "AMZN", "META", "AVGO", "TSLA", "BRK-B",
    "JPM", "WMT", "LLY", "ORCL", "V", "MA", "NFLX", "XOM", "COST", "JNJ", "HD",
    "PG", "ABBV", "AMD", "PLTR", "BAC", "CVX", "KO", "CRM", "CSCO", "MRK",
    "UNH", "GE", "WFC", "IBM", "PM", "TMUS", "ABT", "INTU", "AXP", "MS", "GS",
    "NOW", "ISRG", "BX", "T", "VZ", "PEP", "RTX", "QCOM", "BKNG", "AMGN",
    "ADBE", "SPGI", "UBER", "CAT", "PFE", "INTC", "DIS", "MU", "TXN",
)

# Congelado na data do estudo (2026-07-12), resolvido a partir do MEGACAP_POOL
# por market cap do provedor. Fica explícito no código — e não escondido numa
# chamada de rede — para que o estudo seja reproduzível byte a byte mesmo quando
# o ranking mudar na semana que vem.
TODAYS_TOP20: tuple[str, ...] = (
    "NVDA",   # US$ 5,11 tri
    "AAPL",   # US$ 4,63 tri
    "GOOGL",  # US$ 4,36 tri
    "MSFT",   # US$ 2,86 tri
    "AMZN",   # US$ 2,64 tri
    "AVGO",   # US$ 1,90 tri
    "META",   # US$ 1,70 tri
    "TSLA",   # US$ 1,53 tri
    "MU",     # US$ 1,11 tri
    "BRK-B",  # US$ 1,07 tri
    "LLY",    # US$ 1,06 tri
    "AMD",    # US$ 0,91 tri
    "WMT",    # US$ 0,91 tri
    "JPM",    # US$ 0,90 tri
    "V",      # US$ 0,66 tri
    "JNJ",    # US$ 0,62 tri
    "XOM",    # US$ 0,58 tri
    "INTC",   # US$ 0,55 tri
    "CSCO",   # US$ 0,48 tri
    "MA",     # US$ 0,47 tri
)

# As 5 seguintes do ranking de 2005 (posições ~21-25). Servem ao teste de
# robustez de fronteira: se o veredito depender de qual nome estava em 20º
# contra 21º, ele não é um veredito, é um acidente.
NEXT5_END_2005: tuple[str, ...] = ("KO", "HD", "VZ", "MRK", "UPS")


@dataclass(frozen=True)
class Universe:
    key: str
    label: str
    tickers: tuple[str, ...]
    selection_note: str

    def __len__(self) -> int:
        return len(self.tickers)


PIT_2006 = Universe(
    key="pit2006",
    label="Point-in-time: top 20 do S&P 500 no fim de 2005",
    tickers=TOP20_END_2005,
    selection_note=(
        "Escolhido com a informação de 31/12/2005. Nenhuma retrospectiva: inclui "
        "Citigroup, Bank of America e AIG, os três nomes que a crise de 2008 "
        "destruiu. É o universo que um investidor de 2006 teria montado de fato."
    ),
)

HINDSIGHT_TODAY = Universe(
    key="today",
    label="Retrospectivo: top 20 do S&P 500 hoje (2026)",
    tickers=TODAYS_TOP20,
    selection_note=(
        "Escolhido com a informação de 2026 e testado a partir de 2006. Cada nome "
        "está aqui porque subiu — é a definição de viés de sobrevivência. Roda no "
        "estudo por ter sido o pedido original, e porque a distância entre ele e o "
        "universo point-in-time mede o viés em dólares."
    ),
)

BOUNDARY_2006 = Universe(
    key="pit2006_top25",
    label="Robustez de fronteira: top 25 do S&P 500 no fim de 2005",
    tickers=TOP20_END_2005 + NEXT5_END_2005,
    selection_note=(
        "O universo point-in-time estendido às posições 21-25. Existe só para "
        "checar se o veredito muda quando a linha de corte do ranking muda."
    ),
)

UNIVERSES: dict[str, Universe] = {
    u.key: u for u in (PIT_2006, HINDSIGHT_TODAY, BOUNDARY_2006)
}
