# TODO

Plano vivo do projeto. Tarefas e subtarefas, marcadas conforme concluídas.

## Em progresso

<vazio — v1.0 entregue: estudo completo, 33 testes, 16 figuras, PDF, README e GitHub com tag v1.0.0>

## Próximas (refinamentos opcionais)

- [ ] Universo amplo (S&P 500 inteiro, point-in-time) — exige base paga com dados de **delisting**;
      o yfinance não tem as mortas. É o que permitiria observar falências REAIS em vez de simulá-las.
- [ ] Rebalanceamento por banda + limite de perda por nome (stop na âncora) — a única variante que
      poderia domar a cauda esquerda sem matar o bônus de volatilidade. Vale medir.
- [ ] Bootstrap de blocos nos retornos reais (em vez de GBM) no Monte Carlo — preservaria os clusters
      de volatilidade e as caudas gordas, que o GBM subestima justamente no cenário que importa.
- [ ] Versão do estudo com aporte periódico (a regra provavelmente muda de cara com fluxo novo).

## Concluído

- [x] Setup inicial do projeto (.claude/, CLAUDE.md, git, .gitignore, .gitattributes, .editorconfig)
- [x] Scaffold do pacote (`pyproject.toml`, `requirements.txt`, `config.yaml`, `src/constdollar/`)
- [x] Camada `data/`: os dois universos (point-in-time 2005 e retrospectivo 2026) + loader yfinance
      com cache Parquet e taxa livre de risco (^IRX)
- [x] Camada `theory/`: a forma fechada `K·Σ(retornos simples) = K·[ln R + ½·RV]`, a fronteira de
      breakeven `σ* = √(2(R−1−ln R)/T)` e a divergência do caixa `K·ln(P₀/P_min)`
- [x] Camada `engine/`: as 5 regras, custos, execução em t+1, lotes FIFO para imposto, caixa finito
      com ruína registrada
- [x] Camada `metrics/`: ficha de desempenho + benchmark 100% investido + espelho de exposição casada
- [x] Camada `analysis/`: varreduras (spread, corretagem, banda, caixa, imposto), viés de
      sobrevivência e Monte Carlo com espiral da morte por falência
- [x] Camada `reporting/`: estilo, 16 figuras, PDF técnico, scorecard de terminal, RESULTS.md
- [x] Scripts `run_study.py` / `build_report.py` + `main.py` ponta a ponta
- [x] Suíte de testes (33): causalidade anti-lookahead, identidade exata, ruína, benchmarks, MC
- [x] **Correção crítica:** benchmark de exposição casada — a primeira rodada sugeria que as variantes
      acumuladoras batiam o buy & hold; era exposição, não alfa
- [x] **Correção crítica:** teste da identidade com caixa livre (o erro de 23,7% era a ruína de
      AIG/C, não erro da teoria)
- [x] **Achado inesperado:** o spread NÃO mata a estratégia (0,12 pp de CAGR em 50 bps). O que mata é
      a corretagem fixa — e as ações fracionárias, que não existiam antes de ~2019
- [x] README com os resultados reais, o veredito honesto e a conclusão construtiva (constant-mix)
- [x] BACKTEST_BRIEF.md (o pedido original, suas ambiguidades e as decisões tomadas)
- [x] Publicar no GitHub (repo público constant-dollar-rebalancing) + tag v1.0.0 + release
