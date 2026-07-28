# Validação USV WhiteBoat — pouso de um HUAUV

## 1. Escopo e resultado central

Este repositório simula um USV de superfície (WhiteBoat, casco único) sob a perturbação de massa
de um HUAUV pousando em um ponto excêntrico do convés, e compara a resposta de atitude prevista
com ensaios reais.

**Validado:**

- **Hidrostática derivada da geometria** — calado, `A_wp`, `I_wp`, `GM_T=1,966m`, `GM_L=2,870m`,
  a partir só do desenho técnico do casco e da massa/CG do CAD, sem nenhum ajuste a dado de ensaio
  (`src/hydro.py`, `docs/ACHADOS_AUDITORIA.md` seção 3).
- **Período natural de roll** — `0,604s` previsto contra `0,580s` medido, **4% de erro**
  (`docs/ACHADOS_AUDITORIA.md` seção 5.1). Não depende do amortecimento nem de acoplamento entre
  graus de liberdade.
- **Resposta estática de roll** — `2,12°` previsto (`src/predicao.py`, offset nominal `y=B/4`)
  contra **`1,86° ± 0,10°` medido em quatro eventos** (`docs/DEGRAU_OU_RAMPA.md`, janela de
  amplitude de roll `gap=4s`/`W=6s` — a única janela sem contaminação de deriva estabelecida para
  este canal, `docs/JANELAS_POR_CANAL.md`), uma **superestimativa sistemática de ~12%**. Isso
  equivale a um `GM_T` efetivo de **~2,23m** contra os `1,966m` geométricos — uma diferença que a
  cota de separação dos flutuadores (`s=601mm`, `[DESENHO]`) sozinha explicaria com um desvio de
  ~6,5% (`s≈640mm`; `docs/ACHADOS_AUDITORIA.md` seção 3 já registra que `s=580mm` em vez de
  `601mm` move `GM_T` para `1,832m` — a mesma sensibilidade, na direção oposta). Isto é uma
  hipótese candidata para o desvio de 12%, não uma confirmação — não há medição direta de `s` além
  da cota do desenho.

**Discrepância aberta:**

- **Resposta estática de pitch** — a geometria do pad de pouso é fixada (`x=L/4` do flutuador,
  `y=B/4`, seção 5 de `docs/ACHADOS_AUDITORIA.md`), não ajustada a dado nenhum; com ela,
  `src/predicao.py` prevê **`1,85°`** (com `x=1/4` do flutuador, `1276mm`) — ou **`1,45°`** se
  `x` fosse lido como `1/4` de uma cota de convés de `1000mm` em vez do flutuador, uma ambiguidade
  de leitura registrada, não resolvida, em `docs/AMBIGUIDADE_GEOMETRICA.md` (muda a predição em
  28%; os scripts hoje usam a leitura do flutuador). Contra isso, o pitch medido nos três eventos
  centrais é **`0,40° ± 0,54°`** em `W=12s` ou **`0,68° ± 0,76°`** em `W=6s`
  (`docs/DEGRAU_OU_RAMPA.md`, `docs/JANELAS_POR_CANAL.md`) — **a medida fica de 1,5σ a 2,7σ abaixo
  da predição de `1,85°`, dependendo da janela.** Sugestivo de uma discrepância real, mas não
  conclusivo com `n=3`. Três explicações possíveis, **nenhuma testável com os dados atuais**
  (`docs/TRIM_ESTATICO.md`, `docs/PODER_DO_TESTE.md`): erro em `I_L` (a inércia da linha d'água
  longitudinal, análogo ao erro de `I_wp` que invalidou o `GM_T` da dissertação — seção 4,
  ACHADOS); amortecimento longitudinal não identificado (sem decaimento livre limpo nos dados,
  seção 8 de ACHADOS); ou o sinal simplesmente estar no piso de ruído (SNR marginal,
  `docs/PODER_DO_TESTE.md`). Esta discrepância **não é lida como medida do offset `x`** — a
  geometria do pad está fixada, e a discrepância é entre modelo e medida, não entre duas hipóteses
  de posição de pouso.

**Não validado:** amortecimento (`D_coeffs` — não há decaimento livre limpo nos dados,
`docs/ACHADOS_AUDITORIA.md` seção 8), Coriolis, acoplamento entre graus de liberdade, efeito de
solo, heave, surge, sway, yaw.

Isto substitui a fase em que `GM_T` era um número digitado cujo próprio commit de introdução
admitia ter sido "corrigido pelo ensaio" (`docs/CIRCULARIDADE.md`) — o degrau de roll era usado
tanto para **calibrar** o parâmetro quanto para **validar** o modelo. Agora a lógica se inverte:
**o degrau de roll medido serve para inferir a excentricidade real do pouso em cada evento**
(`y_implicado_m`, `razao_y_B4` em `results/tabela_validacao.csv`) — ele não é mais evidência que
valida `GM_T`, porque `GM_T` não depende mais dele. O amortecimento (`D_coeffs`) continua sendo o
único parâmetro do modelo 6-GDL sem proveniência física — não medido, não derivado de geometria.

**Correção de física aplicada em 2026-07-27, depois da predição estática já estar validada:** o
termo restaurador de `scripts/Overlay_SimVsExp.py`/`scripts/Validacao_2026.py` (a simulação 6-GDL
completa, não a predição estática) usava `m_usv` sozinho para calcular a rigidez restauradora
mesmo com o HUAUV pousado, em vez de `m_usv+m_HUAUV` — subestimando a rigidez em 41% enquanto
pousado (`docs/ACHADOS_AUDITORIA.md` seção 12, `docs/DECISOES.md`). Corrigido: a rigidez agora
muda no instante do contato. Isso muda todas as saídas da simulação 6-GDL (não da predição
estática, que já estava correta e não foi tocada) — números antigos e novos em `docs/DECISOES.md`.
Um número que a fase anterior reportou como resultado (erro de 1,62° caindo para 0,20° no evento
de `00000180.BIN` t=66,8s) não é mais afirmado: além de depender da correção de física acima, esse
evento é um dos dois anômalos, não uma validação — não deveria ter sido apresentado como resultado
central, e não é mais.

O modelo 6-GDL é corpo rígido, `M·ν̇ + C(ν)ν + D(ν)ν + g(η) = τ_HUAUV + τ_ambiente`, integrado
numericamente (`scipy.integrate.solve_ivp`, DOP853) — ver `scripts/Overlay_SimVsExp.py:176-203`.
Ele existe neste repositório para gerar as figuras de overlay temporal e retrato de fase (seção 6
de `docs/ACHADOS_AUDITORIA.md`), não para produzir o número de validação — esse vem da predição
estática, acima. **Configuração única desde 2026-07-28**: os oito scripts de simulação usam a
mesma massa/geometria (`m_usv=24,37837kg`, `KG=0,1328`, pad `[L/4,B/4,-0,2]`) — não há mais duas
configurações de massa neste repositório. O transiente de downwash com efeito solo na decolagem
(usado em `scripts/Cenarios_Metodos_Tipos.py`/`results/cenarios.csv`) previa 14°/7° de pico antes
de um bug de divisão quase por zero na fórmula de efeito solo ser corrigido; corrigido, o pico
previsto é **3,87° roll / 4,02° pitch** — compatível em ordem de grandeza com o campo
(`docs/TRANSIENTE_DOWNWASH.md`, superestima a mediana observada em 1,25-1,36×).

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
python scripts/Overlay_SimVsExp.py           # relatório de log único (evento anômalo, seção 7) + results/metrics_overlay.csv
python scripts/Validacao_2026.py             # 5 cenários x 3 solvers
python scripts/gerar_tabela_validacao.py     # results/tabela_validacao.csv (22 eventos, 6 logs)
python scripts/Cenarios_Metodos_Tipos.py     # results/cenarios.csv (5 cenários x 2 fases x 3 solvers)
python scripts/fig_6_1_previsto_vs_medido.py # e fig_6_2 a fig_6_9, mesma forma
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
| `data/raw/00000180.BIN` | 2026-05-13 13:57:30 | 160.9 s | 5 — inclui o evento anômalo usado por `Overlay_SimVsExp.py` (t=66,8s, seção 7) |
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
central registrada em `docs/CIRCULARIDADE.md`. **Desde 2026-07-28, os oito scripts de simulação
usam esta mesma derivação**, com uma única configuração de massa/geometria em todos
(`m_usv=24,37837kg`, `KG=0,1328` — `docs/DECISOES.md`); nenhum script contém `GM_T`, `GM_L`,
`A_wp` ou `I_wp` como constante digitada.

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
| Offset implicado (`y`, roll; `x`, pitch) | Inversão da fórmula de degrau: que excentricidade explicaria o degrau medido, com incerteza propagada de `SE(delta)` | `scripts/gerar_tabela_validacao.py:offset_implicado()`/`offset_implicado_incerteza()` |

**Arquivos de saída** (correção da violação registrada em `INVARIANTES.md`/fase anterior):
`results/metrics_overlay.csv` (métricas do evento único de `Overlay_SimVsExp.py`, gravado por
`scripts/Overlay_SimVsExp.py`) e `results/tabela_validacao.csv` (22 eventos, 36 colunas, gravado
por `scripts/gerar_tabela_validacao.py`). `results/RESULTADOS.md` é gerado por
`scripts/gerar_resultados_md.py` — nenhum número ali é digitado. `baseline/metrics_summary.csv`
foi substituído pela saída real do script (era transcrito à mão antes; comparação sem diferença
numérica, ver `docs/DECISOES.md`).

## 7. Limitações

- **Bug de efeito solo corrigido em 2 dos 8 scripts (2026-07-28).**
  `scripts/Cenarios_Metodos_Tipos.py` e `scripts/Comparação_de_métodos.py` computavam o
  coeficiente de amplificação por efeito solo sem impedir `z_relative<0`, o que produz uma
  singularidade (divisão por zero) durante o transiente de decolagem — a premissa de que o modelo
  previa picos de "14° em roll e 7° em pitch" na decolagem vinha desse bug, não de uma previsão
  física válida. Corrigido (mesmo padrão já presente em `scripts/Validacao_2026.py`); o pico
  corrigido é **3,87° em roll e 4,02° em pitch** (`docs/TRANSIENTE_DOWNWASH.md`), compatível em
  ordem de grandeza com o campo (superestima a mediana observada em 1,25-1,36×, abaixo do máximo
  individual observado).
- **Dois eventos anômalos, item aberto.** `00000180.BIN` t=66,8s (roll +3,23°) e `00000183.BIN`
  t≈375s (roll +3,37°) implicam excentricidade de 38,9 cm contra os 25,0 cm nominais — razão 1,56.
  Hipóteses não resolvidas (`docs/ACHADOS_AUDITORIA.md` item 10): posição de pouso mais externa
  nessas corridas específicas, toque parcial com repique, ou evento que não é um pouso do HUAUV.
  **O evento principal usado pelo relatório de `Overlay_SimVsExp.py` (00000180, t=66,8s) é um
  destes dois anômalos** — o próprio documento-fonte nota que ele "erra a predição em 52%" olhando
  só para esse evento isoladamente; os quatro eventos de roll citados na seção 1 (média
  `1,86°±0,10°` contra `2,12°` previsto) são outros, listados em
  `results/tabela_validacao.csv`/`RESULTADOS.md`.
- **`00000182.BIN` sem nenhum evento detectado** — item aberto, não investigado se é log
  degradado/curto ou se não houve pouso nele. Não bloqueia os critérios de aceitação, que não
  dependem desse log.
- **Amortecimento é o único parâmetro sem derivação independente** (seção 5).
- **Estimador de período por evento é ruidoso.** `scripts/gerar_tabela_validacao.py` retorna `NaN`
  para a maioria dos 22 eventos, inclusive o principal — não há decaimento livre limpo nos dados
  (seção 8 do documento-fonte). O número de período validado (0,604s previsto vs. 0,580s medido,
  4%) é uma referência única, não reproduzida pelo estimador em lote.
- **Agregado dos eventos automáticos é ruidoso** — inclui o evento de +43,47° (recolhimento do
  barco, não pouso) e vários eventos `INDISCRIMINAVEL`/`AMBIGUO`/`SEM_JANELA_SUFICIENTE`
  (`docs/DEGRAU_OU_RAMPA.md`). Os números citados na seção 1 (roll `1,86°±0,10°` em quatro eventos)
  são dos eventos centrais citados explicitamente em `docs/ACHADOS_AUDITORIA.md` seção 5, medidos
  na janela de amplitude sem contaminação (`docs/JANELAS_POR_CANAL.md`), não uma média do agregado
  — ver `results/RESULTADOS.md` e `results/tabela_validacao.csv` (colunas `roll_classificacao`/
  `pitch_classificacao`) para a distinção explícita.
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
scripts/         Entrypoints: 8 scripts de simulação (config única, seção 1), gerar_tabela_validacao.py,
                 gerar_resultados_md.py, fig_6_1..9 (uma figura por script).
results/         Saídas geradas (CSV, MD, PDF). Regenerado a cada execução, gitignored.
baseline/        Saídas numéricas congeladas para comparação (tag baseline-pre-cleanup).
docs/            ACHADOS_AUDITORIA (base factual desta fase), REPRO_LOG, INVENTARIO_LOGS,
                 RASTREABILIDADE, AUDITORIA_ENTRADA, DIVERGENCIA_PARAMETROS, CIRCULARIDADE,
                 DECISOES (registro datado de todas as decisões estruturais).
_attic/          Quarentena: material encontrado solto na raiz, não deletado. Ver _attic/README.md.
```
