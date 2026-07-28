# Degrau ou rampa? — metodologia corrigida (gap=4,0s, janelas simétricas)

Este documento substitui integralmente a versão anterior (commit `de710b5`),
invalidada pelo usuário: `docs/ACHADOS_AUDITORIA.md` seção 13.1 especificava
`gap=1,0s` e pares de janela `(4, 2,5)`, `(8, 5)`, `(16, 10)`, deixando apenas
1,5s de dado após o evento na janela mais estreita. O período natural de roll
é 0,604s (seção 5, ACHADOS); a acomodação a 5% de um sistema de segunda ordem
com esse período leva de **1,9s** (`ζ=0,15`) a **5,8s** (`ζ=0,05`). A janela
estreita media o transiente, não o nível assentado — por isso `|delta|`
crescia da janela estreita para a larga mesmo em cima de um degrau
verdadeiro, e por isso 17 dos 18 veredictos RAMPA da versão anterior
dispararam só por causa da janela estreita não cobrir a acomodação. Nenhuma
das duas leituras oferecidas naquele relatório era válida.

Este documento é puramente diagnóstico: **não altera `src/eventos.py`, a
tabela nem as figuras.**

**Atualização 2026-07-28 (`docs/DECISOES.md`)**: duas mudanças, cobertas na
seção 7 abaixo. (a) O SNR usado na classificação trocou de `σ` bruto para
`SE(delta)=σ√(2τ/W)`, com `τ` medido por autocorrelação
(`docs/TAU_EMPIRICO.md`) — nenhum veredito dos 26 eventos classificáveis
mudou, verificado evento a evento, não assumido. (b) A janela de
**amplitude** (não a de discriminação, que continua `W=6/W=12` para os dois
canais neste documento) passou a ser específica por canal — roll `W=6s`,
pitch `W=12s` (`docs/JANELAS_POR_CANAL.md`) — implementada em
`src/eventos.py` e refletida em `results/tabela_validacao.csv`, que agora é
a fonte oficial de amplitude por evento, não a tabela da seção 3 abaixo (que
continua válida como diagnóstico de discriminação degrau-vs-rampa, com `W`
igual para os dois canais por desenho).

## 1. Metodologia

- **Gap = 4,0s** de cada lado do evento — exclui a subida abrupta do degrau
  (que dura frações de segundo a poucos segundos nos eventos observados).
  É a **largura da janela**, não o gap, que precisa ultrapassar o tempo de
  acomodação para medir o nível assentado.
- **Janelas simétricas W = 3, 6 e 12s** dos dois lados do evento:
  antes = `[tc-gap-W, tc-gap)`, depois = `(tc+gap, tc+gap+W]`.
  `W=12s` ultrapassa com folga até o pior caso de acomodação (5,8s, `ζ=0,05`).
  `W=6s` cobre amortecimento moderado (`ζ≈0,10`) mas não o pior caso. `W=3s`
  ainda captura parte do transiente na maioria dos cenários de amortecimento
  — serve de contraste, não de medida confiável isolada.
- **Delta** = mediana do sinal suavizado (`uniform_filter1d`, janela 25
  amostras) na janela depois, menos mediana na janela antes.
- **Inclinações** ajustadas por `np.polyfit` grau 1, separadamente nas
  janelas antes e depois, sempre em `W=12s` (a mais larga disponível — usar a
  mesma largura nas duas pontas evita comparar inclinações medidas em
  intervalos de tamanhos diferentes).
- **SEM_JANELA_SUFICIENTE**: quando o log não comporta `W=12s` simétrico a
  partir do gap (evento perto do início/fim do log, ou perto de outro
  evento), o evento é reportado com o maior `W` que efetivamente coube — os
  deltas maiores nunca são extrapolados a partir de dados que não existem.

## 2. Classificação (ordem de precedência)

1. **INDISCRIMINAVEL** — `SNR = |delta(W=6)| / σ_canal < 3,0`. O teste não
   tem poder estatístico neste nível de ruído; não é classificado como rampa
   nem como degrau.
2. **RAMPA** — `|delta|` cresce mais de 60% de `W=6` para `W=12` **E** as
   duas inclinações ajustadas em `W=12` superam 0,1°/s **E** têm o mesmo
   sinal.
3. **DEGRAU** — `|delta|` varia menos de 25% entre `W=6` e `W=12` **E** as
   duas inclinações em `W=12` ficam abaixo de 0,1°/s em módulo.
4. **AMBIGUO** — o resto.

`σ_roll = 0,520°`, `σ_pitch = 0,769°` (seção 8, ACHADOS). SNR usa
`delta(W=6)` porque é a menor janela em que a acomodação de amortecimento
moderado já terminou; ainda assim o SNR é reportado ao lado de cada veredito
para que a leitura não dependa dessa escolha às cegas.

**Decisões de projeto não fixadas explicitamente pelo usuário, registradas
aqui**: (a) as inclinações usadas nos testes de RAMPA/DEGRAU são sempre as de
`W=12` (a mais larga disponível, mais robusta a ruído de curto prazo);
(b) o SNR usa `delta(W=6)`, não `delta(W=12)` nem `delta(W=3)`.

## 3. Tabela completa — 38 eventos (largura de janela)

Cada canal é avaliado no **seu próprio instante** detectado por
`detectar_degraus` (não no instante médio pareado), reproduzindo exatamente o
método de `results/tabela_validacao.csv`.

| log | canal | tc (s) | Wmax (s) | Δ(W=3) | Δ(W=6) | Δ(W=12) | incl.antes(W=12) | incl.depois(W=12) | SNR | Classificação |
|---|---|---|---|---|---|---|---|---|---|---|
| 178 | roll  | 284,1 | 12,0 | +1,63 | +1,81 | +1,89 | -0,050 | +0,053 | 3,5  | **DEGRAU** |
| 178 | roll  | 333,0 | 1,2  | —     | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=1,2s) |
| 178 | pitch | 280,8 | 12,0 | -0,48 | -0,59 | -0,31  | -0,078 | +0,127 | 0,8  | INDISCRIMINAVEL |
| 178 | pitch | 316,8 | 12,0 | -2,93 | -2,25 | -1,78  | -0,057 | +0,240 | 2,9  | INDISCRIMINAVEL |
| 179 | roll  | 64,3  | 4,0  | +2,16 | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=4,0s) |
| 179 | roll  | 94,1  | 8,0  | -1,17 | -1,05 | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=8,0s) |
| 179 | pitch | 100,8 | 1,3  | —     | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=1,3s) |
| 180 | roll  | 66,8  | 9,7  | +3,15 | +3,03 | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=9,7s) |
| 180 | roll  | 129,9 | 12,0 | +2,00 | +1,73 | +1,18  | -0,051 | -0,150 | 3,3  | AMBIGUO |
| 180 | roll  | 180,4 | 12,0 | -1,62 | -1,94 | -0,36  | -0,016 | +0,230 | 3,7  | AMBIGUO |
| 180 | roll  | 207,1 | 2,9  | —     | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=2,9s) |
| 180 | pitch | 61,2  | 4,1  | -2,30 | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=4,1s) |
| 180 | pitch | 88,6  | 12,0 | -2,99 | -2,89 | -2,10  | +0,074 | +0,136 | 3,8  | AMBIGUO |
| 180 | pitch | 132,3 | 12,0 | -2,12 | -0,68 | +0,29  | +0,164 | +0,061 | 0,9  | INDISCRIMINAVEL |
| 180 | pitch | 183,3 | 12,0 | +1,41 | +0,78 | +0,59  | +0,019 | -0,203 | 1,0  | INDISCRIMINAVEL |
| 180 | pitch | 209,0 | 1,0  | —     | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=1,0s) |
| 181 | roll  | 207,4 | 12,0 | +2,07 | +1,98 | +2,10  | +0,024 | +0,016 | 3,8  | **DEGRAU** |
| 181 | pitch | 200,6 | 9,3  | +2,91 | +1,02 | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=9,3s) |
| 183 | roll  | 375,6 | 12,0 | +4,61 | +5,27 | +5,81  | +0,040 | +0,126 | 10,1 | AMBIGUO |
| 183 | roll  | 404,1 | 12,0 | -2,61 | -1,80 | -0,58  | +0,259 | +0,059 | 3,5  | AMBIGUO |
| 183 | roll  | 448,3 | 12,0 | +1,56 | +1,57 | +1,08  | -0,006 | -0,168 | 3,0  | AMBIGUO |
| 183 | roll  | 477,0 | 12,0 | +1,48 | +1,34 | +0,96  | -0,015 | -0,075 | 2,6  | INDISCRIMINAVEL |
| 183 | roll  | 563,0 | 12,0 | +2,20 | +1,85 | +1,32  | +0,036 | -0,126 | 3,6  | AMBIGUO |
| 183 | roll  | 608,3 | 12,0 | +1,26 | +0,72 | +0,40  | -0,016 | -0,143 | 1,4  | INDISCRIMINAVEL |
| 183 | roll  | 663,0 | 12,0 | +1,43 | +0,88 | -0,14  | -0,145 | -0,135 | 1,7  | INDISCRIMINAVEL |
| 183 | roll  | 702,6 | 12,0 | -1,47 | -1,71 | -1,37  | +0,036 | +0,110 | 3,3  | AMBIGUO |
| 183 | roll  | 738,7 | 1,0  | —     | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=1,0s) |
| 183 | pitch | 324,0 | 10,1 | -3,08 | -3,06 | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=10,1s) |
| 183 | pitch | 369,8 | 12,0 | -4,37 | -2,89 | -3,15  | +0,035 | +0,154 | 3,8  | AMBIGUO |
| 183 | pitch | 403,2 | 12,0 | -2,70 | -2,13 | -1,57  | +0,283 | +0,227 | 2,8  | INDISCRIMINAVEL |
| 183 | pitch | 447,5 | 12,0 | -1,85 | -1,54 | -0,73  | +0,035 | +0,146 | 2,0  | INDISCRIMINAVEL |
| 183 | pitch | 472,5 | 12,0 | -1,60 | -1,28 | -0,74  | -0,002 | +0,129 | 1,7  | INDISCRIMINAVEL |
| 183 | pitch | 502,2 | 12,0 | +3,00 | +2,81 | +2,27  | -0,065 | -0,103 | 3,7  | AMBIGUO |
| 183 | pitch | 569,0 | 12,0 | -0,96 | -0,58 | -0,38  | +0,098 | -0,044 | 0,8  | INDISCRIMINAVEL |
| 183 | pitch | 598,0 | 12,0 | -2,89 | -0,35 | +0,68  | +0,148 | +0,109 | 0,5  | INDISCRIMINAVEL |
| 183 | pitch | 642,8 | 12,0 | +2,60 | +2,07 | +1,81  | -0,005 | -0,076 | 2,7  | INDISCRIMINAVEL |
| 183 | pitch | 685,7 | 12,0 | +3,25 | +2,90 | +0,75  | -0,245 | -0,126 | 3,8  | AMBIGUO |
| 183 | pitch | 738,3 | 1,4  | —     | —     | —      | —      | —      | n/d  | SEM_JANELA_SUFICIENTE (Wmax=1,4s) |

**Contagens**: DEGRAU 2/38, AMBIGUO 11/38, INDISCRIMINAVEL 13/38,
SEM_JANELA_SUFICIENTE 12/38. **Nenhum evento é classificado RAMPA** sob a
metodologia corrigida — a categoria RAMPA da versão anterior era inteiramente
um artefato da janela curta, exatamente como o usuário diagnosticou.

## 4. Teste independente de razão roll:pitch

Um pouso real em `(x, y)` (offset do centro de massa do HUAUV em relação ao
centro do convés, eixos longitudinal/transversal) produz, no equilíbrio
estático:

```
|pitch/roll| = (x/GM_L) / (y/GM_T)
```

Para o pad nominal `(x,y) = (L/4, B/4) = (0,319, 0,250)m`, isso vale
`(0,319/2,870)/(0,250/1,966) = 0,874`. Este teste **não depende de janela**
— usa o delta no maior `W` simétrico disponível (até 12s) para cada canal,
no seu próprio instante, e compara a razão de magnitudes. Eventos cujos
degraus de roll e pitch têm o **mesmo sinal** estão em outro quadrante de
pouso (o par nominal produz sinais opostos — seção 5.4, ACHADOS) e não são
comparados a 0,874; para eles é reportado o `x/y` que a razão medida
implicaria.

| log | tr (s) | tp (s) | roll | pitch | Wr | Wp | razão \|p/r\| | desvio de 0,874 | quadrante |
|---|---|---|---|---|---|---|---|---|---|
| 178 | 284,1 | 280,8 | +1,89 | -0,31 | 12,0s | 12,0s | 0,161 | -81,6% | nominal |
| 179 | 94,1  | 100,8 | -1,00 | -1,72 | 8,0s  | 1,3s  | — | — | **mesmo sinal** → x/y=2,501 (nominal 1,276) |
| 180 | 66,8  | 61,2  | +2,79 | -2,48 | 9,7s  | 4,1s  | 0,887 | +1,5% | nominal |
| 180 | 129,9 | 132,3 | +1,18 | +0,29 | 12,0s | 12,0s | — | — | **mesmo sinal** → x/y=0,361 (nominal 1,276) |
| 180 | 180,4 | 183,3 | -0,36 | +0,59 | 12,0s | 12,0s | 1,646 | +88,3% | nominal |
| 180 | 207,1 | 209,0 | -1,58 | +2,27 | 2,9s  | 1,0s  | 1,437 | +64,4% | nominal (mas Wr,Wp << 12) |
| **181** | **207,4** | **200,6** | **+2,10** | **+0,24** | 12,0s | 9,3s | — | — | **mesmo sinal** → x/y=0,167 (nominal 1,276) — evento citado pelo usuário |
| 183 | 375,6 | 369,8 | +5,81 | -3,15 | 12,0s | 12,0s | 0,542 | -38,0% | nominal |
| 183 | 404,1 | 403,2 | -0,58 | -1,57 | 12,0s | 12,0s | — | — | **mesmo sinal** → x/y=3,964 (nominal 1,276) |
| 183 | 448,3 | 447,5 | +1,08 | -0,73 | 12,0s | 12,0s | 0,670 | -23,3% | nominal |
| 183 | 477,0 | 472,5 | +0,96 | -0,74 | 12,0s | 12,0s | 0,779 | -10,9% | nominal |
| 183 | 563,0 | 569,0 | +1,32 | -0,38 | 12,0s | 12,0s | 0,288 | -67,1% | nominal |
| 183 | 738,7 | 738,3 | +65,24| -4,02 | 1,0s  | 1,4s  | 0,062 | -93,0% | nominal (Wr,Wp minúsculas — evento de perturbação grande, provavelmente colisão, não pouso suave) |

**Leitura**: nenhum dos pares "nominais" (sinais opostos) reproduz 0,874 com
proximidade — os desvios variam de +1,5% a -93%. Só um par (180@66,8/61,2)
chega perto (+1,5%), e é justamente um dos poucos com janela reduzida em
ambos os canais (Wr=9,7s, Wp=4,1s), o que enfraquece a confiança nesse
próprio acerto. Isso sugere que **a razão teórica de pouso pontual rígido em
`(L/4,B/4)` não está sendo reproduzida com fidelidade por nenhum evento
individual** — nem quando os sinais têm a orientação esperada. Quatro pares
têm sinais iguais, indicando pouso em outro quadrante (ou, alternativamente,
que pelo menos um dos dois deltas envolvidos está dominado por ruído e não
reflete o sinal físico real — ver nota abaixo).

**Nota de cautela sobre os pares de sinal igual**: em três dos quatro casos
(179@94,1/100,8; 180@129,9/132,3; 181@207,4/200,6), o canal pitch tem SNR
baixo ou janela insuficiente (180@132,3 tem SNR=0,9, INDISCRIMINAVEL na
tabela da seção 3; 181@200,6 e 179@100,8 não têm SNR calculável por falta de
`W=12`). Um delta de pitch dominado por ruído pode ter o sinal errado por
acaso, o que faria um par realmente "nominal" (sinais opostos) aparecer como
"mesmo sinal" por erro de medição, não por geometria. O par
**181@207,4/200,6 é exatamente o evento citado pela correção do usuário**
(`00000181 t≈204`) — e é também o caso onde essa cautela mais se aplica: o
canal roll é DEGRAU sólido (SNR=3,8), mas o pitch parceiro tem janela
incompleta (9,3s) e delta instável entre W=3 (+2,91) e W=6 (+1,02) — uma
queda de 65%, sinal de que a estimativa de pitch aqui não é confiável mesmo
antes de discutir sinal.

Também notável: o par 180@129,9/132,3 tinha sinais **opostos** na análise
anterior contaminada por `gap=1,0` (achado da versão anterior deste
documento) e passou a **mesmo sinal** nesta análise corrigida — o pitch não
só encolheu de magnitude como trocou de sinal ao usar uma janela
adequadamente assentada. Isso reforça que medições de pitch de baixo SNR não
são confiáveis nem em magnitude nem em sinal.

## 5. Poder do teste (resumo — detalhamento em `docs/PODER_DO_TESTE.md`)

Modelando o ruído ambiente com tempo de correlação `τ = 1/f_pico` (picos FFT
mais baixos citados em `scripts/Validacao_2026.py`: roll 0,19Hz → τ=5,26s;
pitch 0,13Hz → τ=7,69s), o menor degrau discriminável em `W=12s`, `k=3`
(mesmo limiar de SNR usado acima) é **1,461° para roll** (abaixo do previsto
2,12° — discriminável) e **2,612° para pitch** (acima do previsto 1,85° —
**não discriminável, mesmo em princípio**). Isso explica por que os três
eventos centrais de pitch são INDISCRIMINAVEL nesta análise: não é falta de
sorte nestes eventos específicos, é que o teste, com este nível de ruído
ambiente e esta correlação temporal, não tem poder suficiente para o degrau
de pitch previsto em nenhuma largura de janela testada.

## 6. Síntese — sete eventos centrais (seção 5, ACHADOS)

| Evento | Veredito de largura | SNR | Veredito de razão | Classificação final |
|---|---|---|---|---|
| roll 178@284,1 | **DEGRAU** (Δ estável 1,63→1,81→1,89; inclinações \|·\|<0,1°/s) | 3,5 | par com pitch@280,8: 0,161 (desvio -81,6% do nominal) | **DEGRAU confirmado estatisticamente.** Razão não é interpretável porque o parceiro pitch é INDISCRIMINAVEL (SNR 0,8) — o desvio grande na razão reflete ruído do pitch, não evidência contra o roll. |
| pitch 178@280,8 | INDISCRIMINAVEL | 0,8 | ver acima (mesmo par) | **Sem poder estatístico.** Não é degrau nem rampa — o teste não discrimina neste SNR. Não serve como validação independente. |
| roll 180@129,9 | AMBIGUO (Δ cai 32% de W6→W12; inclinação depois=-0,150°/s excede 0,1) | 3,3 | par com pitch@132,3: **mesmo sinal** → x/y implicado=0,361 (nominal 1,276) | **AMBIGUO em largura, e geometria implicada distante do pad nominal.** O mais fraco dos quatro eventos de roll centrais — mas o parceiro pitch tem SNR baixo (0,9), então "mesmo sinal" pode ser ruído de pitch, não quadrante real. |
| pitch 180@132,3 | INDISCRIMINAVEL | 0,9 | ver acima (mesmo par) | **Sem poder estatístico.** |
| roll 180@180,4 | AMBIGUO (Δ cai 81% de W6→W12; inclinação depois=+0,230°/s excede 0,1) | 3,7 | par com pitch@183,3: 1,646 (desvio +88,3% do nominal) | **AMBIGUO em largura, e razão distante do nominal.** Segundo evento mais fraco entre os quatro de roll. |
| pitch 180@183,3 | INDISCRIMINAVEL | 1,0 | ver acima (mesmo par) | **Sem poder estatístico.** |
| roll 181@207,4 | **DEGRAU** (Δ estável 2,07→1,98→2,10; inclinações \|·\|<0,1°/s) | 3,8 | par com pitch@200,6: **mesmo sinal** → x/y implicado=0,167 (nominal 1,276) — evento citado pelo usuário | **DEGRAU confirmado estatisticamente; geometria implicada muito distante do pad nominal.** O parceiro pitch tem janela incompleta (9,3s) e delta instável (queda de 65% entre W=3 e W=6) — "mesmo sinal" aqui é mais provável reflexo de instabilidade de medição do pitch de baixo SNR do que um pouso genuinamente fora do pad nominal. |

**Resumo executivo**: dos quatro eventos de roll centrais, **2 são DEGRAU
estatisticamente sólido** (178@284,1 e 181@207,4 — os mesmos dois que
`results/tabela_validacao.csv` já usa como validação, com erros de 0% e -2%
frente à previsão de 2,12°) e **2 são AMBIGUO** (129,9 e 180,4 — nem
confirmados nem refutados como degrau pela largura de janela). **Nenhum é
RAMPA.** Dos três eventos de pitch centrais, **todos os três são
INDISCRIMINAVEL** — não por serem rampas disfarçadas, mas porque o teste,
dado o ruído ambiente medido, não tem poder estatístico para o tamanho de
degrau que a física prevê para pitch (seção 5 acima,
`docs/PODER_DO_TESTE.md`). O teste de razão roll:pitch não corrobora nem
refuta de forma limpa o pouso no pad nominal `(L/4,B/4)` em nenhum dos sete
eventos — os desvios da razão nominal são grandes mesmo nos pares de sinal
correto, e a metade dos pares de sinal igual envolve parceiros pitch de SNR
baixo o suficiente para que o sinal medido não seja confiável.

## 7. Revisão do SNR: `SE(delta)` em vez de `σ` bruto (2026-07-28)

`docs/DECISOES.md`, 2026-07-28: o SNR usado na seção 2 (`|delta(W=6)|/σ`)
subestima a incerteza real de uma diferença de duas medianas de janela,
porque não conta a correlação temporal do ruído ambiente. Trocado por
`SE(delta) = σ·√(2τ/W)`, com `τ_e` medido por autocorrelação
(`docs/TAU_EMPIRICO.md`: `τ_roll=2,590s`, `τ_pitch=2,934s`).

Como `SE(delta)` é uma função só de `(canal, W)`, não do evento individual,
a troca equivale a multiplicar o SNR antigo por um fator fixo por canal:
`σ/SE(delta) = √(6/(2τ))` — **1,076× para roll**, **1,011× para pitch** (o
`τ` medido é menor que `W=6s` nos dois canais, então `SE(delta)` é *menor*
que `σ` bruto, e o SNR novo é sistematicamente um pouco *maior* que o
antigo, não menor).

Recalculado evento a evento, para os 26 eventos que tinham classificação
(os 12 `SEM_JANELA_SUFICIENTE` não têm SNR em nenhuma das duas versões):

| log | canal | tc | SNR antigo (σ) | SNR novo (SE) | distância ao limiar 3,0 | classif. antiga | classif. nova | mudou? |
|---|---|---|---|---|---|---|---|---|
| 178 | roll  | 284,1 | 3,481 | 3,746 | 16,0% | DEGRAU | DEGRAU | não |
| 178 | pitch | 280,8 | 0,767 | 0,776 | 74,4% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 178 | pitch | 316,8 | 2,926 | 2,959 | 2,5%  | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 180 | roll  | 129,9 | 3,327 | 3,581 | 10,9% | AMBIGUO | AMBIGUO | não |
| 180 | roll  | 180,4 | 3,731 | 4,015 | 24,4% | AMBIGUO | AMBIGUO | não |
| 180 | pitch | 88,6  | 3,758 | 3,800 | 25,3% | AMBIGUO | AMBIGUO | não |
| 180 | pitch | 132,3 | 0,884 | 0,894 | 70,5% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 180 | pitch | 183,3 | 1,014 | 1,026 | 66,2% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 181 | roll  | 207,4 | 3,808 | 4,098 | 26,9% | DEGRAU | DEGRAU | não |
| 183 | roll  | 375,6 | 10,135| 10,907| 237,8%| AMBIGUO | AMBIGUO | não |
| 183 | roll  | 404,1 | 3,462 | 3,725 | 15,4% | AMBIGUO | AMBIGUO | não |
| 183 | roll  | 448,3 | 3,019 | 3,249 | 0,6%  | AMBIGUO | AMBIGUO | não |
| 183 | roll  | 477,0 | 2,577 | 2,773 | 14,1% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | roll  | 563,0 | 3,558 | 3,829 | 18,6% | AMBIGUO | AMBIGUO | não |
| 183 | roll  | 608,3 | 1,385 | 1,490 | 53,8% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | roll  | 663,0 | 1,692 | 1,821 | 43,6% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | roll  | 702,6 | 3,288 | 3,539 | 9,6%  | AMBIGUO | AMBIGUO | não |
| 183 | pitch | 369,8 | 3,758 | 3,800 | 25,3% | AMBIGUO | AMBIGUO | não |
| 183 | pitch | 403,2 | 2,770 | 2,801 | 7,7%  | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | pitch | 447,5 | 2,003 | 2,025 | 33,2% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | pitch | 472,5 | 1,664 | 1,683 | 44,5% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | pitch | 502,2 | 3,654 | 3,695 | 21,8% | AMBIGUO | AMBIGUO | não |
| 183 | pitch | 569,0 | 0,754 | 0,763 | 74,9% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | pitch | 598,0 | 0,455 | 0,460 | 84,8% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | pitch | 642,8 | 2,692 | 2,722 | 10,3% | INDISCRIMINAVEL | INDISCRIMINAVEL | não |
| 183 | pitch | 685,7 | 3,771 | 3,813 | 25,7% | AMBIGUO | AMBIGUO | não |

**0/26 vereditos mudaram.** Quatro eventos têm SNR antigo a ≤10% do limiar
3,0 (183 roll 448,3: 0,6%; 178 pitch 316,8: 2,5%; 183 pitch 403,2: 7,7%; 183
roll 702,6: 9,6% — não três como uma estimativa inicial havia sugerido;
verificados um a um, não descartados por arredondamento). Nenhum deles
cruza o limiar com a correção, porque o fator de correção (1,076×/1,011×) é
pequeno e sistemático — não há evento cujo SNR antigo estivesse a menos de
7,6% *abaixo* de 3,0 (a única direção em que o roll poderia cruzar) nem a
menos de 1,1% abaixo (pitch). O evento mais próximo de cruzar é 183 roll
448,3, que já estava a 0,6% *acima* do limiar (então já contava, nas duas
versões).

**Conclusão do item 1**: a troca de metodologia é real e vale registrar (o
SNR de qualquer evento futuro será sistematicamente ~7,6% maior em roll e
~1,1% maior em pitch), mas não muda nenhuma leitura já publicada nas seções
anteriores deste documento. Isto foi verificado, não assumido.

## 8. Apêndice — reprodutibilidade

Os dois scripts abaixo rodaram nesta sessão em
`/tmp/.../scratchpad/degrau_ou_rampa3.py` e `razao_test.py` (não fazem parte
do repositório: esta fase está restrita a documentos de diagnóstico). Ao
formalizar o item 2 do plano original (adicionar classificação como coluna
de `results/tabela_validacao.csv`, pendente de aprovação), esta lógica deve
ser promovida a um módulo versionado, com a tabela e o teste de razão
gravados em arquivo por script — não transcritos à mão, conforme o
invariante de `INVARIANTES.md`.

<details>
<summary>degrau_ou_rampa3.py — classificação por largura de janela</summary>

```python
GAP = 4.0
WS = [3.0, 6.0, 12.0]
SMOOTH = 25
SIGMA_ROLL = 0.520
SIGMA_PITCH = 0.769

def janela_disponivel(t, tc, gap=GAP, w_max=12.0):
    w_antes = tc - gap - t[0]
    w_depois = t[-1] - gap - tc
    return max(0.0, min(w_antes, w_depois, w_max))

def delta_e_inclinacoes(t, sig, tc, W, gap=GAP, smooth=SMOOTH):
    s = uniform_filter1d(sig, smooth)
    mb = (t >= tc - gap - W) & (t < tc - gap)
    ma = (t > tc + gap) & (t <= tc + gap + W)
    if mb.sum() < 3 or ma.sum() < 3:
        return dict(delta=np.nan, slope_antes=np.nan, slope_depois=np.nan,
                     n_antes=int(mb.sum()), n_depois=int(ma.sum()))
    delta = float(np.median(s[ma]) - np.median(s[mb]))
    slope_antes = float(np.polyfit(t[mb] - tc, sig[mb], 1)[0])
    slope_depois = float(np.polyfit(t[ma] - tc, sig[ma], 1)[0])
    return dict(delta=delta, slope_antes=slope_antes, slope_depois=slope_depois,
                n_antes=int(mb.sum()), n_depois=int(ma.sum()))

def classificar(por_w, sigma):
    if 6.0 not in por_w or 12.0 not in por_w or np.isnan(por_w[6.0]["delta"]) or np.isnan(por_w[12.0]["delta"]):
        return "SEM_JANELA_SUFICIENTE", None
    d6, d12 = por_w[6.0]["delta"], por_w[12.0]["delta"]
    snr = abs(d6) / sigma if sigma else np.nan
    if snr < 3.0:
        return "INDISCRIMINAVEL", snr
    cresc = (abs(d12) - abs(d6)) / abs(d6) * 100 if abs(d6) > 1e-9 else np.inf
    sl_a12, sl_d12 = por_w[12.0]["slope_antes"], por_w[12.0]["slope_depois"]
    mesmo_sinal = (sl_a12 * sl_d12) > 0
    rampa = (cresc > 60) and (abs(sl_a12) > 0.1) and (abs(sl_d12) > 0.1) and mesmo_sinal
    variacao = (max(abs(d6), abs(d12)) - min(abs(d6), abs(d12))) / max(abs(d6), abs(d12)) * 100 if max(abs(d6),abs(d12))>1e-9 else 0.0
    degrau = (variacao < 25) and (abs(sl_a12) < 0.1) and (abs(sl_d12) < 0.1)
    if rampa: return "RAMPA", snr
    if degrau: return "DEGRAU", snr
    return "AMBIGUO", snr
```

Eventos por canal vêm de `detectar_degraus(t, sig)` (padrão de
`src/eventos.py`, não modificado) rodado independentemente em roll e pitch de
cada um dos 6 logs de `data/raw/`.
</details>

<details>
<summary>razao_test.py — razão roll:pitch no maior W disponível</summary>

```python
GAP = 4.0
SMOOTH = 25
L, B = 1.27616, 1.000
GM_T, GM_L = 1.96552, 2.87033
RATIO_NOM = (L / 4 / GM_L) / (B / 4 / GM_T)  # 0.8739

def melhor_delta(t, sig, tc, gap=GAP, smooth=SMOOTH):
    w_disp = min(tc - gap - t[0], t[-1] - gap - tc, 12.0)
    if w_disp < 1.0:
        return np.nan, 0.0
    s = uniform_filter1d(sig, smooth)
    mb = (t >= tc - gap - w_disp) & (t < tc - gap)
    ma = (t > tc + gap) & (t <= tc + gap + w_disp)
    if mb.sum() < 3 or ma.sum() < 3:
        return np.nan, w_disp
    return float(np.median(s[ma]) - np.median(s[mb])), w_disp

# roll e pitch pareados por proximidade temporal (mesma logica de
# parear_eventos), cada canal medido no seu proprio tc com melhor_delta();
# razao = abs(delta_pitch/delta_roll); mesmo sinal -> outro quadrante,
# x/y implicado = razao * GM_L / GM_T
```
</details>
