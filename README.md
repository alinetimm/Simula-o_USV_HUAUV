# Validação USV WhiteBoat — pouso de um HUAUV

## 1. Escopo e resultado central

Este repositório simula um USV de superfície (WhiteBoat, casco único) sob a perturbação de massa
de um HUAUV pousando em um ponto excêntrico do convés, e compara a resposta de atitude prevista
com um ensaio real.

**Resultado central desta fase:** a partir só da geometria do casco (comprimento, separação e
diâmetro dos flutuadores), da massa e do centro de gravidade do veículo, e da posição nominal do
pad de pouso (`L/4`, `B/4`), o modelo **prevê** — sem nenhum parâmetro ajustado ao ensaio — o
degrau de roll, o degrau de pitch e o período natural de roll, com erro de 0% a 9% em quatro
eventos de roll e −15% a +1% em três eventos de pitch medidos em `data/raw/*.BIN`
(`src/hydro.py`, `src/predicao.py`, `results/tabela_validacao.csv`; evidência completa em
`docs/ACHADOS_AUDITORIA.md` e `docs/DECISOES.md`, 2026-07-27).

Isto substitui a fase anterior, em que `GM_T` era um número digitado cujo próprio commit de
introdução admitia ter sido "corrigido pelo ensaio" (`docs/CIRCULARIDADE.md`) — ou seja, o degrau
de roll era usado tanto para **calibrar** o parâmetro quanto para **validar** o modelo. Agora a
lógica se inverte: **o degrau de roll medido serve para inferir a excentricidade real do pouso em
cada evento (`offset_implicado`, `razao_offset_B4` em `results/tabela_validacao.csv`) — ele não é
mais evidência que valida `GM_T`, porque `GM_T` não depende mais dele.** O único parâmetro do
modelo 6-GDL que continua sendo ajustado (não medido, não derivado de geometria) é o
**amortecimento** (`D_coeffs` em `scripts/Overlay_SimVsExp.py`/`Validacao_2026.py`) — sem ele não
há como capturar a taxa de decaimento da oscilação, e não há decaimento livre limpo nos dados para
identificá-lo (`docs/ACHADOS_AUDITORIA.md` seção 8).

O modelo é 6-GDL corpo rígido, `M·ν̇ + C(ν)ν + D(ν)ν + g(η) = τ_HUAUV + τ_ambiente`, integrado
numericamente (`scipy.integrate.solve_ivp`, DOP853) — ver `scripts/Overlay_SimVsExp.py:176-203`.

## 2. Requisitos e instalação

Testado com Python 3.10.12, em venv limpo, rede disponível.

```
python3 -m venv .venv
source .venv/bin/activate
pip install numpy==2.2.6 scipy==1.15.3 matplotlib==3.10.9 pymavlink==2.4.49
```

`pymavlink` é usado por `scripts/Overlay_SimVsExp.py` e por qualquer script que leia `data/raw/`
(o gerador da tabela de validação, as figuras que usam séries temporais). `scipy.optimize.brentq`
(usado em `src/hydro.py` para o calado de equilíbrio) e `scipy.signal.find_peaks`/deteção de
cruzamento de zero (`scripts/gerar_tabela_validacao.py`) fazem parte do `scipy` já listado. Não há
`requirements.txt`; as versões acima são as que produziram os números citados aqui.

## 3. Reprodução completa

```
python3 -m venv .venv && source .venv/bin/activate
pip install numpy scipy matplotlib pymavlink

python src/hydro.py                          # autoteste: hidrostática vs. docs/ACHADOS_AUDITORIA.md §11
python src/predicao.py                       # autoteste: predições vs. §11
python scripts/Overlay_SimVsExp.py           # relatório do evento principal + results/metrics_overlay.csv
python scripts/Validacao_2026.py             # 5 cenários x 3 solvers
python scripts/gerar_tabela_validacao.py     # results/tabela_validacao.csv (25 eventos, 6 logs)
python scripts/fig_6_1_previsto_vs_medido.py # e fig_6_2 a fig_6_8, mesma forma
python scripts/gerar_resultados_md.py        # results/RESULTADOS.md
```

Os dois autotestes (`src/hydro.py`, `src/predicao.py`) **abortam com `SystemExit`** se não
reproduzirem os alvos de `docs/ACHADOS_AUDITORIA.md` seção 11 dentro de 0,5% — rodá-los primeiro
é a forma mais rápida de saber se o ambiente está correto. `results/` é gerado, não versionado
(`.gitignore`). Procedimento de reprodução da fase anterior (scripts originais) em
`docs/REPRO_LOG.md`.

## 4. Origem dos dados

Seis `.BIN` do ArduPilot em `data/raw/`, mesmo veículo: autopiloto CubeBlack, série
`00330030 3238510A 38383435`, firmware `ArduRover V4.5.7 (52bed8d5)` (idêntico nos 6 arquivos).
Data/hora: primeira mensagem `GPS` com fix 3D, `GWk`/`GMS` convertidos para UTC **com correção do
offset de segundos bissextos GPS↔UTC (18s)** — a versão sem essa correção (fase anterior) estava
18s adiantada; corrigido em `docs/INVENTARIO_LOGS.md` (2026-07-27) e verificado de forma
independente em `docs/ACHADOS_AUDITORIA.md`.

| Arquivo | Data/hora (UTC, corrigida) | Duração | Eventos detectados hoje |
|---|---|---|---|
| `data/raw/00000178.BIN` | 2026-05-13 13:53:33 | 77.2 s | 3 (`results/tabela_validacao.csv`) |
| `data/raw/00000179.BIN` | 2026-05-13 13:55:47 | 49.8 s | 2 |
| `data/raw/00000180.BIN` | 2026-05-13 13:57:30 | 160.9 s | 5 — inclui o evento principal (t=66,8s) |
| `data/raw/00000181.BIN` | 2026-05-13 14:03:18 | 46.2 s | 1 |
| `data/raw/00000182.BIN` | 2026-05-13 14:04:47 | 52.6 s | 0 (item aberto, seção 7) |
| `data/raw/00000183.BIN` | 2026-05-13 14:10:49 | 433.9 s | 14, inclui 1 anômalo de +43,47° |

Os seis arquivos são da mesma sessão (~18 min entre o primeiro e o último fix). Local: não
determinável a partir do GPS (fix travado perto de 0°N/0°E, típico de receptor sem visada de céu
— ensaio indoor em tanque).

## 5. Identificação vs. validação

**`GM_T`/`GM_L`/`A_wp` deixaram de ser identificados a partir do ensaio.** São derivados de
`src/hydro.py` a partir de geometria do desenho técnico (`[DESENHO]`) e massa/CG do CAD
(`[DISSERTAÇÃO]`/`[CALCULADO]`) — nenhuma dependência de `data/raw/`. Isso resolve a circularidade
central registrada em `docs/CIRCULARIDADE.md` para `scripts/Overlay_SimVsExp.py` e
`scripts/Validacao_2026.py`, os dois scripts em que a substituição foi aplicada (ver seção 7 sobre
por que só esses dois).

**Duas circularidades permanecem, registradas em `INVARIANTES.md`:**

1. `DIST_AMPLITUDES` (perturbação de tanque) continua calibrado estatisticamente da baseline
   pré-pouso (t<69s) de `data/raw/00000180.BIN` — mesmo arquivo cuja janela pós-pouso valida o
   degrau de roll (`scripts/Overlay_SimVsExp.py:100`, `scripts/Validacao_2026.py:92`). Não tocado
   nesta fase.
2. O amortecimento (`D_coeffs`) continua sendo o único parâmetro do modelo 6-GDL sem derivação
   independente — não há decaimento livre limpo nos dados para identificá-lo
   (`docs/ACHADOS_AUDITORIA.md` seção 8: período disperso 38%-52%, ζ indefinido ou negativo). Isto
   é declarado explicitamente, não escondido: é o único parâmetro que continua sendo "ajustado" no
   sentido de não ter proveniência física independente.

## 6. Métricas

| Métrica | Definição | Onde |
|---|---|---|
| Hidrostática (`calado`, `A_wp`, `I_wp`, `GM_T`, `GM_L`) | Geometria de dois flutuadores cilíndricos (ver `src/hydro.py`) | `src/hydro.py:hidrostatica()`, autoteste embutido |
| Degrau de roll/pitch previsto | `sin(φ)=m_HUAUV·y/((m_usv+m_HUAUV)·GM_T)` (idem pitch com `GM_L`,`x`) | `src/predicao.py:degrau_roll/degrau_pitch()` |
| Período de roll previsto | `T=2π√(I_xx·1,1/(ρ·g·V·GM_T))` | `src/predicao.py:periodo_roll()` |
| Instante de evento | Degrau sustentado: `|mediana(pós)−mediana(pré)|` máximo, **agora retornando todos os eventos ≥1,0°** separados por ≥25s (não mais só o de maior amplitude) | `src/eventos.py:detectar_degraus()` — corrige o viés de `detect_event` documentado em `docs/DECISOES.md` |
| Offset implicado | Inversão da fórmula de degrau: que excentricidade explicaria o degrau medido? | `scripts/gerar_tabela_validacao.py:offset_implicado()` |

**Arquivos de saída** (correção da violação registrada em `INVARIANTES.md`/fase anterior):
`results/metrics_overlay.csv` (métricas do evento principal, gravado por
`scripts/Overlay_SimVsExp.py`) e `results/tabela_validacao.csv` (25 eventos, 19 colunas, gravado
por `scripts/gerar_tabela_validacao.py`). `results/RESULTADOS.md` é gerado por
`scripts/gerar_resultados_md.py` — nenhum número ali é digitado. `baseline/metrics_summary.csv`
foi substituído pela saída real do script (era transcrito à mão antes; comparação sem diferença
numérica, ver `docs/DECISOES.md`).

## 7. Limitações

- **Só 2 dos 8 scripts de simulação usam a hidrostática derivada.** `scripts/Overlay_SimVsExp.py`
  e `scripts/Validacao_2026.py` (`m_usv=24,37838` kg, a massa para a qual há um `KG` validado — ver
  `docs/ACHADOS_AUDITORIA.md` seção 3). Os outros 6 (`Analise_de_sensibilidade.py`,
  `Analise_Sensibilidade_2.0.py`, `Animation.py`, `Cenarios_Metodos_Tipos.py`,
  `Comparação_de_métodos.py`, `Simulação_completa.py`) usam `m_usv=21,987` kg — uma configuração
  de carga anterior, sem `KG` validado — e continuam com `GM_T`/`GM_L`/`A_wp` digitados. Não
  corrigido: fabricar um `KG` para essa configuração não teria proveniência física
  (`docs/DECISOES.md`, 2026-07-27).
- **Dois eventos anômalos, item aberto.** `00000180.BIN` t=66,8s (roll +3,23°) e `00000183.BIN`
  t≈375s (roll +3,37°) implicam excentricidade de 38,9 cm contra os 25,0 cm nominais — razão 1,56.
  Hipóteses não resolvidas (`docs/ACHADOS_AUDITORIA.md` item 10): posição de pouso mais externa
  nessas corridas específicas, toque parcial com repique, ou evento que não é um pouso do HUAUV.
  **O evento principal usado pelo relatório de `Overlay_SimVsExp.py` (00000180, t=66,8s) é um
  destes dois anômalos** — o próprio documento-fonte nota que ele "erra a predição em 52%" olhando
  só para esse evento isoladamente; os quatro eventos que confirmam o modelo dentro de 0-9% são
  outros, listados em `results/tabela_validacao.csv`/`RESULTADOS.md`.
- **`00000182.BIN` sem nenhum evento detectado** — item aberto, não investigado se é log
  degradado/curto ou se não houve pouso nele. Não bloqueia os critérios de aceitação, que não
  dependem desse log.
- **Amortecimento é o único parâmetro sem derivação independente** (seção 5).
- **Estimador de período por evento é ruidoso.** `scripts/gerar_tabela_validacao.py` retorna `NaN`
  para a maioria dos 25 eventos, inclusive o principal — não há decaimento livre limpo nos dados
  (seção 8 do documento-fonte). O número de período validado (0,604s previsto vs. 0,580s medido,
  4%) é uma referência única, não reproduzida pelo estimador em lote.
- **Agregado dos 25 eventos automáticos é ruidoso** — mediana de erro de roll −8,6% mas faixa até
  +1950% (por causa do evento de +43,47°); erro de pitch com mediana +34,6%. Os erros de 0-9%
  citados na seção 1 são dos quatro/três eventos centrais citados explicitamente em
  `docs/ACHADOS_AUDITORIA.md` seção 5, não do agregado — ver `results/RESULTADOS.md` para a
  distinção explícita.
- **Pitch, heave, surge/sway/yaw, decolagem:** mesmas limitações da fase anterior (BARO inadequado
  para heave, sem perturbação medida fora de roll/pitch, decolagem não sincronizada no log
  principal) — ver `docs/AUDITORIA_ENTRADA.md`.

## 8. O que este modelo NÃO valida

O valor absoluto do amortecimento (`D_coeffs`) — único parâmetro sem proveniência física
independente. Heave/calado dinâmico (só a hidrostática estática é validada). Surge, sway, yaw. A
manobra de decolagem. A localização geográfica do ensaio. A excentricidade real de cada pouso
individual — pelo contrário, é o **degrau de roll que mede essa excentricidade** (seção 1); tratar
o degrau como confirmação da excentricidade *nominal* (L/4, B/4) é válido só para os eventos
classificados CONFIRMA em `results/tabela_validacao.csv`, não para os dois anômalos.

## 9. Estrutura de diretórios

```
data/raw/        Seis .BIN do ArduRover. Imutáveis (ver INVARIANTES.md).
data/processed/  Derivados regeneráveis. Vazio hoje.
src/             hydro.py, predicao.py, eventos.py — ver src/README.md.
scripts/         Entrypoints: 8 scripts de simulação, gerar_tabela_validacao.py,
                 gerar_resultados_md.py, fig_6_1..8 (uma figura por script).
results/         Saídas geradas (CSV, MD, PDF). Regenerado a cada execução, gitignored.
baseline/        Saídas numéricas congeladas para comparação (tag baseline-pre-cleanup).
docs/            ACHADOS_AUDITORIA (base factual desta fase), REPRO_LOG, INVENTARIO_LOGS,
                 RASTREABILIDADE, AUDITORIA_ENTRADA, DIVERGENCIA_PARAMETROS, CIRCULARIDADE,
                 DECISOES (registro datado de todas as decisões estruturais).
_attic/          Quarentena: material encontrado solto na raiz, não deletado. Ver _attic/README.md.
```
