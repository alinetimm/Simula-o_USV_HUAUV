# Achados da Auditoria — base factual para as próximas fases

**Como usar este documento.** Ele carrega resultados obtidos fora do repositório, a partir dos
logs brutos, do desenho técnico do USV e da dissertação defendida. Nada disto é derivável do
código atual. Leia por inteiro antes de qualquer alteração. Cada número tem sua origem marcada:

- `[DESENHO]` cota do desenho técnico do USV
- `[DISSERTAÇÃO]` seção 3.1.2 da dissertação defendida
- `[LOG]` medido nos logs ArduRover de 13/05/2026
- `[CALCULADO]` derivado dos anteriores, com a fórmula indicada

---

## 1. Resumo do que mudou

O modelo passou a **prever** os ensaios. Antes desta auditoria, `GM_T` era um valor digitado e
ajustado ao próprio log que ele deveria validar. Agora ele é derivado da geometria do casco, e
com ele o modelo reproduz três grandezas medidas sem nenhum parâmetro ajustado.

A causa do problema anterior foi identificada: o `I_wp` extraído do CAD na dissertação está
subestimado por um fator de 3,5.

---

## 2. Geometria verificada `[DESENHO]`

| grandeza | valor |
|---|---|
| comprimento do flutuador, `L` | 1276,16 mm |
| boca do convés, `B` | 1000 mm |
| diâmetro do flutuador | Ø220 mm |
| **separação entre linhas de centro dos flutuadores, `s`** | **601 mm** |
| vão livre entre superfícies, na estação da cota | 411 mm |

O desenho é internamente consistente: 601 − 411 = 190 mm, que é a largura do flutuador naquela
estação, compatível com um Ø220 imerso a ~60 mm de calado.

**Atenção a um erro recorrente:** o que entra no cálculo de `I_wp` pelo teorema dos eixos
paralelos é a distância **entre centros** (601 mm), não o vão livre (411 mm). E `B` = 1000 mm é a
boca do **convés**, não a separação dos flutuadores. Uma versão anterior desta análise usou
`s = B − diâmetro = 800 mm` e chegou a valores errados.

---

## 3. Conjunto hidrostático fechado

Barco **modificado**, com a caixa de hardware a ré e centralizada.

| grandeza | valor | origem |
|---|---|---|
| `m_usv` | 24,37838 kg | CAD, já no código |
| `rho_water` | 1025 kg/m³ | `[DISSERTAÇÃO]` |
| volume deslocado `V` | 0,0237838 m³ | `[CALCULADO]` `m/ρ` |
| calado de equilíbrio | 64,6 mm | `[CALCULADO]` segmento circular Ø220 |
| boca na linha d'água `b` | 200,4 mm | `[CALCULADO]` idem |
| `A_wp` | 0,5116 m² | `[CALCULADO]` `2·L·b` |
| `I_wp` | 0,04791 m⁴ | `[CALCULADO]` `2·(L·b³/12 + L·b·(s/2)²)` |
| `I_L` | 0,06943 m⁴ | `[CALCULADO]` `2·(b·L³/12)` |
| `BM_T` | 2,014 m | `[CALCULADO]` `I_wp/V` |
| `BM_L` | 2,919 m | `[CALCULADO]` `I_L/V` |
| `KB` (magnitude) | 0,0841 m | `[DISSERTAÇÃO]` |
| `KG` | 0,1328 m | `[CALCULADO]` 0,12 do CAD + caixa de hardware |
| **`GM_T`** | **1,966 m** | `[CALCULADO]` `KB + BM_T − KG` |
| **`GM_L`** | **2,870 m** | `[CALCULADO]` `KB + BM_L − KG` |
| `I_xx`, `I_yy`, `I_zz` | 3,95093 / 2,24630 / 5,86435 kg·m² | CAD, já no código |
| massa adicional em rotação | 10% da inércia | convenção já usada no código (`MA[3,3]=0.1*Ixx`) |

**Sensibilidade à cota `s`:** com 580 mm em vez de 601, `GM_T` cai para 1,832 m e o período
previsto de roll sobe de 0,604 para 0,626 s. A conclusão não muda.

**O `diam_casco = 0.20` do código está numericamente correto.** Ele representa a boca na linha
d'água, calculada em 200,4 mm, e não o diâmetro do flutuador. O nome da variável é enganoso, o
valor não. O `A_wp` do código erra 0,2%. Não corrigir para 0,220.

**`GM_L` no código está 2,65.** O valor correto é 2,870 m. Diferença de 8%.

---

## 4. Por que o `GM_T` da dissertação está errado

`[DISSERTAÇÃO]` seção 3.1.2 declara `I_wp` = 0,0137 m⁴, obtido de uma chapa de espessura
infinitesimal no CAD, e chega a `GM_T` ≈ 0,603 m.

A geometria do desenho dá `I_wp` = 0,04791 m⁴. Para que 0,0137 fosse correto, a separação entre
flutuadores teria de ser 311 a 343 mm, que não corresponde a nenhuma cota. A hipótese mais
provável é que o plano de corte no Fusion não capturou os dois flutuadores por inteiro.

**Inconsistência adicional na dissertação, a registrar como pendente de errata:** com
`I_wp` = 0,0137 e `V` = 0,02145, `BM` = 0,6387 m. Aplicando `GM = (KB + BM) − KG`:

- com `KB` = **+**0,0841 → 0,6028 m, que é o valor publicado
- com `KB` = **−**0,0841, como o texto reporta → 0,4346 m

O número publicado só é reproduzível com `KB` positivo, enquanto o texto o reporta negativo.
Isso afeta a análise de sensibilidade da Figura 42, que identifica `GM_T` como o parâmetro mais
influente do modelo.

---

## 5. As três predições validadas

Nenhum parâmetro abaixo foi ajustado aos dados que ele reproduz. Entradas: geometria do desenho,
massas do CAD, posição nominal do pad. `m_HUAUV` = 10,0 kg, pad em diagonal frontal direita,
`y` = `B`/4 = 0,250 m a boreste, `x` = `L`/4 = 0,319 m à proa.

### 5.1 Período natural de roll

`T = 2π·√(I_xx·1,1 / (ρ·g·V·GM_T))`

| previsto | medido `[LOG]` | erro |
|---|---|---|
| 0,604 s | 0,580 s | **4%** |

Com o `GM_T` = 0,603 da dissertação o previsto seria 1,091 s, erro de 88%. O período discrimina
entre as duas hipóteses de forma inequívoca, e não depende da excentricidade do pouso.

### 5.2 Degrau estático de roll

`sin(φ) = m_HUAUV·y / ((m_usv + m_HUAUV)·GM_T)` → **previsto 2,12°**

| evento | medido `[LOG]` | erro |
|---|---|---|
| `00000178` t=284 s | 2,12° | 0% |
| `00000181` t=207 s | 2,16° | 2% |
| `00000180` t=180,4 s (inverso, decolagem) | −2,07° | −2% |
| `00000180` t=129,9 s | 2,31° | 9% |

### 5.3 Degrau estático de pitch

`sin(θ) = m_HUAUV·x / ((m_usv + m_HUAUV)·GM_L)` → **previsto 1,85°** com `x` = 0,319 m

| evento | medido `[LOG]` | erro |
|---|---|---|
| `00000180` t=180,4 s | 1,87° | 1% |
| `00000180` t=129,9 s | 1,73° | −6% |
| `00000178` t=284 s | 1,57° | −15% |

Com `x` = 0,250 m o previsto cairia para 1,45° e os erros subiriam para 8% a 29%. O dado prefere
`x` = `L`/4 do flutuador.

### 5.4 Confirmação qualitativa dos sinais

Pouso à frente e a boreste produz roll positivo com pitch negativo. É exatamente o padrão medido.
Os eventos de sinal invertido, roll negativo com pitch positivo, são as decolagens do mesmo ponto.

---

## 6. Bug crítico a corrigir: viés de seleção no `detect_event`

`detect_event` em `scripts/Overlay_SimVsExp.py` retorna o degrau **máximo** do log. Isso enviesa a
análise para o evento menos representativo.

O evento usado hoje, `00000180` em t=66,8 s com degrau de 3,23°, é um dos dois anômalos. Ele
implica excentricidade de 38,9 cm, 56% além do `B`/4 nominal, e erra a predição em 52%. Os quatro
eventos que confirmam o modelo foram descartados por não serem o máximo.

**Correção:** retornar todos os degraus sustentados acima de 1,0°, separados por no mínimo 25 s,
em roll e em pitch, e parear os eventos dos dois canais por proximidade temporal.

---

## 7. Inventário de eventos `[LOG]`

Os seis logs ArduRover são de **13/05/2026**, de 13:53:33 a 14:10:49, semana GPS 2418, nas
coordenadas da FURG. Uma única sessão, seis arquivos por rotação de log a cada ciclo de armamento.
`ATT` a 50 Hz.

Trinta degraus sustentados acima de 1,0°, detectados com janela de 8 s antes, 5 s depois, folga de
1 s e separação mínima de 25 s.

| log | hora GPS | degraus de roll | degraus de pitch |
|---|---|---|---|
| `00000178` | 13:53:33 | +2,12 / −3,17 | −1,57 / −2,98 |
| `00000179` | 13:55:47 | +1,42 / −1,71 | −1,10 |
| `00000180` | 13:57:30 | +3,23 / +2,31 / −2,07 / −1,94 | −1,78 / −2,47 / −1,73 / +1,87 / +1,87 |
| `00000181` | 14:03:18 | +2,16 | +2,52 |
| `00000182` | 14:04:47 | nenhum | nenhum |
| `00000183` | 14:10:49 | +3,37 / −1,72 / +1,93 / +1,85 / +1,68 / +43,47 | −2,83 / −5,41 / −2,76 / −2,94 / +2,79 / −4,43 |

O evento de +43,47° em `00000183` é o recolhimento do barco no fim da sessão, não um pouso.

---

## 8. Condições de contorno medidas `[LOG]`

**Atuação nula.** Em `00000180`, `THR.ThrOut` e `STER.SteerOut` são zero nas 1609 amostras, e
`RCOU` C1 e C3 estão travados em 1500 µs do começo ao fim. O barco esteve passivo o log inteiro.
Consequência: os degraus não podem ser artefato de manobra, e a resposta observada é a da planta
em malha aberta, sem contaminação por controlador. Confirmar se vale para os outros cinco logs.

**Piso de ruído ambiente**, janela quiescente antes do primeiro evento de `00000180`:

| canal | desvio padrão | pico a pico | SNR do degrau nominal |
|---|---|---|---|
| roll | 0,520° | 2,44° | 6,2 |
| pitch | 0,769° | 3,04° | 2,3 |

A janela quiescente tem apenas 8,7 s. Não fazer análise espectral em janela menor que 60 s.

**Janela de deriva contaminada.** No evento de t=66,8 s de `00000180`, a excursão de yaw é de 3°
em `FAST_WIN` contra 17° em `DRIFT_WIN`, com o barco transladando a ~0,4 m/s e rumo GPS instável.
A deriva lenta pós-evento mede abatimento, não acomodação hidrostática. Não usar `DRIFT_WIN` para
estimar `GM_T`.

**Sem decaimento livre.** A oscilação pós-degrau não é um decaimento limpo: o período disperso em
38% a 52% e as amplitudes não decaem monotonicamente, com `ζ` saindo indefinido ou negativo. Há
excitação persistente por ondas. O amortecimento permanece como parâmetro ajustado e deve ser
declarado como tal.

**`AHRS_TRIM_X` = −0,1216 rad** (−6,97°). Não afeta `measure_step`, que trabalha em diferença, mas
invalida qualquer uso de atitude absoluta. Verificar se algum script usa atitude absoluta.

---

## 9. O que NÃO deve ser alterado

- `data/raw/` é imutável. Os seis `.BIN` têm md5 conferido contra o espelho pré-reorganização.
- Não alterar `diam_casco = 0.20` para 0,220. Ver seção 3.
- Não editar os números da dissertação em nenhum documento do repositório. As divergências são
  registradas como pendentes de errata, não corrigidas silenciosamente.
- Não apagar `baseline/` nem `baseline_v1/`. Eles são a referência de regressão.
- Não remover as violações já registradas em `INVARIANTES.md`. Elas mudam de estado, não desaparecem.

---

## 10. Itens abertos

1. **Dois eventos anômalos**, `00000180` t=66,8 s (3,23°) e `00000183` t=375 s (3,37°), implicam
   excentricidade de 38,9 cm contra os 25,0 cm nominais, razão 1,56. Hipóteses: posição de pouso
   mais externa naquelas corridas, toque parcial com repique, ou evento que não é pouso.
   Registrar, não descartar.
2. **`00000182` sem nenhum evento detectado.** Verificar se o `ATT` está degradado ou curto demais.
3. **Sinais de acoplamento invertidos em `Analise_Sensibilidade_2.0.py`**, já registrados em fase
   anterior. Pendente de errata.
4. **Oito cópias do modelo 6-GDL** com constantes divergentes. Unificação pendente.
5. **`metricas_validacao.csv` transcrito à mão** e `DIST_AMPLITUDES` calibrado do log de validação,
   ambos já registrados em `INVARIANTES.md`.

---

## 11. Critério de aceitação

Uma fase que use este documento só está concluída quando:

- `src/hydro.py` reproduz, com `m`=24,37838, `rho`=1025, `L`=1,27616, `s`=0,601, `d`=0,220,
  `KG`=0,1328: calado 64,6 mm, `b` 200,4 mm, `A_wp` 0,5116 m², `I_wp` 0,04791 m⁴, `GM_T` 1,966 m,
  `GM_L` 2,870 m. Tolerância de 0,5%.
- `src/predicao.py` reproduz, com `m_HUAUV`=10,0, `y`=0,250, `x`=0,319: roll 2,12°, pitch 1,85°,
  período de roll 0,604 s. Tolerância de 0,5%.
- Nenhum script contém `GM_T`, `GM_L`, `A_wp` ou `I_wp` como constante digitada.
- A tabela de validação reproduz os erros da seção 5: roll de 0% a 9% em quatro eventos, pitch de
  −15% a +1% em três eventos, período 4%.
- Toda diferença em relação a `baseline/` está explicada por escrito.

## 12. Correção — incoerência entre predição analítica e simulação 6-GDL

Detectada em 2026-07-27, depois da fase que implementou src/hydro.py e src/predicao.py.

### 12.1 O termo restaurador usa a massa errada

`scripts/Overlay_SimVsExp.py` linha 142 calcula o momento restaurador como
`gv[3] = GM_T·m_usv·g·sin(phi)`. Quando o HUAUV está pousado, o volume deslocado
suporta `m_usv + m_HUAUV` = 34,378 kg, não `m_usv` = 24,378 kg. A rigidez em roll
está subestimada em 41%.

Prova aritmética: o equilíbrio analítico impresso pelo script, 2,99°, é
exatamente 2,12° × (34,378 / 24,378) = 2,9897°, onde 2,12° é a predição de
`src/predicao.py`, que usa a massa total. O mesmo vale para pitch: 2,61° =
1,85° × 1,41.

Correto: `gv[3] = GM_T·(m_usv + m_pousado(t))·g·sin(phi)`, com `m_pousado(t)`
igual a `m_HUAUV` enquanto o veículo está no convés e zero antes do contato.
A rigidez restauradora muda no instante do toque, e essa mudança é parte da
física do evento.

`src/predicao.py` já está correto e NÃO deve ser alterado.

### 12.2 Braço de alavanca trocado nas figuras 6.5 e 6.6

`scripts/fig_6_5_convergencia_gmt.py` define `R_PAD_Y = 1.27616/4` e
`scripts/fig_6_6_sensibilidade.py` define `Y_PAD = 1.27616/4`. Isso é `L/4`,
o braço longitudinal. O braço transversal do roll é `B/4` = 1,000/4 = 0,250 m.
Ambos também usam `M_USV` no lugar de `M_USV + M_HUAUV`, mesma causa de 12.1.

### 12.3 Discrepância de medição no pitch

Para o evento de `00000180.BIN` em t=66,8 s, `measure_step` em
`Overlay_SimVsExp.py` reporta pitch = +0,52° e classifica INCONCLUSIVO,
enquanto `detectar_degraus` em `src/eventos.py` reporta −1,78°. Sinal e
magnitude divergem. Não reconciliado.

### 12.4 Critérios de aceitação adicionais

Todo trabalho posterior a esta seção só está concluído quando, além da seção 11:

- O equilíbrio estático da simulação 6-GDL, com o HUAUV pousado no offset
  nominal, reproduz a predição de `src/predicao.py` dentro de 1%.
  Alvos: roll 2,12°, pitch 1,85°.
- Todo script que calcula braço de alavanca para roll usa `B/4`, e para pitch
  usa `L/4`. Verificar um a um.
- Todo cálculo de rigidez restauradora com o HUAUV pousado usa
  `m_usv + m_HUAUV`. Verificar um a um.
- `measure_step` e `detectar_degraus` produzem o mesmo degrau, em sinal e
  magnitude dentro de 10%, para o mesmo evento. Se não produzirem, a causa
  deve ser identificada antes de qualquer número ser reportado.

  ## 13. Correção — degrau versus rampa, e escopo real da validação

### 13.1 O detector não distingue degrau de rampa

`src/eventos.py:detectar_degraus` compara a mediana de uma janela anterior com a
de uma posterior. Numa rampa de inclinacao k, isso devolve k vezes a distancia
entre os centroides das janelas, mesmo sem existir transicao alguma. O detector
reporta "degrau" em cima de qualquer deriva sustentada.

`docs/RASTREABILIDADE.md` secao 7 registrou que o pitch em torno do evento de
00000180.BIN t=66,8s e uma deriva em V (+7,15 -> +2,8 -> +5 graus), nao um
degrau. Isso coloca sob suspeita os tres eventos de pitch da secao 5.3.

DISCRIMINANTE: num degrau, delta e invariante a largura das janelas. Numa rampa,
delta cresce linearmente com ela. Rodar o detector com (pre, post) = (4, 2.5),
(8, 5) e (16, 10) separa os dois casos sem ambiguidade. Teste complementar:
ajustar uma reta na janela anterior e na posterior separadamente; num degrau
ambas as inclinacoes sao proximas de zero.

Aplicar aos DOIS canais e a TODOS os eventos, nao so ao pitch.

### 13.2 Escopo real do que esta validado

results/tabela_validacao.csv nao mudou quando a fisica do termo restaurador foi
corrigida, porque ela depende apenas de src/hydro.py, src/predicao.py e
src/eventos.py. Ou seja, a tabela NAO testa o modelo 6-GDL: testa a derivacao
hidrostatica e a formula de equilibrio estatico.

VALIDADO: hidrostatica derivada da geometria; resposta estatica de equilibrio em
roll; periodo natural de roll.
NAO VALIDADO: amortecimento, Coriolis, acoplamento entre graus de liberdade,
efeito de solo, heave, surge, sway, yaw. O periodo e o unico observavel dinamico
testado, e nao depende do amortecimento nem dos termos cruzados.

Isto pertence a secao 1 do README, nao a de limitacoes.

### 13.3 Fator composto da errata da dissertacao

Rigidez restauradora GM_T x massa, condicao pousada, configuracao original
(m_usv = 21,987 kg, m_HUAUV = 10,0 kg):

  dissertacao, como codificado : 0,603 x 21,987 = 13,26
  correto (GM_T geometrico 2,145 para essa massa) : 2,145 x 31,987 = 68,60
  fator : 5,2

As inclinacoes previstas na analise de sensibilidade sao cerca de cinco vezes
maiores que o correto. Confirmar contra os valores publicados na Figura 42 antes
de redigir a errata.

### 13.4 Bloqueios que foram conflados

A ausencia de KG validado para a configuracao de 21,987 kg impede substituir
GM_T nos 6 scripts restantes. NAO impede corrigir o bug de massa: a massa no
termo restaurador e independente de GM_T. Os dois sao ortogonais e o bug de massa
e corrigivel nos 8 scripts imediatamente.

### 13.5 Criterios de aceitacao adicionais

- Todo evento reportado na tabela de validacao passou pelo teste de largura de
  janela da secao 13.1, e a coluna de classificacao distingue DEGRAU de RAMPA.
- Nenhum evento classificado RAMPA e usado como evidencia de validacao.
- Os 8 scripts usam m_usv + m_pousado(t) no termo restaurador.
- A secao 1 do README declara explicitamente quais graus de liberdade e quais
  termos do modelo estao validados e quais nao estao.