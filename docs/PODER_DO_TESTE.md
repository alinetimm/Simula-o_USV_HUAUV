# Poder do teste degrau-vs-rampa: menor degrau discriminável por canal

Item 4 da correção ao item 1 do prompt 12 (`docs/ACHADOS_AUDITORIA.md` seção 13.1,
corrigida). Responde: dado o nível de ruído ambiente medido e a correlação
temporal desse ruído, qual é o menor degrau que o teste de largura de janela
(`docs/DEGRAU_OU_RAMPA.md`) consegue efetivamente discriminar em cada canal? Isso
decide se o pitch é indiscrimimável **por natureza**, dado o nível de ruído em
que ele opera, ou apenas nestes eventos específicos por azar de amostragem.

Este documento não altera `src/eventos.py`, a tabela nem as figuras — é
puramente diagnóstico.

## 1. Modelo

O delta medido é a diferença entre a mediana de uma janela "depois" e a mediana
de uma janela "antes", cada uma de largura `W`. Sob a hipótese nula (nenhum
degrau real, só oscilação ambiente), esse delta tem média zero e uma incerteza
que depende de quanto a série está correlacionada no tempo — amostras vizinhas
não são observações independentes.

Modelando o ruído ambiente como um processo com tempo de correlação efetivo
`τ` (aproximado por `τ = 1/f`, onde `f` é o pico dominante de menor frequência
no espectro do canal — ver `scripts/Validacao_2026.py`, docstring de FFT), o
número de amostras **independentes** dentro de uma janela de largura `W` é
`~ W/τ`, não o número de amostras brutas. A incerteza da mediana de uma janela
com `W/τ` amostras independentes de desvio-padrão `σ` escala como
`σ/√(W/τ) = σ√(τ/W)`. O delta é a diferença de duas medianas assim
(janela antes e depois, estatisticamente independentes uma da outra porque
estão separadas pelo `gap`), então:

```
SE(delta) = σ · √(2τ/W)
```

Um degrau só é discriminável de ruído com confiança `k` (em desvios-padrão)
se sua magnitude excede `k · SE(delta)`. Este documento usa `k=2` (nível
permissivo, ~95% para uma distribuição aproximadamente normal) e `k=3`, que é
o mesmo limiar de SNR usado em `docs/DEGRAU_OU_RAMPA.md` para a categoria
INDISCRIMINAVEL — os dois cálculos devem ser lidos como consistentes entre si.

### Insumos

| Canal | σ (seção 8, ACHADOS) | pico FFT dominante mais baixo (Validacao_2026.py) | τ = 1/f |
|---|---|---|---|
| roll  | 0,520° | 0,19 Hz | 5,26 s |
| pitch | 0,769° | 0,13 Hz | 7,69 s |

Degrau previsto por `src/predicao.py` (seção 5, ACHADOS): roll = 2,12°,
pitch = 1,85°.

## 2. Menor degrau discriminável por largura de janela

`delta_min = k · σ · √(2τ/W)`

**k = 2:**

| W | SE_roll | delta_min_roll | roll previsto 2,12° | SE_pitch | delta_min_pitch | pitch previsto 1,85° |
|---|---|---|---|---|---|---|
| 3 s  | 0,974 | 1,948 | DISCRIMINÁVEL | 1,741 | 3,483 | não discriminável |
| 6 s  | 0,689 | 1,378 | DISCRIMINÁVEL | 1,231 | 2,463 | não discriminável |
| 12 s | 0,487 | 0,974 | DISCRIMINÁVEL | 0,871 | 1,741 | DISCRIMINÁVEL |

**k = 3** (limiar usado como SNR mínimo em `docs/DEGRAU_OU_RAMPA.md`):

| W | SE_roll | delta_min_roll | roll previsto 2,12° | SE_pitch | delta_min_pitch | pitch previsto 1,85° |
|---|---|---|---|---|---|---|
| 3 s  | 0,974 | 2,922 | não discriminável | 1,741 | 5,224 | não discriminável |
| 6 s  | 0,689 | 2,066 | DISCRIMINÁVEL | 1,231 | 3,694 | não discriminável |
| 12 s | 0,487 | 1,461 | DISCRIMINÁVEL | 0,871 | 2,612 | **não discriminável** |

SNR teórico (se o degrau medido fosse exatamente igual ao previsto):

| W | SNR_roll (previsto/SE) | SNR_pitch (previsto/SE) |
|---|---|---|
| 3 s  | 2,18 | 1,06 |
| 6 s  | 3,08 | 1,50 |
| 12 s | 4,35 | 2,12 |

## 3. Leitura

**Roll** cruza o limiar `SNR ≥ 3` já em `W=6s` (SNR teórico 3,08) e melhora
para 4,35 em `W=12s`. Isso é consistente com o observado: os dois eventos
centrais de roll classificados como DEGRAU em `docs/DEGRAU_OU_RAMPA.md`
(178@284,1 e 181@207,4) têm SNR empírico 3,5 e 3,8 — perto do valor teórico,
confirmando que o modelo de ruído está calibrado corretamente.

**Pitch nunca cruza `SNR ≥ 3` em nenhuma largura de janela testada**, mesmo em
`W=12s` (SNR teórico 2,12) e mesmo assumindo que o degrau medido tivesse
exatamente a amplitude prevista de 1,85°. O piso de discriminação em `W=12s`,
`k=3` é 2,612° — **maior que a própria amplitude prevista**. Ou seja: mesmo um
degrau de pitch real, exatamente do tamanho que `src/predicao.py` prevê, não
seria estatisticamente distinguível do ruído ambiente por este teste, com
este `gap` e esta janela máxima disponível nos logs.

**Conclusão do item 4**: o pitch não é indiscriminável só nestes eventos —
ele é indiscriminável **por construção**, dado (a) o nível de ruído ambiente
medido (`σ_pitch = 0,769°`, 48% maior que `σ_roll`), (b) o tempo de correlação
mais longo do ruído de pitch (`τ_pitch = 7,69s` vs `τ_roll = 5,26s`, que reduz
o número efetivo de amostras independentes por janela) e (c) a amplitude do
degrau de pitch previsto ser menor que a do roll (1,85° vs 2,12°). Os três
fatores empurram na mesma direção. Isso não é dizível a partir de nenhum
evento individual — só aparece quando se pergunta, à parte de qualquer dado
específico, qual é o piso teórico do teste.

Uma consequência prática: aumentar a janela além de 12s não resolve, porque
os logs disponíveis não sustentam simetricamente janelas maiores no gap
observado entre eventos (ver `docs/DEGRAU_OU_RAMPA.md`, coluna `Wmax`). Reduzir
`σ_pitch` exigiria um ambiente mais parado, não um teste melhor.

## 4. Reprodutibilidade

Cálculo gerado por script Python ad-hoc (fórmula acima), rodado interativamente
nesta sessão. O script não foi adicionado ao repositório porque esta fase está
restrita a alterar apenas os documentos de diagnóstico (ver instrução do
usuário). Código-fonte completo, para reprodução:

```python
import numpy as np

sigma_roll, sigma_pitch = 0.520, 0.769
tau_roll, tau_pitch = 1/0.19, 1/0.13       # Hz -> s, picos FFT (Validacao_2026.py)
Ws = [3.0, 6.0, 12.0]
pred_roll, pred_pitch = 2.12, 1.85          # graus, src/predicao.py

for k in [2, 3]:
    for W in Ws:
        se_r = sigma_roll * np.sqrt(2 * tau_roll / W)
        se_p = sigma_pitch * np.sqrt(2 * tau_pitch / W)
        dmin_r, dmin_p = k * se_r, k * se_p
        # dmin_r < pred_roll  => discriminavel; idem pitch
```

Ao formalizar o item 2 (pendente de aprovação), este cálculo deve ser
promovido a um script versionado em `scripts/` ou `src/`, com a métrica
gravada em arquivo, para cumprir o invariante de `INVARIANTES.md` de que nenhuma
métrica é escrita à mão em documento.
