# RESULTADOS.md

Gerado por `scripts/gerar_resultados_md.py`. Todo número vem de `results/tabela_validacao.csv` ou de `src/hydro.py`/`src/predicao.py` executados neste script — nenhum é digitado.

## Hidrostática derivada (`src/hydro.py`)

| grandeza | valor |
|---|---|
| `calado` | 0.06464 m |
| `b` | 0.20043 m |
| `A_wp` | 0.51155 m² |
| `I_wp` | 0.04791 m⁴ |
| `GM_T` | 1.96552 m |
| `GM_L` | 2.87033 m |

## Predição direta (`src/predicao.py`), offset nominal L/4, B/4

| grandeza | valor |
|---|---|
| roll previsto | 2.12° |
| pitch previsto | 1.85° |
| período de roll previsto | 0.604 s |

## Eventos centrais de validação (docs/ACHADOS_AUDITORIA.md seção 5)

Estes são os eventos citados explicitamente no documento-fonte como evidência principal — um subconjunto pequeno e limpo dos 25 detectados automaticamente (ver caveat na seção seguinte sobre por que o agregado dos 25 é mais ruidoso).

**Roll** (referência, seção 5.2 do documento-fonte: 0%, 2%, −2%, 9%):

| log | t_boot | medido | previsto | erro calculado | erro no documento | bate? |
|---|---|---|---|---|---|---|
| 00000178.BIN | 282.5 | 2.12° | 2.12° | +0.1% | +0% | sim |
| 00000181.BIN | 204.0 | 2.16° | 2.12° | +2.0% | +2% | sim |
| 00000180.BIN | 181.9 | -2.07° | 2.12° | -2.4% | -2% | sim |
| 00000180.BIN | 131.1 | 2.31° | 2.12° | +9.0% | +9% | sim |

DENTRO do critério de aceitação (reproduz os quatro valores da seção 5.2 dentro de 1 ponto percentual).

**Pitch** (referência, seção 5.3 do documento-fonte: 1%, −6%, −15%):

| log | t_boot | medido | previsto | erro calculado | erro no documento | bate? |
|---|---|---|---|---|---|---|
| 00000180.BIN | 181.9 | 1.87° | 1.85° | +1.1% | +1% | sim |
| 00000180.BIN | 131.1 | -1.73° | 1.85° | -6.4% | -6% | sim |
| 00000178.BIN | 282.5 | -1.57° | 1.85° | -15.5% | -15% | sim |

DENTRO do critério de aceitação (reproduz os três valores da seção 5.3 dentro de 1 ponto percentual).

**Período** (referência, seção 5.1: 0.604 s previsto vs. 0.580 s medido, erro 4%; medição única e independente, não reproduzida pelo estimador automático em lote deste repositório — ver caveat na tabela completa):

- previsto = 0.604 s, referência medida = 0.580 s, erro = +4.2% — DENTRO do critério de aceitação (~4%).

## Tabela de validação — resumo (todos os 25 eventos automáticos)

- Eventos detectados nos seis logs: **25** (`results/tabela_validacao.csv`, `scripts/gerar_tabela_validacao.py`).
- Classificados CONFIRMA: **12**  |  ANOMALO: **2**  |  NAO_CLASSIFICADO: **11**.
- Erro de roll: mediana **-8.6%**, faixa [-38.6%, 1950.1%] (n=18 eventos com roll medido).
- Erro de pitch: mediana **34.6%**, faixa [-40.5%, 192.2%] (n=20 eventos com pitch medido).

**CAVEAT sobre o resumo acima:** a tabela completa inclui todos os eventos detectados automaticamente, inclusive os NAO_CLASSIFICADO e os dois eventos ANOMALO conhecidos (`docs/ACHADOS_AUDITORIA.md` item 10 e evento de +43.47° em 00000183.BIN, um recolhimento do barco, não um pouso). A mediana/faixa acima *inclui* esses casos — não é o mesmo número que a validação central dos quatro eventos CONFIRMA mais limpos, citada no README.

## Tabela completa

Ver `results/tabela_validacao.csv` (19 colunas, 25 linhas). Colunas: log, hora GPS (UTC, corrigida para segundos bissextos), t_boot, roll/pitch medido e previsto e erro, período medido (best-effort — ver caveat em `scripts/gerar_tabela_validacao.py`) e previsto e erro, SNR de roll e pitch, offset implicado, razão offset/(B/4), excursão de yaw em FAST_WIN e DRIFT_WIN, classificação.

## Figuras

- `results/fig_6_1_previsto_vs_medido.pdf` — Previsto x medido, roll e pitch, por evento
- `results/fig_6_2_periodo.pdf` — Período previsto x medido, GM_T da dissertação marcado
- `results/fig_6_3_overlay_temporal.pdf` — Overlay temporal roll, um painel por evento
- `results/fig_6_4_ensemble.pdf` — Ensemble dos eventos CONFIRMA, alinhados e normalizados
- `results/fig_6_5_convergencia_gmt.pdf` — Convergência do GM_T entre cinco estimadores
- `results/fig_6_6_sensibilidade.pdf` — Sensibilidade do erro de predição a GM_T
- `results/fig_6_7_residuo_temporal.pdf` — Resíduo temporal com piso de ruído sombreado
- `results/fig_6_8_retrato_fase.pdf` — Retrato de fase roll x taxa de roll
