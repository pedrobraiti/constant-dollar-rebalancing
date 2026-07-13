# Brief — o backtest da regra "US$ 1 a cada 1% de queda"

Documento de origem do estudo. Registra o pedido como ele chegou, as ambiguidades
que ele continha, e as decisões tomadas para transformá-lo em algo testável.

---

## O pedido, como chegou

> "Vi um vídeo de um cara famoso explicando que ele tinha investido em umas 4.000
> ações diferentes dos Estados Unidos, e toda ação que caía N por cento, ele
> comprava daquela ação o quanto ela caiu. Tipo, se uma ação caiu 5%, ele comprava
> US$ 5. A ideia seria começar colocando US$ 100 em todas as ações, e aí cada
> percentual seria como US$ 1.
>
> Queria fazer um backtest disso. Pegar do S&P as top 20 ações de hoje, uns 20
> anos. Mas amadurece você mesmo — quero algo matematicamente recomendado e com
> as conclusões corretas."

---

## O que o pedido não decide (e o estudo teve de decidir)

### 1. "Caiu 1%" — em relação a quê?

A frase admite duas leituras, e elas **não são a mesma estratégia**:

- **(a) Em relação à âncora.** Uma posição de US$ 100 que cai 1% vale US$ 99;
  comprar US$ 1 a devolve a US$ 100. Iterando, mantém-se US$ 100 na ação para
  sempre. Simétrica: também vende US$ 1 a cada 1% de alta.
- **(b) Em relação ao dia anterior.** Todo pregão negativo dispara uma compra
  proporcional à queda daquele dia, e nunca se vende. A posição só cresce.

As duas cabem na mesma frase em português e divergem por uma ordem de magnitude
no resultado. **Decisão: rodar as duas**, mais duas variantes intermediárias, em
vez de escolher uma e torcer.

### 2. "As top 20 de hoje" — escolhidas quando?

Testar as 20 maiores de *hoje* a partir de *2006* é escolher a amostra sabendo o
resultado. Toda ação nessa lista está lá porque subiu; uma regra que vende na alta
é julgada, então, por um júri comprado.

**Decisão: dois universos.** O pedido original (top 20 de hoje) roda — e ao lado
dele roda o top 20 do fim de 2005, escolhido com a informação daquela data,
cadáveres inclusos. A diferença entre os dois deixa de ser uma ressalva no rodapé
e vira uma **medida** do viés de sobrevivência.

### 3. De onde sai o dinheiro para comprar na queda?

O pedido é silencioso sobre o caixa, e é aqui que quase todo backtest amador se
engana. Se a estratégia mantém US$ 100 na ação e compra mais quando cai, ela
precisa de uma reserva — e essa reserva é **capital comprometido**, ainda que
esteja parada. Ignorá-la infla o retorno por construção.

**Decisão:** o caixa é explícito (US$ 200 por nome, rendendo T-bill), finito
(quando acaba, a regra não compra — e isso é registrado como ruína), e entra no
**denominador de todo retorno**, inclusive o do benchmark.

### 4. Contra o que a regra deve ser comparada?

Contra um buy & hold que também deixou 2/3 do dinheiro em caixa? Isso seria um
espantalho — e é o erro que faz as variantes acumuladoras parecerem geniais.

**Decisão:** o benchmark principal é o que uma pessoa de verdade faria com o mesmo
dinheiro: **comprar as 20 ações com todo o capital e ir embora**. Além dele, cada
regra é comparada a um espelho estático com a *mesma exposição média* — para
separar "a regra é boa?" de "essa exposição foi boa?".

---

## Regras de ouro (não violar)

- **Sem lookahead.** Sinal no fechamento de `t`, execução na abertura de `t+1`.
  Testado por causalidade: mexer no futuro não pode alterar o passado.
- **Custos em toda ordem** — spread, slippage e corretagem.
- **Caixa finito e explícito**, contado no denominador.
- **Preços ajustados**, para que AIG e Citigroup reflitam a experiência real do
  acionista (grupamentos e diluição incluídos), e não a ilusão do preço pós-split.
- **Semente fixa** no Monte Carlo.
- **A teoria antes do backtest.** A forma fechada é uma previsão registrada; se
  ela e o simulador discordarem, um dos dois está errado, e isso vale mais do que
  o número bonito.

---

## O que se espera aprender (registrado *antes* de rodar)

Hipótese: a regra é uma implementação de **rebalanceamento a dólar constante**,
e por isso deve render o **log-retorno mais metade da variância realizada**. Se
isso estiver certo, ela troca juro composto por juro simples, e deve perder feio
para o buy & hold em qualquer ação que componha — vencendo só onde a volatilidade
é alta e o preço não vai a lugar nenhum.

*(Registrado antes da primeira linha de simulação. O que aconteceu depois está no
README.)*
