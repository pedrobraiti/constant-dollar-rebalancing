# Instruções para o Claude neste projeto

## Memória persistente

Ao iniciar **qualquer** conversa neste projeto, antes de agir:
1. Leia `.claude/handoff.md` **PRIMEIRO** — é o ponteiro mais fresco: responde "de onde parei" com detalhe.
2. Leia `.claude/context.md` para o estado macro/estável do projeto.
3. Leia `.claude/todo.md` para saber o que está em progresso e o que vem a seguir.
4. Rode `git log --oneline -20` para ver atividade recente.
5. Se a tarefa tocar em área sensível/arquitetural, leia `.claude/decisions.md`.

### Manter o handoff vivo

O `.claude/handoff.md` é o que permite a **próxima sessão começar de onde esta parou**. Trate-o como documento vivo:
- Ao concluir qualquer passo significativo (não só no fim da sessão), atualize-o.
- Escreva com detalhe suficiente para um chat novo retomar sem reconstruir seu raciocínio: onde parou, o contexto mental, o próximo passo concreto e o que está em aberto.
- Atualize a data e **sobrescreva** o conteúdo antigo — ele reflete sempre o ESTADO ATUAL de "onde paramos", não é histórico append-only (esse papel é do git e do `decisions.md`).

## Disciplina do TODO

- O `.claude/todo.md` é **mandatório** e deve sempre refletir a realidade do projeto.
- Ao sair do planning mode (ou após planejar qualquer coisa com o usuário), atualize o TODO com tarefas e subtarefas granulares.
- Marque `[x]` a subtarefa **no mesmo commit** em que ela é concluída.
- Subtarefas devem ser pequenas e modulares — se uma não cabe em um commit, quebra em menores.

## Disciplina de commits

- Sempre que uma subtarefa do TODO for **concluída** (não trabalho intermediário), faça um commit.
- Use **Conventional Commits**: `feat:`, `fix:`, `refactor:`, `docs:`, `chore:`, `test:`, `style:`.
- Mensagens claras, no imperativo, descrevendo o **porquê** quando não óbvio.
- **Nunca** inclua `Co-Authored-By: Claude` nas mensagens de commit.
- Antes de cada commit, avalie e atualize **no mesmo commit** se necessário:
  - `.claude/handoff.md` (de onde parei — detalhado, refletindo o estado atual).
  - `.claude/todo.md` (marcar subtarefa concluída).
  - `.claude/context.md` (estado atual mudou?).
  - `.claude/decisions.md` (houve decisão arquitetural nova?).
  - `README.md` (mudou stack, dependências, forma de rodar? **algum número mudou?**).
  - `.env.example` (adicionou/removeu variável em `.env`? espelha aqui sem valores).

## Arquitetura

Seguir os padrões definidos em `~/.claude/rules/BEST_PRACTICES.md` (código profissional, modular,
testável; arquitetura escolhida conforme o projeto). O pipeline é unidirecional:

```
data/ → theory/ → engine/ → metrics/ → analysis/ → reporting/
```

A `theory/` vem antes da `engine/` de propósito: a forma fechada é uma **previsão registrada**. Se ela
e o simulador discordarem, um dos dois está errado — e saber disso vale mais do que publicar o número.

### Regras de ouro do backtest (não violar)

- **Sem lookahead:** sinal no fechamento de `t`, execução na abertura de `t+1`. Há um teste de
  causalidade (`test_o_futuro_nao_pode_mexer_no_passado`) que triplica os preços a partir do dia `k` e
  exige que tudo antes de `k` fique byte a byte idêntico. Ele roda em TODAS as regras.
- **Custos em toda ordem** (spread + slippage + corretagem), e ordem mínima respeitada.
- **Caixa é finito e entra no DENOMINADOR.** O caixa que sustenta as compras na queda é capital
  comprometido. Quando acaba, a compra é truncada e o dia vira ruína — nunca financiada por mágica.
- **Toda estratégia é comparada ao espelho de exposição casada.** Esta é a regra mais importante do
  projeto e a que mais gente esquece: uma estratégia que simplesmente investe MAIS dinheiro em ações
  parece genial num mercado que subiu. Se uma variante nova "bate o buy & hold", a primeira coisa a
  fazer é olhar a exposição média dela. A primeira rodada deste estudo caiu exatamente nessa armadilha.
- **Semente fixa** no Monte Carlo (reprodutibilidade).
- **Preços ajustados** (`auto_adjust=True`) — é o que faz AIG e Citigroup refletirem a experiência real
  do acionista (grupamento + diluição), e não a ilusão do preço pós-split.
- **Nenhum número do README é digitado à mão.** Todos saem do pipeline; `output/RESULTS.md` é gerado.
  Se um número mudar, o README muda no mesmo commit.

### Honestidade intelectual (o padrão da casa)

- Se uma crítica **conveniente** à estratégia não se sustentar nos dados, **dizer isso**. Neste estudo,
  a crítica "os custos comem tudo" é FALSA (o spread custa 0,12 pp de CAGR) — e o README declara isso
  explicitamente em vez de usar o argumento fácil. Chegar à conclusão certa pelo motivo errado é a pior
  categoria de erro num estudo que se vende como honesto.
- Se um teste falhar porque a **hipótese** estava errada (e não o código), o achado é a falha. Foi o que
  aconteceu com `test_perda_da_regra_e_ILIMITADA_no_colapso_rapido`.

## Autonomia

Neste projeto você tem autonomia ampliada — use com critério profissional (autonomia controlada, não automática).

### Subagentes
- Delegue buscas amplas e trabalho paralelo a subagentes para manter o contexto principal limpo: `Explore` para varreduras em muitos arquivos, `Plan` para desenhar implementação, `general-purpose` para tarefas multi-etapa.
- Use quando a tarefa exigir varrer bastante código, pesquisar em paralelo ou planejar algo não-trivial. Para tarefas simples, resolva direto.

### Agent crews
- Pode ativar múltiplos agentes em paralelo (agent crews) quando a **complexidade do projeto justificar**: várias frentes independentes, refactor grande, investigação ampla.
- Não use crews para trabalho simples — é custo e ruído desnecessários.

### Skills (find-skills)
- Quando perceber que uma capacidade especializada ajudaria (testing, design, deploy, um framework específico), **pesquise proativamente**: `npx skills find <query>` ou a skill `find-skills`.
- Você pode baixar e instalar skills úteis **sem pedir confirmação**, respeitando estas regras:
  - **Sempre LOCAL ao projeto, NUNCA global.** Instale com o projeto como diretório atual e **sem** o flag `-g`:
    ```bash
    npx skills add <owner/repo> --skill <nome> --copy -y
    ```
    Isso instala em `.claude/skills/` (versionado no git). O `--copy` evita symlink apontando pra fora do repo.
  - **Nunca** use `-g` / `--global`. (A documentação da própria `find-skills` sugere `-g` por padrão — **ignore isso aqui**: neste projeto é sempre local.)
  - Prefira fontes confiáveis (`anthropics`, `vercel-labs`, `microsoft`) e skills com volume de instalações relevante; desconfie de fontes obscuras.
  - Informe no resumo qual skill instalou e por quê — a skill entra no commit junto.
