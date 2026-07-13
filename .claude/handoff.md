# Handoff — de onde parei

> **Propósito:** este arquivo serve para que um chat NOVO saiba com precisão "de onde eu parei",
> de forma relativamente detalhada. É o PRIMEIRO arquivo que a próxima sessão lê.
> Mantenha-o vivo e específico — detalhado o bastante para retomar sem reconstruir o raciocínio.

**Última atualização:** 2026-07-12 — v1.0 entregue e publicada.

## Onde parei

Projeto **concluído e publicado**: https://github.com/pedrobraiti/constant-dollar-rebalancing
(branch `master`, tag `v1.0.0`). Pipeline roda ponta a ponta em ~2 min (`python main.py`), 33 testes
verdes, 16 figuras, PDF de ~12 páginas, README completo com todos os números conferidos contra o
pipeline.

Não há trabalho em aberto. As próximas ideias (todas opcionais) estão em `.claude/todo.md`.

## Contexto mental

O pedido era backtestar a regra "US$ 100 em cada ação; a cada 1% de queda, compra US$ 1", nas top 20
do S&P, ~20 anos. O insight que organizou o estudo inteiro apareceu antes da primeira linha de código:
**uma posição de US$ 100 que cai 1% vale US$ 99, e comprar US$ 1 a devolve a exatos US$ 100** — ou
seja, a regra é *constant-dollar rebalancing*, tem nome na literatura (Perold & Sharpe 1988) e tem
forma fechada:

```
P&L = K · Σ(retornos simples) = K · [ ln(P_T/P_0) + ½·RV ]
```

A regra ganha a **soma aritmética**; o buy & hold ganha o **produto geométrico**. O bônus de
rebalanceamento (+½·RV) é REAL — é o termo do variance swap — mas só devolve o que a variância tirou.
Não compõe. Isso é o estudo inteiro.

**Números finais (universo point-in-time, US$ 6.000 comprometidos, 2006→2026):**
- Buy & hold 100% investido: **US$ 41.088** (9,85% a.a.)
- Constant-dollar (a regra literal): **US$ 13.802** (4,15% a.a.)
- No universo de hoje: US$ 19.128 contra US$ 603.600 — a regra capturou **3,2%**

**Duas correções salvaram o estudo de publicar mentira** (as duas estão em `decisions.md`):
1. Na 1ª rodada, `daily_drop` (9,77%) parecia BATER o buy & hold (5,91%). Era falso: aquele buy & hold
   tinha 2/3 do dinheiro em caixa (33% investido) e o `daily_drop` termina 95% investido. Contra um
   **espelho estático de mesma exposição média**, TODAS as regras perdem. Se eu tivesse parado antes
   dessa checagem, o README diria o contrário do que é verdade.
2. O teste da identidade dava 23,7% de erro máximo — em AIG, C e BAC. Eram os nomes que **zeram o
   caixa**: o motor não conseguia seguir a regra. Com caixa livre, erro mediano cai a 1,4%.

**Achado que contraria a intuição (e o meu próprio prior):** o spread NÃO mata a estratégia. De 0 a 50
bps, ela perde só 0,12 pp de CAGR — as ordens são de US$ 1-5. O estudo diz isso explicitamente em vez
de usar a crítica fácil. O que mata é a **corretagem fixa** (US$ 1/ordem → CAGR −5,96%) e o fato de
que ordens de US$ 1 exigem ações fracionárias, inexistentes no varejo americano antes de ~2019.

**O detalhe que mais gosto:** a regra vence em exatamente 3 dos 40 nomes — C, BAC e AIG. A AIG deu
lucro porque o preço nunca chegou a zero, e ele nunca chegou a zero porque o Tesouro americano
injetou US$ 182 bi. O melhor trade da estratégia em 20 anos é, literalmente, política fiscal.

## Próximo passo concreto

Nenhum obrigatório — o projeto está entregue. Se for retomar, a coisa de maior valor é o primeiro item
do `todo.md`: um universo **com dados de delisting** (base paga), que permitiria observar falências
REAIS em vez de simulá-las no Monte Carlo. É a maior limitação estrutural do estudo, e está declarada
como tal no README.

## Em aberto / armadilhas

- **Não relaxar o benchmark de exposição casada.** Ele é o que separa este estudo de um backtest
  amador. Qualquer variante nova que "bata o buy & hold" deve ser checada contra o espelho estático
  ANTES de qualquer comemoração — a primeira rodada já provou que a armadilha é fácil de cair.
- `data/cache/` é git-ignored (reproduzível). `output/figures/`, `output/RESULTS.md` e o PDF **SÃO**
  versionados — necessário para o README renderizar no GitHub. O `output/study.pkl` é ignorado.
- `text.parse_math = False` no matplotlib é obrigatório (os rótulos têm cifrões). Efeito colateral: os
  eixos log precisam de `FuncFormatter` explícito, senão vazam `$\mathdefault{10^{1}}$` nos ticks.
- O universo de 2005 é hardcoded a partir de rankings contemporâneos (FT Global 500). A pertinência ao
  top 20 é o que importa (a carteira é equal-weight), não a ordem exata — e há um teste de robustez de
  fronteira (`pit2006_top25`) que confirma que o veredito não muda.
- O console do Windows abre em cp1252; `terminal.py` sobe para UTF-8 e cai para ASCII se não der.

## Como retomar rápido

- venv: `& ".venv\Scripts\Activate.ps1"` (se bloquear: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)
- `pytest -q` → 33 passing, offline, ~0,7 s.
- `python main.py` → estudo + figuras + PDF + scorecard (~2 min; primeira vez baixa os dados).
- Resultados: `output/RESULTS.md` (todas as tabelas) e `output/figures/`. Veredito em 30 linhas:
  `python scripts/build_report.py` imprime o scorecard.
- A matemática toda mora em `src/constdollar/theory/decomposition.py` — é o arquivo para ler primeiro.
