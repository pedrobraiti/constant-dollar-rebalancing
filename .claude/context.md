# Contexto do projeto

> Camada **estável** da memória: o que o projeto é e suas características macro. Muda devagar.
> O detalhe volátil de "de onde parei" fica no `handoff.md`; as tarefas, no `todo.md`;
> as decisões com o porquê, no `decisions.md`.

**Nome:** constant-dollar-rebalancing
**Descrição:** Estudo de backtesting honesto da regra "US$ 100 em cada ação; a cada 1% de queda,
compra US$ 1" — que se revela ser rebalanceamento a dólar constante, tem forma fechada, e troca
juro composto por juro simples.
**Stack:** Python 3.12, pandas, numpy, scipy, yfinance, matplotlib, reportlab, pyyaml, pytest.

## Visão geral

O pedido original foi "backtestar a regra do cara do vídeo: US$ 100 em cada ação das top 20 do S&P,
e a cada 1% que cai, compra US$ 1". O achado central do estudo é que essa regra **tem nome e tem
solução analítica**: é *constant-dollar rebalancing* (a estratégia côncava extrema de Perold & Sharpe,
1988), e seu P&L é exatamente `K · Σ(retornos simples)` = `K · [ln(P_T/P_0) + ½·RV]`.

Disso decorre tudo: a regra ganha a **soma aritmética** dos retornos enquanto o buy & hold ganha o
**produto geométrico**. O bônus de rebalanceamento (+½·RV) é real — é o mesmo termo que precifica um
variance swap — mas ele só devolve o que a variância tirou. Não compõe. Em 20 anos, linear contra
exponencial não é disputa.

O objetivo nunca foi "achar dinheiro". Foi o veredito honesto, no mesmo padrão dos outros backtests
da casa (expectancy-backtester, gold11-premium-arbitrage, capital-asset-pricing-model,
volume-profile-trading): a regra é elegante, intuitiva e **errada**, e o estudo diz exatamente por quê,
com a matemática registrada ANTES do backtest e conferida contra o motor.

Três decisões metodológicas carregam o estudo e o separam de um backtest amador:

1. **Dois universos** (top 20 de hoje vs. top 20 do fim de 2005). A distância entre eles não é uma
   ressalva — é o viés de sobrevivência **medido** (infla o buy & hold 10,8× e a regra só 1,39×).
2. **Benchmark de exposição casada.** As variantes acumuladoras parecem ganhar do buy & hold; elas só
   estão mais investidas (95% contra 33%). Contra um espelho estático de mesma exposição média, TODAS
   perdem. Sem essa coluna, o estudo teria publicado uma mentira.
3. **Caixa finito, no denominador.** O caixa que sustenta as compras na queda é capital comprometido.
   AIG e Citigroup zeraram o caixa em fev/mar de 2009 — o fundo da crise.

## Fase atual

Entregue (v1.0): pipeline completo, 33 testes verdes, 16 figuras, PDF e README publicados no GitHub
com tag `v1.0.0`. Veredito: **a regra não bate simplesmente comprar as ações**, e o conserto é ancorar
numa *fração* do patrimônio (constant-mix / Shannon's demon), não num *número de dólares*.

## Restrições e bloqueios de longo prazo

- **Falências não aparecem no histórico.** O universo point-in-time de 2005 não teve nenhum zero — a
  AIG só sobreviveu por um resgate de US$ 182 bi do Tesouro. O risco de cauda da regra (perda ILIMITADA,
  porque ela compra até o fim) só existe no Monte Carlo com hazard de falência. É a maior limitação
  estrutural do estudo e está declarada no README.
- **Delistadas não estão no yfinance.** O universo de 2005 sobrevive a isso porque as 20 maiores
  daquele ano ainda são listadas (com grupamento e diluição capturados pelo preço ajustado). Um
  universo mais amplo (S&P 500 inteiro) exigiria base paga com dados de delisting.
- yfinance usa endpoints não-oficiais do Yahoo (podem quebrar sem aviso) — tratado com retry + cache.
- Estudo educacional; não é recomendação de investimento.
