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

Estes são os eventos citados explicitamente no documento-fonte como evidência principal — um subconjunto pequeno dos 22 pareamentos roll/pitch detectados automaticamente (ver caveat na seção seguinte sobre por que o agregado é mais ruidoso).

**Roll — VALIDADO, com metodologia corrigida (`docs/DEGRAU_OU_RAMPA.md`, `docs/JANELAS_POR_CANAL.md`, 2026-07-28).** A métrica publicada em `docs/ACHADOS_AUDITORIA.md` seção 5.2 (erros 0%, 2%, −2%, 9%) foi medida com `gap=1s`, uma janela transiente — não a acomodação de 1,9-5,8s do sistema. Com `gap=4s`/`W=6s` (a janela de amplitude sem contaminação de deriva, `docs/JANELAS_POR_CANAL.md`), os quatro eventos medem:

| log | t_roll | medido | incerteza (SE) | previsto | erro | classificação |
|---|---|---|---|---|---|---|
| 00000178.BIN | 284.1 | 1.81° | ±0.48° | 2.12° | -14.8% | DEGRAU |
| 00000181.BIN | 207.4 | 1.98° | ±0.48° | 2.12° | -6.8% | DEGRAU |
| 00000180.BIN | 180.4 | -1.94° | ±0.48° | 2.12° | -8.4% | AMBIGUO |
| 00000180.BIN | 129.9 | 1.73° | ±0.48° | 2.12° | -18.4% | AMBIGUO |

**Média = 1.865° ± 0.100°** (dispersão entre os quatro eventos) **contra 2.12° previsto — superestimativa sistemática de 12.0%.** Equivale a um `GM_T` efetivo de **2.2345m** contra os 1.9655m geométricos (seção 1 do README para a leitura completa, incluindo a hipótese da cota `s`).

Isto **substitui** a comparação contra os valores da seção 5.2 do documento-fonte (0%, 2%, −2%, 9%) — aquela comparação usava a janela transiente invalidada; não é mais reportada como critério de aceitação.

**Pitch — MEDIDO, não validado (`docs/DECISOES.md`, 2026-07-28).** O sinal de pitch nestes três eventos é pequeno demais frente ao ruído ambiente (`docs/PODER_DO_TESTE.md`) para confirmar o modelo. Reportado como medida do offset longitudinal `x` do pouso, não como validação — medido diretamente nos instantes historicamente citados (seção 5.3 do documento-fonte), nas duas larguras candidatas:

| log | t_pitch | Δ(W=6s) | Δ(W=12s) | x_implicado(W=6s) | x_implicado(W=12s) |
|---|---|---|---|---|---|
| 00000178.BIN | 280.8 | -0.59° | -0.31° | 10.20cm | 5.34cm |
| 00000180.BIN | 132.3 | -0.68° | +0.29° | 11.77cm | 5.06cm |
| 00000180.BIN | 183.3 | +0.79° | +0.60° | 13.60cm | 10.25cm |

**x_implicado médio: 6.88cm (W=12s, 1σ até 16.14cm) a 11.86cm (W=6s, 1σ até 24.95cm)**, contra **31.90cm (`L/4`) assumidos.** A dependência do resultado na janela é o próprio ponto — não há uma medida estável de `x` com este SNR.

**Período** (referência, seção 5.1: 0.604 s previsto vs. 0.580 s medido, erro 4%; medição única e independente, não reproduzida pelo estimador automático em lote deste repositório — ver caveat na tabela completa):

- previsto = 0.604 s, referência medida = 0.580 s, erro = +4.2% — DENTRO do critério de aceitação (~4%).

## Tabela de validação — resumo (todos os 22 pareamentos automáticos)

- Pareamentos roll/pitch detectados nos seis logs: **22** (`results/tabela_validacao.csv`, `scripts/gerar_tabela_validacao.py`; roll usa janela de amplitude `W=6s`, pitch usa `W=12s` — `docs/JANELAS_POR_CANAL.md`).
- Classificados CONFIRMA (offset de roll compatível com nominal): **8**  |  ANOMALO: **5**  |  NAO_CLASSIFICADO: **9**.
- Erro de roll (`|medido|` vs. previsto, todos os eventos com roll medido): mediana **-16.8%**, faixa [-92.3%, 148.4%] (n=16).
- Erro de pitch (idem, informativo — pitch não valida o modelo nesta fase): mediana **-59.6%**, faixa [-84.6%, 69.8%] (n=17).

**CAVEAT sobre o resumo acima:** a tabela completa inclui todos os pareamentos detectados automaticamente, com classificações `DEGRAU`/`AMBIGUO`/`INDISCRIMINAVEL`/`SEM_JANELA_SUFICIENTE` por canal (`roll_classificacao`/`pitch_classificacao`, `docs/DEGRAU_OU_RAMPA.md`), inclusive eventos anômalos conhecidos (`docs/ACHADOS_AUDITORIA.md` item 10 e o evento de +43° em `00000183.BIN`, um recolhimento do barco, não um pouso). A mediana/faixa acima *inclui* esses casos — não é o mesmo número que os quatro eventos centrais de roll citados no README.

## Tabela completa

Ver `results/tabela_validacao.csv` (36 colunas, 22 linhas). Colunas principais: log, hora GPS (UTC, corrigida para segundos bissextos), `t_roll`/`t_pitch` (instantes próprios de cada canal — não um único `t_boot` pareado, `docs/RASTREABILIDADE.md` seção 7), `roll_medido_deg`/`pitch_medido_deg` com incerteza (`SE(delta)`, `docs/PODER_DO_TESTE.md`) e previsto/erro, `roll_snr`/`pitch_snr` e `roll_classificacao`/`pitch_classificacao` (`docs/DEGRAU_OU_RAMPA.md`), amplitude em `W=3/6/12s` e dispersão entre elas por canal (diagnóstico, não a amplitude oficial), período medido (best-effort) e previsto/erro, `y_implicado_m`/`x_implicado_m` com incerteza e razão ao nominal, `classificacao_offset` (CONFIRMA/ANOMALO/NAO_CLASSIFICADO, baseado em roll), excursão de yaw em `FAST_WIN`/`DRIFT_WIN`.

## Cinco cenários x limite de segurança (docs/CENARIOS_SEGURANCA.md)

Configuração única (`m_usv=24,37837kg`), `scripts/Cenarios_Metodos_Tipos.py`, limite de segurança = ângulo de emersão do flutuador oposto (estimativa de engenharia, não validada — ver documento-fonte).

| cenário | fase | pico roll | pico pitch | limite roll | limite pitch | razão roll | razão pitch |
|---|---|---|---|---|---|---|---|
| Nominal | pouso | 0.0° | 0.0419° | 12.4224° | 5.8145° | 0.0 | 0.0072 |
| Nominal | decolagem | 0.0° | 0.0673° | 12.4224° | 5.8145° | 0.0 | 0.0116 |
| Longitudinal_Fwd | pouso | 0.0° | 3.4186° | 12.4224° | 5.8145° | 0.0 | 0.588 |
| Longitudinal_Fwd | decolagem | 0.0° | 4.0214° | 12.4224° | 5.8145° | 0.0 | 0.6916 |
| Transversal_Stbd | pouso | 3.1376° | 0.0419° | 12.4224° | 5.8145° | 0.2526 | 0.0072 |
| Transversal_Stbd | decolagem | 3.8632° | 0.0673° | 12.4224° | 5.8145° | 0.311 | 0.0116 |
| Diagonal_Ant | pouso | 3.1406° | 3.4171° | 12.4224° | 5.8145° | 0.2528 | 0.5877 |
| Diagonal_Ant | decolagem | 3.8689° | 4.0185° | 12.4224° | 5.8145° | 0.3114 | 0.6911 |
| Diagonal_Post | pouso | 3.1408° | 3.445° | 12.4224° | 5.8145° | 0.2528 | 0.5925 |
| Diagonal_Post | decolagem | 3.8687° | 4.0149° | 12.4224° | 5.8145° | 0.3114 | 0.6905 |

Pior caso em roll: **Diagonal_Ant/decolagem** (31% do limite). Pior caso em pitch: **Longitudinal_Fwd/decolagem** (69% do limite). Nenhum cenário excede o limite estimado.

## Figuras

- `results/fig_6_1_previsto_vs_medido.pdf` — Previsto x medido, roll e pitch, por evento
- `results/fig_6_2_periodo.pdf` — Período previsto x medido, GM_T da dissertação marcado
- `results/fig_6_3_overlay_temporal.pdf` — Overlay temporal roll, um painel por evento
- `results/fig_6_4_ensemble.pdf` — Ensemble dos eventos de roll CONFIRMA e não-RAMPA, alinhados e normalizados
- `results/fig_6_5_convergencia_gmt.pdf` — Convergência do GM_T entre cinco estimadores
- `results/fig_6_6_sensibilidade.pdf` — Sensibilidade do erro de predição a GM_T
- `results/fig_6_7_residuo_temporal.pdf` — Resíduo temporal com piso de ruído sombreado
- `results/fig_6_8_retrato_fase.pdf` — Retrato de fase roll x taxa de roll
- `results/fig_6_9_cenarios_seguranca.pdf` — Fechamento: cinco cenários x limite de segurança x campo (docs/CENARIOS_SEGURANCA.md)
