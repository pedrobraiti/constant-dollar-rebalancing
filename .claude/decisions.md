# Decisões arquiteturais/técnicas

Registro de decisões com o "porquê". Append-only — não edita entradas antigas.

<!-- Formato:
## YYYY-MM-DD — Título curto da decisão
**Motivo:** por que foi decidido assim.
**Alternativas consideradas:** o que ficou de fora e por quê.
-->

## 2026-07-12 — Nome do repositório: constant-dollar-rebalancing
**Motivo:** segue a convenção descritiva em kebab-case dos outros repos da casa
(expectancy-backtester, gold11-premium-arbitrage, capital-asset-pricing-model,
volume-profile-trading). E, principalmente, nomeia o achado central: a regra do vídeo *é*
rebalanceamento a dólar constante — dizer isso no nome já entrega o insight.
**Alternativas consideradas:** `oposite-as` (nome da pasta local) — não significa nada;
`buy-the-dip-backtest` — descreve a intuição popular, não o que a coisa é; `dollar-per-percent` —
cativante mas não conecta o estudo à literatura (Perold & Sharpe).

## 2026-07-12 — Rodar DOIS universos, não um
**Motivo:** o pedido era "as top 20 do S&P hoje". Testar as vencedoras de hoje a partir de 2006 é
escolher a amostra sabendo o resultado — e ainda por cima contra uma regra que VENDE na alta, o que
enviesa contra ela. Rodar também o top 20 do fim de 2005 (point-in-time, com C, BAC e AIG dentro)
transforma o viés de sobrevivência de ressalva em **medida**: ele infla o buy & hold 10,8× e a regra
só 1,39×. Essa assimetria virou um dos achados mais fortes do estudo — o P&L da regra depende de
ln(R), e o log é quase cego para a diferença entre uma boa ação e uma lendária.
**Alternativas consideradas:** só o universo de hoje (o pedido literal) — teria produzido um número
espetacularmente ruim para a regra sem conseguir provar que não era artefato da seleção; só o
point-in-time — teria ignorado o pedido e perdido a medição do viés.

## 2026-07-12 — Implementar CINCO regras, não uma
**Motivo:** a frase "se cai 1%, compra US$ 1" é genuinamente ambígua. "Cai 1%" *em relação à âncora*
(recompõe para US$ 100, e simetricamente vende na alta) e *em relação ao dia anterior* (compra em todo
pregão negativo, nunca vende) são estratégias diferentes que divergem por uma ordem de magnitude.
Escolher uma e torcer seria chutar. Rodam-se as duas, mais `dip_only` (compra a queda, não poda o
vencedor) e `constant_mix` (Shannon's demon — o primo teoricamente correto, que serve de conclusão
construtiva).
**Alternativas consideradas:** perguntar ao usuário qual das leituras ele queria — mas ele pediu
explicitamente autonomia ("amadureça você mesmo"), e as duas leituras juntas contam uma história
melhor do que qualquer uma isolada.

## 2026-07-12 — Benchmark de exposição casada (a decisão que salvou o estudo)
**Motivo:** na primeira rodada, `daily_drop` deu 9,77% de CAGR contra 5,91% do buy & hold, e
`dip_only` 7,85%. Parecia que as variantes acumuladoras BATIAM o buy & hold — e teria sido fácil (e
falso) publicar isso. A causa real: o `buy_hold` daquela comparação tinha US$ 100 em ação e US$ 200
parados em caixa (33% investido), enquanto o `daily_drop` despeja o caixa em ações e termina 95%
investido. Num mercado que subiu, mais exposição ganha — isso não é edge, é uma aposta maior.
A correção foi dupla: (a) um benchmark de **buy & hold 100% investido** (o que uma pessoa de verdade
faria com os mesmos US$ 6.000), e (b) um **espelho estático por regra**, com a mesma exposição média e
zero negociação. Contra esses, TODAS as regras perdem. Sem essa correção, o estudo teria publicado um
artefato de alocação de capital como se fosse alfa.
**Alternativas consideradas:** comparar tudo contra o buy & hold com caixa (o espantalho) — teria
"provado" que a regra funciona; normalizar por volatilidade em vez de exposição — mais indireto e não
responde a pergunta que o leitor tem ("e se eu só comprasse as ações?").

## 2026-07-12 — Testar a identidade com caixa ILIMITADO
**Motivo:** o primeiro teste da forma fechada rodou com o caixa real (US$ 200/nome) e deu erro máximo
de 23,7% — justamente em AIG, C e BAC. Investigando: são os três nomes que **zeram o caixa**, e um
motor sem dinheiro não consegue seguir a regra. O teste estava medindo a ruína, não a teoria. Com
caixa livre, o erro mediano cai para 1,4% e a identidade se confirma.
**Alternativas consideradas:** relatar o erro de 23,7% como "erro da teoria" — seria errado e
esconderia que a causa é a restrição de caixa (que é assunto da seção de risco, não da aferição
matemática).

## 2026-07-12 — Não usar a crítica fácil dos custos
**Motivo:** a expectativa (minha, antes de rodar) era que ~45.000 ordens seriam devoradas por custos.
**A varredura mostrou que não**: de 0 a 50 bps de spread ida-e-volta, a regra perde só 0,12 pp de CAGR,
porque as ordens são de US$ 1-5. A crítica proporcional simplesmente não se sustenta, e o estudo diz
isso em voz alta em vez de usar o argumento conveniente. O custo que DE FATO mata é a corretagem FIXA
por ordem (a US$ 1/ordem o CAGR vai a −5,96%; a US$ 5, a conta é destruída) — somada ao fato de que
ordens de US$ 1 exigem ações fracionárias, que só chegaram ao varejo americano por volta de 2019.
Conclusão: a estratégia não era executável em 13 dos 20 anos testados.
**Alternativas consideradas:** publicar "os custos comem tudo" sem a varredura — seria a conclusão
certa pelo motivo errado, que é a pior categoria de erro num estudo que se vende como honesto.

## 2026-07-12 — Falência como espiral da morte, não salto para zero
**Motivo:** no Monte Carlo, modelar o default como um salto instantâneo do preço para zero seria
**generoso** com a estratégia: negaria a ela a chance de despejar caixa na queda o caminho inteiro —
que é exatamente o que ela faria. A espiral (≈1 ano de deriva brutal até o delisting) é a modelagem
realista e a desfavorável. O resultado: o pior caminho da regra termina em US$ 0 (perde ação E caixa)
contra US$ 281 do buy & hold (perde a ação, mantém o caixa).
**Alternativas consideradas:** salto para zero (mais simples, mas enviesado a favor); recuperação
parcial estocástica (mais realista ainda, mas adiciona um parâmetro sem mudar o veredito).

## 2026-07-12 — matplotlib com `text.parse_math = False`
**Motivo:** os rótulos do estudo são cheios de cifrões ("$1 a cada 1%", "$13.8k"). Com o parser de
mathtext ligado, o matplotlib lê o primeiro `$` como início de fórmula LaTeX e quebra a figura. As
poucas fórmulas de verdade saem em Unicode (μ, σ, ·, ₀). Efeito colateral: os formatadores padrão dos
eixos log passam a vazar LaTeX cru nos ticks — resolvido com `FuncFormatter` explícito e `LogLocator`
em 1-2-5.
**Alternativas consideradas:** escapar `\$` em cada rótulo — frágil, quebraria no primeiro rótulo novo
que alguém escrevesse sem lembrar.
