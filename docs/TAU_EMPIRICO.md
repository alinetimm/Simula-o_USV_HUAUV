# Tempo de correlação do ruído ambiente — medida direta por autocorrelação

Item 1, prioridade máxima, da fase que corrige a janela de amplitude
(`docs/DEGRAU_OU_RAMPA.md` já usa `gap=4,0s`/`W=6,12s`; este documento troca
só o `τ` usado em `docs/PODER_DO_TESTE.md`).

## 1. Por que o `τ` anterior era inadequado

`docs/PODER_DO_TESTE.md` (fase anterior) usava `τ = 1/f_pico`, com os picos de
FFT citados no docstring de `scripts/Validacao_2026.py`:

```
# As frequências foram determinadas via FFT da baseline pré-pouso,
# com picos dominantes em Roll (0.19, 0.70, 0.95 Hz) e Pitch
# (0.13, 0.19, 0.25 Hz).
```

"Baseline pré-pouso" é a janela quiescente antes do primeiro evento de
`00000180.BIN` — e `docs/ACHADOS_AUDITORIA.md` seção 8 já registra que essa
janela tem **apenas 8,7 s** e que não se deve fazer análise espectral em
janela menor que 60 s. Uma FFT sobre 8,7 s tem resolução em frequência de
`1/8,7 ≈ 0,115 Hz` — o próprio pico citado como "0,13 Hz" para pitch está a
uma distância da origem menor que a largura de um bin espectral. O `τ_pitch
= 7,69 s` derivado dali não é confiável.

## 2. Metodologia

Autocorrelação direta, não espectral, nos trechos **sem evento** mais longos
de `00000183.BIN` (434 s de duração, o log mais longo disponível). Eventos
(roll e pitch, `src/eventos.py:detectar_degraus`, ainda não modificado nesta
fase) definem os limites; cada trecho livre é encolhido por 10 s de cada lado
(gap + janela de amplitude, a mesma folga usada para excluir transiente de
evento) e só entra na estimativa se sobrar pelo menos 15 s.

| trecho livre (após folga de 10s) | duração |
|---|---|
| [512,2 , 553,0] | 40,8 s |
| [334,0 , 359,8] | 25,9 s |
| [414,1 , 437,5] | 23,4 s |
| [712,6 , 728,3] | 15,7 s |

**105,8 s totais**, mais de 12× a janela de 8,7 s usada antes — e sem o
problema de resolução espectral, porque a autocorrelação no domínio do tempo
não exige o mesmo comprimento mínimo que uma FFT para localizar um pico
estreito.

Para cada canal, a autocorrelação é estimada combinando (pooling) os quatro
trechos — cada um centrado em sua própria média antes do cálculo — dividida
pela variância combinada. Dois estimadores de `τ`, ambos pedidos:

- **`τ_e`**: atraso em que a autocorrelação cai a `1/e ≈ 0,368` (interpolação
  linear entre as duas amostras que cruzam o limiar).
- **`τ_int`**: integral da autocorrelação do atraso zero até o primeiro
  cruzamento de zero (escala de tempo integral, a quantidade que
  teoricamente entra no número de amostras efetivamente independentes).

## 3. Resultado

| canal | `σ` (mesmos trechos) | `τ_e` | `τ_int` | 1º cruzamento de zero |
|---|---|---|---|---|
| roll  | 0,364° | **2,590 s** | 2,042 s | 4,91 s |
| pitch | 0,571° | **2,934 s** | 2,367 s | 6,95 s |

Ambos os estimadores dão `τ` **substancialmente menor** que o valor anterior
baseado em FFT (`τ_roll=5,26s`, `τ_pitch=7,69s`) — cerca de metade. A
autocorrelação de ambos os canais não decai monotonicamente: sobe de novo
entre 0,5s e 1-2s antes de cair (`ρ_roll(0,5s)=0,52`, `ρ_roll(1s)=0,76`,
`ρ_roll(2s)=0,54`), consistente com oscilação amortecida de baixa frequência
sobreposta ao ruído branco de curto prazo — não um decaimento exponencial
puro, então os dois estimadores (`τ_e`, `τ_int`) não precisam concordar
exatamente, e não concordam (diferença de ~20-25%).

**Nota à parte, fora do escopo deste item**: `σ` medido nestes mesmos 105,8s
(0,364° roll, 0,571° pitch) também é menor que o `σ` registrado em
`docs/ACHADOS_AUDITORIA.md` seção 8 (0,520°/0,769°, da janela de 8,7s de
`00000180.BIN`). Isto não é usado neste documento — `docs/PODER_DO_TESTE.md`
abaixo mantém `σ` inalterado, porque o pedido desta fase é só sobre `τ`. Mas
é um indício de que o `σ` oficial também pode estar superestimado por
janela curta, na mesma direção do erro de `τ`. Registrado para decisão do
usuário, não aplicado.

## 4. Impacto em `docs/PODER_DO_TESTE.md` — piso de discriminação recalculado

`delta_min = k·σ·√(2τ/W)`, `σ` inalterado (0,520°/0,769°), `k=3` (o mesmo
limiar de SNR usado em `docs/DEGRAU_OU_RAMPA.md`):

| `τ` usado | W | piso roll | roll previsto 2,12° | piso pitch | pitch previsto 1,85° |
|---|---|---|---|---|---|
| `τ_e` (novo) | 6 s  | 1,449° | DISCRIMINÁVEL | 2,281° | não discriminável |
| `τ_e` (novo) | 12 s | 1,025° | DISCRIMINÁVEL | **1,613°** | **DISCRIMINÁVEL** |
| `τ_int` (novo) | 6 s  | 1,287° | DISCRIMINÁVEL | 2,049° | não discriminável |
| `τ_int` (novo) | 12 s | 0,910° | DISCRIMINÁVEL | **1,449°** | **DISCRIMINÁVEL** |
| `τ_FFT` (antigo, invalidado) | 12 s | 1,461° | DISCRIMINÁVEL | 2,612° | não discriminável |

**O piso de discriminação do pitch em `W=12s` cai abaixo de 1,85° com os dois
estimadores empíricos de `τ`** (1,613° com `τ_e`, 1,449° com `τ_int` — contra
2,612° com o `τ` antigo, invalidado). **O veredito muda.**

## 5. Isto NÃO revalida os três eventos centrais de pitch automaticamente

Duas ressalvas, por isso este documento para aqui em vez de seguir para os
itens 2-7:

1. **O piso caiu em `W=12s`, não em `W=6s`.** Em `W=6s` (a janela que passa a
   ser a única usada para amplitude, item 2 desta fase, e um dos dois pontos
   usados no teste de discriminação), o piso de pitch continua acima do
   previsto (2,281° com `τ_e`, 2,049° com `τ_int`, ambos > 1,85°) — pitch
   continua **não discriminável na janela de amplitude com o teste atual**.
   `W=12s` é só a janela de discriminação degrau-vs-rampa
   (`docs/DEGRAU_OU_RAMPA.md`), explicitamente **não** validada como janela
   de amplitude (mistura deriva de yaw, seção 8 do documento-fonte). O fato
   de o piso teórico cair abaixo do previsto em `W=12s` diz que **a física
   permitiria**, em princípio, discriminar o degrau de pitch com uma janela
   larga o bastante — não que os eventos medidos hoje, na janela que vai ser
   usada para reportar amplitude, cruzam esse piso.
2. **O teste de classificação por evento em `docs/DEGRAU_OU_RAMPA.md`
   (`SNR = |delta(W=6)|/σ`) nunca dependeu de `τ`** — é uma razão simples
   entre o delta medido e o desvio-padrão bruto do canal, não a incerteza
   propriamente propagada `SE(delta)`. Ou seja, a classificação
   INDISCRIMINAVEL dos três eventos centrais de pitch (SNR 0,8 a 1,0) não
   muda com este documento — o que muda é só a conclusão teórica de
   "por que", não o veredito empírico por evento.

**Resumindo o que muda e o que não muda:** a alegação anterior de que pitch é
"indiscriminável por natureza, em qualquer largura de janela, mesmo em
princípio" **não se sustenta mais** — com `τ` medido corretamente, há uma
janela (12s) em que o degrau de pitch previsto teoricamente cruza o piso de
ruído. Isso significa que a conclusão do item 4 da fase anterior precisa ser
reformulada: pitch não é impossível de discriminar por construção; ele
**não é discriminável na janela de amplitude escolhida (W=6s, a única válida
para reportar amplitude sem contaminação de deriva)**, o que é uma afirmação
mais fraca e mais específica. Isso pode ter consequência para a seção 1 do
README (item 6 desta fase) e merece decisão do usuário antes de eu prosseguir
para os itens 2-7 — que dependiam da leitura anterior.

## 6. Reprodutibilidade

Script ad-hoc, não versionado nesta fase (mesma razão dos scripts anteriores
de diagnóstico — fase restrita, aguardando aprovação para promover a lógica a
um módulo do repositório):

```python
BUFFER = 10.0   # s de folga em torno de cada evento (gap+W da janela de amplitude)
MIN_SEG = 15.0  # s minimo para entrar na estimativa

def segmentos_livres(t, all_tc, buffer=BUFFER, min_seg=MIN_SEG):
    bounds = [t[0]] + sorted(all_tc) + [t[-1]]
    segs = []
    for i in range(len(bounds) - 1):
        a, b = bounds[i] + buffer, bounds[i + 1] - buffer
        if b - a >= min_seg:
            segs.append((a, b))
    return sorted(segs, key=lambda s: -(s[1] - s[0]))

def acf_pooled(t, sig, segs, max_lag_s=20.0):
    dt = np.median(np.diff(t))
    max_lag = int(max_lag_s / dt)
    num = np.zeros(max_lag + 1); den_pairs = np.zeros(max_lag + 1)
    var_sum, var_n = 0.0, 0
    for a, b in segs:
        x = sig[(t >= a) & (t < b)] 
        x = x - x.mean()
        var_sum += np.sum(x**2); var_n += len(x)
    var = var_sum / var_n
    for a, b in segs:
        x = sig[(t >= a) & (t < b)]; x = x - x.mean(); n = len(x)
        for k in range(0, min(max_lag, n-1) + 1):
            num[k] += np.sum(x[:n-k] * x[k:n])
            den_pairs[k] += (n - k)
    rho = num / den_pairs / var
    return np.arange(max_lag+1) * dt, rho

# tau_e: interpolar o atraso onde rho cruza 1/e
# tau_int: trapezio de rho[0:i_zero+1] onde i_zero eh o 1o indice com rho<=0
```

Eventos vêm de `src/eventos.py:detectar_degraus` (não modificado). Log usado:
`data/raw/00000183.BIN` (não alterado — leitura).
