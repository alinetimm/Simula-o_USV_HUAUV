# RASTREABILIDADE.md — Origem de cada número impresso/plotado por `Overlay_SimVsExp.py`

Todas as referências de linha das seções 1-5 são do arquivo `Overlay_SimVsExp.py` no commit
`12e6d5a`, quando o arquivo ainda estava na raiz do repositório (o mesmo texto existe, quase
idêntico, em `Validacao_2026.py`, que é notado onde relevante). Desde então o arquivo mudou de
caminho para `scripts/Overlay_SimVsExp.py` (`docs/DECISOES.md`, entrada de reestruturação) e
ganhou 2 linhas no bloco de configuração (`LOG_PATH`/`RESULTS_DIR`, mesma entrada) — os números de
linha abaixo estão desatualizados em +2 a partir da seção de configuração; a seção 6 usa os números
de linha atuais.

## 1. Números impressos no console

| Número impresso | Linha do `print` | Função | De onde vem o valor |
|---|---|---|---|
| `Status: ... nfev=...` | 389 | bloco `__main__` | Retorno de `scipy.integrate.solve_ivp` (linha 386-388), integrando `usv_dynamics` (linhas 164-187) de `t=0` a `T_END=15` (linha 94), estado inicial `zeros(12)`, método `DOP853`, `rtol=atol=1e-6`, `max_step=0.05`. |
| `Equilíbrio analítico (pousado): Roll=..., Pitch=...` | 397-399 | `__main__` | Fórmula fechada `arcsin(R_PAD[1]·m_HUAUV/(GM_T·m_usv))` e `arcsin(-R_PAD[0]·m_HUAUV/(GM_L·m_usv))` — **não vem da simulação numérica**, é o equilíbrio hidrostático analítico de um deslocamento pontual de massa (aproximação de ângulo pequeno de `GM_T·m·g·sin(φ)=y·m_HUAUV·g`), calculado direto das constantes `R_PAD` (linha 73), `m_HUAUV` (84), `GM_T` (80), `GM_L` (81), `m_usv` (76). |
| `Pouso (boot): {t_land_boot} [{src}]` | 307 | `print_report` | `exp['t_land_boot']`, vindo de `load_experimental` linha 278-282: se `T_LAND_BOOT is None` (linha 60, é `None` por padrão) chama `detect_event(tb, att[:,1])` (linhas 192-230) sobre o roll bruto do `.BIN`; senão usa o override manual. |
| `Bias removido: Roll=..., Pitch=...` | 308 | `print_report` | `mr['base']`, `mp['base']` — média do canal na janela `BASELINE_WIN=(-9,-1)` (linha 66) relativa a `t_land`, calculada em `measure_step` (linhas 240-243). |
| `degrau rápido exp = mr['step'] ± mr['step_std'] (janela ..., n=...)` | 310-311 | `print_report` | `measure_step` (linhas 232-249): média na janela `FAST_WIN=(2.0,7.0)` (linha 67) menos a média da baseline; `step_std`=desvio padrão na janela rápida; `n_fast`=nº de amostras nessa janela. |
| `degrau rápido sim = ... -> erro = ...` | 312-313 | `print_report` | `sim_roll_fast` calculado no `__main__` (linhas 393-396): média de `rad2deg(eta_sim[3])` na mesma janela `FAST_WIN`, deslocada para o tempo de simulação via `fw=(LAND_START+FAST_WIN[0], LAND_START+FAST_WIN[1])`. `eta_sim` vem de `sol.sol(t_sim)[:6,:]` (linha 390), i.e. reamostragem da solução do `solve_ivp` acima. |
| `GM_T implícito ... = implied_GM_T(mr['step'])` | 314-315 | `print_report` | `implied_GM_T` (linhas 251-254): fórmula fechada `(m_HUAUV·R_PAD[1])/(m_usv·sin(radianos(Δφ)))`, aplicada ao degrau **experimental** medido (`mr['step']`), não ao simulado. |
| `[!] DERIVA pós-pouso = ...°/s (nível tardio ...)` | 316-319 | `print_report` | `mr['drift_slope']` e `mr['late']`, de `measure_step`: `drift_slope` = coeficiente angular de `np.polyfit` de grau 1 do roll vs. tempo na janela `DRIFT_WIN=(5.0,45.0)` (linha 68, relativa a `t_land`); `late` = média nessa janela menos a média da baseline. Só impresso se `drift_slope` existir e `abs(drift_slope) > 0.01`. |
| Bloco PITCH (linhas 320-325) | 320-325 | `print_report` | Mesma lógica de `measure_step` aplicada ao canal `att[:,2]` (pitch). `inconclusive` (linha 321) = `abs(mp['step']) < PITCH_NOISE_K·mp['base_std']`, com `PITCH_NOISE_K=1.5` (linha 69) — **limiar arbitrário**, não derivado estatisticamente (ex.: não é um teste de hipótese formal com nível de significância; é um múltiplo fixo do desvio-padrão de baseline escolhido pelo autor). |
| Texto no rodapé do PDF (`fig.text`, linhas 361-366) | 359-366 | `plot_overlay` | **Recomputa** `sr`/`sp` (linhas 359-360) a partir de `eta_sim` na mesma janela `fw`, de forma **independente** de `sim_roll_fast`/`sim_pitch_fast` calculados no `__main__`. Nas condições atuais os dois cálculos são idênticos (mesma fórmula, mesma janela), mas são dois trechos de código separados — se um for editado sem o outro, os números do console e do PDF podem divergir silenciosamente. Ver observação abaixo. |

## 2. Faixa de GM_T (degrau rápido vs. deriva lenta)

O docstring (linhas 34-37) afirma: *"o degrau rápido (+2.9°) implica GM_T≈2.0 m; a deriva tardia
(~+5°) implica GM_T≈1.18 m (≈ atual)"*. Rodando o script no commit auditado:

- O degrau rápido medido é **+3.21°** (não +2.9° como no texto do docstring), o que via
  `implied_GM_T` (linha 251) dá **GM_T≈1.83 m** — o próprio `print_report` já imprime esse valor
  (linha 314), **1.83 m**, não 2.0 m.
- O nível tardio (`mr['late']`) medido é **+3.94°** (não +5° como no docstring). **Não existe
  nenhuma linha de código no script que calcule `implied_GM_T` sobre esse valor tardio** — o
  número "≈1.18 m" do docstring não é reproduzido por nenhum `print` nem variável do script atual;
  é apenas uma afirmação em comentário. Calculando manualmente com a mesma fórmula
  (`implied_GM_T(3.94)`), obtém-se **≈1.49 m**, não 1.18 m.
- Ou seja: **o docstring está desatualizado em relação ao comportamento atual do código** (os
  números de exemplo não batem com a saída real de nenhuma das duas pontas da faixa), e a ponta
  "deriva lenta" da faixa de GM_T não tem nenhum cálculo executável associado — é só prosa.
- `GM_T` efetivamente usado no modelo é **1.177 m** (linha 80), com o comentário
  *"ver relatório: degrau rápido sugere ~2.0 m (conv. modelo)"*. Note que **nenhum dos dois
  scripts principais realmente ajusta ou deriva `GM_T=1.177` a partir do log** — é uma constante
  fixa; o cálculo de `implied_GM_T` só serve para reportar a discrepância a posteriori (ver
  `AUDITORIA_ENTRADA.md`, seção de circularidade, para a análise completa da origem desse valor e
  a inconsistência entre scripts: `GM_T=0.603` em `Validacao_2026.py`/linha 20, `GM_T=0.65` em
  `Animation.py`/`Comparação_de_métodos.py`/`Simulação_completa.py`, `GM_T=1.177` só em
  `Overlay_SimVsExp.py`).

## 3. Janela `FAST_WIN` — definição e critério

- Definida na linha 67: `FAST_WIN = (2.0, 7.0)` — segundos relativos ao instante de pouso detectado,
  usada em `measure_step` (chamada nas linhas 285-286) e para posicionar a faixa verde no gráfico
  (`ax.axvspan(*fw, ...)`, linha 349).
- **Critério de definição**: é uma janela fixa, escolhida manualmente pelo autor com base na
  descrição textual do transiente no docstring (linhas 16-22): o roll "sobe rápido" nos primeiros
  segundos após o pouso e só depois começa a "derivar" lentamente por artefato de bancada. **Não há
  nenhum algoritmo no código que calcule os limites 2.0/7.0 s a partir dos dados** (ex.: não há
  detecção de constante de tempo, não há ponto de inflexão calculado, não há critério de
  variância). Os valores 2.0 e 7.0 são constantes literais — uma escolha de julgamento do
  analista, documentada apenas em prosa, não derivada por código. Isso é um grau de liberdade do
  pesquisador que afeta diretamente o número de erro reportado (o próprio autor reconhece isso
  implicitamente ao chamar a fase pousada de "NÃO um platô").

## 4. Instante de pouso detectado automaticamente

- Vem de `detect_event(tb, att[:,1], search=EVENT_SEARCH)` (linha 279), com `EVENT_SEARCH=None`
  (linha 63, varre o log inteiro) e parâmetros default `pre=8.0, post=5.0, gap=1.0, smooth=25`
  (assinatura da função, linha 192).
- Algoritmo (linhas 192-230): suaviza o sinal com média móvel de 25 amostras
  (`uniform_filter1d`), varre candidatos a cada 5 amostras (`cand[::5]`, ~0.1s de resolução,
  comentário linha 220) e escolhe o instante que maximiza `|mediana(pós) − mediana(pré)|`, exigindo
  ao menos 5 amostras em cada janela.
- Resultado no log auditado: **t=66.8 s**, Δroll=+3.23° (impresso na linha 307 via `src`
  montado na linha 280). Este é o mesmo valor reproduzido de forma independente em
  `INVENTARIO_LOGS.md` rodando uma cópia do detector fora do script principal.
- **Risco não tratado**: o detector escolhe o degrau de **maior amplitude absoluta** no log
  inteiro. Isso funciona neste log porque o pouso é de fato o maior degrau, mas o próprio
  `INVENTARIO_LOGS.md` mostra um evento de +43° em `00000183.BIN` que quase certamente não é um
  pouso (ver lá) — ou seja, o critério "maior degrau = evento de interesse" não é robusto a outros
  logs sem revisão manual, mesmo sendo o método correto para `00000180.BIN` especificamente.

## 5. Duplicação sim/exp entre console e gráfico

Como notado na tabela da seção 1, `sim_roll_fast`/`sim_pitch_fast` (linhas 395-396, usados no
console) e `sr`/`sp` (linhas 359-360, usados no rodapé do PDF) são **duas implementações
independentes da mesma conta**. Não há um bug hoje (os números batem), mas é uma duplicação de
lógica sem função única compartilhada — uma mudança futura na janela ou na forma de calcular a
média em um lugar e não no outro produziria números console/PDF divergentes sem nenhum aviso.
Não corrigido nesta fase (envolveria alterar a estrutura do código, fora do escopo de "correções
mínimas").

## 6. Reconciliação do degrau de roll: docstring "+2,9°" vs. saída real "+3,21°" (2026-07-26)

A seção 2 já tinha identificado que o docstring não bate com a saída de `measure_step`. Esta
entrada resolve a pergunta em aberto: **o docstring ficou obsoleto por uma mudança posterior, ou
nunca bateu?**

**Teste:** extraí o conteúdo de `Overlay_SimVsExp.py` exatamente como estava no commit `7d44c95`
(2026-06-18, "Atualizado algoritmo de validação" — o commit que escreveu tanto o texto "v2 —
auto-evento" do docstring quanto a lógica de `detect_event`/`measure_step` que hoje está em
`scripts/Overlay_SimVsExp.py`), rodei essa versão exata (só ajustando o caminho de leitura do
`.BIN`, sem tocar em `T_LAND_BOOT`, `EVENT_SEARCH`, `FAST_WIN`, `BASELINE_WIN` ou `DRIFT_WIN`, que
conferi como idênticos aos atuais) contra `data/raw/00000180.BIN`.

**Resultado:** `+3.21°` — o mesmo valor que a versão atual produz, não `+2.9°`.

**Conclusão:** o docstring nunca refletiu a saída real do próprio script, nem no commit que o
escreveu. Não é uma mudança de comportamento posterior tornando um texto antigo obsoleto — é uma
imprecisão presente desde a origem (provavelmente uma leitura aproximada do gráfico, escrita em
prosa, nunca sincronizada com o número exato que `measure_step` calcula). O mesmo vale para o
"~+5°" da deriva tardia (valor real: `+3.94°`, seção 2).

**Correção aplicada** (`scripts/Overlay_SimVsExp.py`, commit desta fase): as duas ocorrências dos
valores aproximados foram substituídas pelos valores reais medidos, e o texto que dizia
"GM_T≈1.18 m (≈ atual)" — que dependia do valor errado de "~+5°" e sugeria falsamente que a deriva
tardia bate com o `GM_T` do modelo — foi corrigido para "GM_T≈1.49 m", com nota explícita de que
nenhum dos dois GM_T implícitos (1.83 m do degrau rápido, 1.49 m da deriva) bate com o `GM_T=1.177`
usado no modelo, apontando para `docs/CIRCULARIDADE.md`.

| | Antes (impreciso, desde `7d44c95`) | Depois (medido) |
|---|---|---|
| Degrau rápido | "~+2.9°" | "+3.21°" |
| Nível de deriva tardia | "~+5°" | "+3.94°" |
| `GM_T` implícito (degrau rápido) | "≈2.0 m" | "≈1.83 m" |
| `GM_T` implícito (deriva) | "≈1.18 m (≈ atual)" | "≈1.49 m" (sem a alegação de bater com o atual) |

Linhas atuais (`scripts/Overlay_SimVsExp.py`, pós-correção): docstring linhas 16-17 e 35-37.
