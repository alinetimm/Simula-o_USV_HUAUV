# Poder do teste degrau-vs-rampa: menor degrau discriminável por canal

**Revisão 2 (2026-07-28)**: `τ` trocado do estimador espectral inválido (`1/f_pico`, FFT sobre janela de 8,7s — ver `docs/TAU_EMPIRICO.md`) para os dois estimadores por autocorrelação direta medidos em 105,8s de trechos sem evento de `00000183.BIN`: `τ_e` (autocorrelação cai a `1/e`) e `τ_int` (integral da autocorrelação até o primeiro cruzamento de zero). **O veredito de pitch muda em `W=12s`** — ver seção 3. Este documento não altera `src/eventos.py`, a tabela nem as figuras.

Responde: dado o nível de ruído ambiente medido e a correlação temporal desse ruído, qual é o menor degrau que o teste de largura de janela (`docs/DEGRAU_OU_RAMPA.md`) consegue efetivamente discriminar em cada canal?

## 1. Modelo

O delta medido é a diferença entre a mediana de uma janela "depois" e a mediana de uma janela "antes", cada uma de largura `W`. Sob a hipótese nula (nenhum degrau real, só oscilação ambiente), esse delta tem média zero e uma incerteza que depende de quanto a série está correlacionada no tempo — amostras vizinhas não são observações independentes.

Modelando o ruído ambiente como um processo com tempo de correlação efetivo `τ`, o número de amostras **independentes** dentro de uma janela de largura `W` é `~ W/τ`, não o número de amostras brutas. A incerteza da mediana de uma janela com `W/τ` amostras independentes de desvio-padrão `σ` escala como `σ/√(W/τ) = σ√(τ/W)`. O delta é a diferença de duas medianas assim (janela antes e depois, estatisticamente independentes uma da outra porque estão separadas pelo `gap`), então:

```
SE(delta) = σ · √(2τ/W)
```

Um degrau só é discriminável de ruído com confiança `k` (em desvios-padrão) se sua magnitude excede `k · SE(delta)`. Este documento usa `k=2` (nível permissivo, ~95%) e `k=3`, o mesmo limiar de SNR usado em `docs/DEGRAU_OU_RAMPA.md` para a categoria INDISCRIMINAVEL.

### Insumos

| Canal | σ (seção 8, ACHADOS — **inalterado nesta revisão**) | τ_e (novo, `docs/TAU_EMPIRICO.md`) | τ_int (novo, idem) | τ antigo (FFT, invalidado) |
|---|---|---|---|---|
| roll  | 0,520° | 2,590 s | 2,042 s | 5,26 s |
| pitch | 0,769° | 2,934 s | 2,367 s | 7,69 s |

Degrau previsto por `src/predicao.py` (seção 5, ACHADOS): roll = 2,12°, pitch = 1,85°.

## 2. Menor degrau discriminável por largura de janela

`delta_min = k · σ · √(2τ/W)`. As duas tabelas abaixo usam `τ_e` e `τ_int` — os dois estimadores medidos em `docs/TAU_EMPIRICO.md` — lado a lado, para que a conclusão não dependa da escolha entre eles.

**Com `τ_e`:**

| k | W | SE_roll | delta_min_roll | roll previsto 2,12° | SE_pitch | delta_min_pitch | pitch previsto 1,85° |
|---|---|---|---|---|---|---|---|
| 2 | 3 s  | 0,683 | 1,367 | DISCRIMINÁVEL | 1,076 | 2,151 | não discriminável |
| 2 | 6 s  | 0,483 | 0,966 | DISCRIMINÁVEL | 0,760 | 1,521 | DISCRIMINÁVEL |
| 2 | 12 s | 0,342 | 0,683 | DISCRIMINÁVEL | 0,538 | 1,076 | DISCRIMINÁVEL |
| 3 | 3 s  | 0,683 | 2,050 | DISCRIMINÁVEL | 1,076 | 3,227 | não discriminável |
| 3 | 6 s  | 0,483 | 1,449 | DISCRIMINÁVEL | 0,760 | 2,281 | não discriminável |
| 3 | 12 s | 0,342 | 1,025 | DISCRIMINÁVEL | 0,538 | **1,613** | **DISCRIMINÁVEL** |

**Com `τ_int`:**

| k | W | SE_roll | delta_min_roll | roll previsto 2,12° | SE_pitch | delta_min_pitch | pitch previsto 1,85° |
|---|---|---|---|---|---|---|---|
| 2 | 3 s  | 0,607 | 1,213 | DISCRIMINÁVEL | 0,966 | 1,932 | não discriminável |
| 2 | 6 s  | 0,429 | 0,858 | DISCRIMINÁVEL | 0,683 | 1,366 | DISCRIMINÁVEL |
| 2 | 12 s | 0,303 | 0,607 | DISCRIMINÁVEL | 0,483 | 0,966 | DISCRIMINÁVEL |
| 3 | 3 s  | 0,607 | 1,820 | DISCRIMINÁVEL | 0,966 | 2,898 | não discriminável |
| 3 | 6 s  | 0,429 | 1,287 | DISCRIMINÁVEL | 0,683 | 2,049 | não discriminável |
| 3 | 12 s | 0,303 | 0,910 | DISCRIMINÁVEL | 0,483 | **1,449** | **DISCRIMINÁVEL** |

SNR teórico (previsto/SE), `k=3`, os dois `τ`:

| W | SNR_roll (τ_e) | SNR_pitch (τ_e) | SNR_roll (τ_int) | SNR_pitch (τ_int) |
|---|---|---|---|---|
| 3 s  | 3,10 | 1,72 | 3,49 | 1,92 |
| 6 s  | 4,39 | 2,43 | 4,94 | 2,71 |
| 12 s | 6,21 | **3,44** | 6,99 | **3,83** |

## 3. Leitura — o veredito de pitch muda

**Roll** continua discriminável em toda largura testada, com folga maior que antes (SNR teórico em `W=12s` sobe de 4,35 para 6,2-7,0) — o `τ` menor reduz a incerteza da mediana em qualquer janela, o que ajuda os dois canais.

**Pitch muda de "nunca discriminável" para "discriminável em `W=12s`, não-discriminável em `W=6s`" — com os dois estimadores de `τ`.** Em `W=12s`, `k=3`, o piso cai de 2,612° (τ antigo) para 1,613° (τ_e) ou 1,449° (τ_int), **abaixo** do degrau de pitch previsto (1,85°). O SNR teórico em `W=12s` passa de 2,12 (τ antigo, abaixo do limiar 3) para 3,44-3,83 (acima do limiar), com os dois estimadores concordando na direção da mudança.

Em `W=6s` — a única janela que passa a valer para amplitude, dado que `W=12s` mistura deriva de yaw pós-evento (`docs/ACHADOS_AUDITORIA.md` seção 8: 17° de excursão em `DRIFT_WIN` contra 3° em `FAST_WIN`) — o piso de pitch continua acima do previsto (2,281° com τ_e, 2,049° com τ_int), então pitch **continua não discriminável na janela que efetivamente mede amplitude**.

**A alegação anterior — "pitch é indiscriminável por construção, em qualquer largura de janela testada, mesmo em princípio" — não se sustenta mais.** A leitura correta agora é mais restrita: o degrau de pitch previsto **teria** sinal suficiente para emergir do ruído numa janela larga o bastante (12s), mas essa janela é justamente a que foi excluída como fonte de amplitude porque mistura deriva. Não há, hoje, uma janela que seja simultaneamente (a) livre de deriva de yaw e (b) larga o bastante para o piso de pitch cruzar 1,85°. Isso é uma tensão genuína entre os dois requisitos, não uma resposta limpa em nenhuma direção — e é diferente de dizer que o teste não tem poder nenhum para pitch.

**Nota**: a classificação empírica por evento em `docs/DEGRAU_OU_RAMPA.md` (`SNR = |delta(W=6)|/σ`, os três eventos centrais de pitch em 0,8-1,0) **não muda** com este documento — aquele teste usa `σ` bruto, não `SE(delta)` propagado por `τ`, e não dependia do `τ` antigo nem depende do novo. O que muda é só a interpretação teórica de "por que" o teste não teve poder nestes eventos — de "impossível em princípio" para "possível em princípio numa janela que não é a que se está usando".

## 4. Consequência não resolvida aqui

Este documento para neste ponto, conforme a instrução da fase: o piso de pitch caiu abaixo de 1,85° (em `W=12s`), então o veredito de pitch mudou e precisa de decisão do usuário antes de qualquer redação de README ou regeneração de tabela — em particular, se a exclusão de pitch do escopo validado (seção 1 do README, pendente no item 6 desta mesma fase) ainda é a leitura certa, ou se pitch merece uma reavaliação com outro desenho de teste (ex.: `SE(delta)` propagado por `τ` em vez de `σ` bruto na classificação por evento, o que tornaria o critério de INDISCRIMINAVEL menos conservador para os dois canais, não só pitch).

## 5. Reprodutibilidade

Cálculo gerado por script Python ad-hoc (fórmula acima), rodado interativamente nesta sessão — mesmo status dos documentos anteriores desta linha de trabalho (fase restrita a documentos de diagnóstico).

```python
import numpy as np

sigma_roll, sigma_pitch = 0.520, 0.769
pred_roll, pred_pitch = 2.12, 1.85
Ws = [3.0, 6.0, 12.0]
taus = {
    "tau_e":   dict(roll=2.590, pitch=2.934),   # docs/TAU_EMPIRICO.md
    "tau_int": dict(roll=2.042, pitch=2.367),
}
for nome, tv in taus.items():
    for k in [2, 3]:
        for W in Ws:
            se_r = sigma_roll * np.sqrt(2 * tv["roll"] / W)
            se_p = sigma_pitch * np.sqrt(2 * tv["pitch"] / W)
            dmin_r, dmin_p = k * se_r, k * se_p
            # dmin_r < pred_roll  => discriminavel; idem pitch
```

Ao formalizar o item 2 do plano original (pendente de aprovação), este cálculo deve ser promovido a um script versionado, com a métrica gravada em arquivo, para cumprir o invariante de `INVARIANTES.md` de que nenhuma métrica é escrita à mão em documento.
