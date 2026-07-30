# Trim estático de pitch: a caixa de hardware não explica +5,11°

Item 6c da correção ao item 6 do prompt 13b (`docs/DECISOES.md`, 2026-07-28). Examina se o trim estático de pitch (offset de atitude independente de qualquer pouso do HUAUV) é explicável pela massa extra da caixa de hardware, ou se é um artefato de montagem/calibração.

## 1. O valor sob exame e o que este repositório mede independentemente

O trim estático em exame é **+5,11°**. Medi diretamente, para contexto, o pitch médio numa janela de baseline (antes do primeiro evento de roll detectado, `>=9s` de folga) em cada um dos seis logs de `data/raw/`:

| log | pitch médio de baseline |
|---|---|
| `00000178.BIN` | +4,02° |
| `00000179.BIN` | +6,92° |
| `00000180.BIN` | +3,55° |
| `00000181.BIN` | +3,22° |
| `00000182.BIN` | sem evento de roll detectado (sem baseline anexada a um evento) |
| `00000183.BIN` | +0,33° |

**Isto varia substancialmente entre sessões (0,33° a 6,92°, média ≈3,6°)** — mais uma confirmação de que a atitude absoluta não é estável entre religamentos do autopiloto (mesmo achado que `docs/ACHADOS_AUDITORIA.md` seção 8 já registrou para `AHRS_TRIM_X`/roll). Não há, nestes seis logs, um único número limpo e repetível que reproduza exatamente +5,11° — o valor está dentro da faixa observada, mas a faixa em si já é o primeiro problema: um trim estrutural genuíno (montagem fixa da IMU/da caixa) deveria ser aproximadamente constante entre sessões do mesmo veículo físico, não variar por um fator de 20×. Isso por si só já aponta mais para artefato de calibração por sessão do que para uma causa estrutural fixa.

`AHRS_TRIM_Y` (o trim de pitch aplicado pelo AHRS, `[PARM]`) é **−0,0343 rad = −1,96°**, idêntico nos seis logs — pequeno demais e na direção que reduziria, não explicaria, um trim de +5,11°.

## 2. O braço necessário para a caixa de hardware explicar +5,11°

A diferença de massa entre a configuração "com caixa de hardware" (`m_usv=24,37838kg`, a configuração para a qual há `KG` validado, `docs/ACHADOS_AUDITORIA.md` seção 3) e "sem" (`m_usv=21,987kg`, a configuração anterior) é a massa da própria caixa:

```
m_caixa = 24,37838 − 21,987 = 2,39138 kg
```

Se essa massa, montada a ré do centro de flutuação com braço `d`, fosse a causa de um trim permanente de pitch `θ`, o mesmo balanço de torque estático usado em todo este repositório (`src/predicao.py:degrau_pitch`, agora aplicado ao próprio casco em vez de uma carga externa) dá:

```
sin(θ) = m_caixa · d / (m_usv · GM_L)
=>   d = sin(θ) · m_usv · GM_L / m_caixa
```

Com `θ=5,11°`, `m_usv=24,37838kg`, `GM_L=2,87033m` (geométrico, `src/hydro.py`):

```
d = sin(5,11°) × 24,37838 × 2,87033 / 2,39138 = 2,606 m
```

**O braço necessário é 2,61m.** O comprimento do flutuador (`L`, a maior dimensão do casco) é **1,27616m** (`[DESENHO]`) — a caixa precisaria estar montada **mais de duas vezes o comprimento do próprio barco** a ré do centro de flutuação. Isso é fisicamente impossível para um componente montado dentro ou sobre o casco.

## 3. Conclusão

**A caixa de hardware não explica o trim de pitch observado.** A causa mais provável é **offset de montagem** da IMU (um desalinhamento angular fixo entre o eixo de referência do sensor e o eixo longitudinal real do casco) ou de calibração do AHRS por sessão — não uma assimetria de massa real. Isso é consistente com a variação de 20× observada entre sessões (seção 1): um desalinhamento de montagem fixo produziria um viés que `AHRS_TRIM_Y` deveria absorver de forma consistente se calibrado uma vez; a variação sessão-a-sessão sugere que o próprio processo de inicialização/calibração do AHRS (não a geometria física) é a fonte dominante.

**Isto não afeta nenhum degrau medido neste repositório.** Todo degrau reportado (`roll_medido_deg`/`pitch_medido_deg` em `results/tabela_validacao.csv`, `docs/DEGRAU_OU_RAMPA.md`) é uma **diferença** entre duas janelas (mediana depois − mediana antes) — um viés constante de trim, de montagem ou de calibração, cancela na subtração, independente de quão grande for.

**Isto invalida qualquer uso de atitude absoluta de pitch** (e, pela mesma lógica já registrada em ACHADOS §8, de roll) — um valor de `ATT.Pitch` isolado não pode ser lido como "o casco está a X° de trim real" sem antes descontar este offset de montagem/calibração, desconhecido e variável por sessão.

### Verificação: nenhum script usa atitude absoluta de pitch

Busquei por todo uso de `.Pitch` e da variável `pitch` desempacotada em `scripts/*.py` e `src/*.py`. **Todo uso é diferença entre janelas** (`medir_amplitude`, `medir_discriminacao`, `measure_step`, `periodo_medido` — todos calculam medianas de duas janelas e subtraem) ou inicialização de simulação em `eta=zeros(12)` (as simulações 6-GDL sempre partem de atitude zero por construção, não de um valor absoluto lido do log). Nenhum script usa `ATT.Pitch` bruto como se fosse uma atitude fisicamente zero-referenciada. A mesma verificação, para roll, já estava implícita em `docs/ACHADOS_AUDITORIA.md` seção 8 ("não afeta `measure_step`... mas invalida atitude absoluta") — não repetida por escrito até este documento.

## 4. Reprodutibilidade

```python
import numpy as np

m_usv, m_caixa = 24.37838, 24.37838 - 21.987   # 2.39138 kg
GM_L = 2.87033                                  # src/hydro.py, geometrico
theta_deg = 5.11
d = np.sin(np.radians(theta_deg)) * m_usv * GM_L / m_caixa   # 2.606 m
# L (comprimento do flutuador) = 1.27616 m  ->  d > 2*L
```

Baseline de pitch por log: mediana/média de `ATT.Pitch` em `[t0, t_primeiro_evento_roll − 9s]` (mesma convenção de `BASELINE_WIN` de `scripts/Overlay_SimVsExp.py`), lido diretamente de `data/raw/*.BIN` (não alterado). `AHRS_TRIM_Y` lido do primeiro registro `PARM` de cada log.
