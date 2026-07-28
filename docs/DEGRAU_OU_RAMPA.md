# DEGRAU_OU_RAMPA.md — discriminante degrau-vs-rampa nos 25 eventos, roll e pitch

**Este documento é só análise. Nada em `src/eventos.py`, `results/tabela_validacao.csv` ou nas
figuras foi alterado.** Item 1 de uma fase que exige aprovação antes do item 2
(docs/ACHADOS_AUDITORIA.md seção 13.1).

## Método

Para cada evento independentemente detectado por `src/eventos.detectar_degraus` em cada canal
(roll e pitch, cada canal com sua própria lista de instantes — **não** o instante pareado/médio de
`results/tabela_validacao.csv`; ver nota metodológica abaixo), recalculei o degrau
`d = mediana(sinal suavizado, janela posterior) − mediana(sinal suavizado, janela anterior)` com
três pares `(pre, post)`: `(4, 2.5)`, `(8, 5)`, `(16, 10)`, `gap=1s` fixo, suavização de 25 amostras
fixa (mesmos defaults de `src/eventos.py`) — só `pre`/`post` variam, como pedido. Também ajustei
uma reta (`np.polyfit` grau 1) em `[tc−8, tc−1)` (janela anterior) e em `(tc+1, tc+5]` (janela
posterior), separadamente, reportando a inclinação em °/s.

**Nota metodológica importante:** a primeira tentativa avaliou os dois canais no instante
*pareado* (médio) de cada linha da tabela. Isso mistura o instante próprio de cada canal — para
eventos pareados, o roll e o pitch quase nunca compartilham o mesmo instante exato (ex.:
`00000178.BIN`: roll em t=284,1s, pitch em t=280,8s — 3,3s de diferença), e avaliar um canal no
instante do outro reintroduz exatamente o problema de âncora que `docs/RASTREABILIDADE.md` seção 7
já tinha diagnosticado. Descartei essa primeira tentativa e refiz avaliando cada canal no seu
**próprio** instante detectado — o mesmo instante que efetivamente produziu o valor gravado em
`results/tabela_validacao.csv` (conferido: bate exatamente, coluna "orig(8,5)" abaixo).

## Classificação (regra dada, aplicada literalmente)

- **DEGRAU**: variação de `|delta|` entre as três larguras `< 25%` **E** as duas inclinações
  `< 0,1°/s` em módulo.
- **RAMPA**: `|delta|` cresce `> 60%` ao dobrar a janela, em **qualquer uma** das duas duplicações
  (`(4,2.5)→(8,5)` ou `(8,5)→(16,10)`).
- **AMBÍGUO**: nem um nem outro.

Variação = `(max|delta| − min|delta|) / max|delta| × 100`. Crescimento por duplicação =
`(|delta_maior| − |delta_menor|) / |delta_menor| × 100`.

## Tabela completa (38 análises: 25 linhas da tabela → alguns eventos pareados, cada canal contado uma vez)

| log | canal | tc (s) | orig (8,5) | d(4,2.5) | d(8,5) | d(16,10) | incl. antes | incl. depois | **classificação** |
|---|---|---|---|---|---|---|---|---|---|
| 00000178 | roll | 284,1 | +2,12 | +2,35 | +2,12 | +1,84 | +0,076 | −0,106 | AMBÍGUO |
| 00000178 | roll | 333,0 | −3,17 | −2,58 | −3,17 | −1,69 | −0,155 | −0,168 | AMBÍGUO |
| 00000178 | pitch | 280,8 | −1,57 | −1,61 | −1,57 | −1,26 | +0,216 | +0,078 | AMBÍGUO |
| 00000178 | pitch | 316,8 | −2,98 | −0,30 | −2,98 | −2,88 | −0,358 | −0,946 | **RAMPA** |
| 00000179 | roll | 64,3 | +1,42 | +0,34 | +1,42 | +1,21 | +0,604 | −0,084 | **RAMPA** |
| 00000179 | roll | 94,1 | −1,71 | −1,98 | −1,71 | −1,19 | +0,043 | +0,240 | AMBÍGUO |
| 00000179 | pitch | 100,8 | −1,10 | −1,06 | −1,10 | −1,06 | +0,090 | −0,039 | **DEGRAU** |
| 00000180 | roll | 66,8 | +3,23 | +0,99 | +3,23 | +2,86 | +0,063 | +0,721 | **RAMPA** |
| 00000180 | roll | 129,9 | +2,31 | +1,97 | +2,31 | +1,66 | +0,193 | +0,184 | AMBÍGUO |
| 00000180 | roll | 180,4 | −2,07 | −1,81 | −2,07 | −1,87 | +0,042 | −0,249 | AMBÍGUO |
| 00000180 | roll | 207,1 | −1,94 | −2,08 | −1,94 | −1,93 | +0,003 | +0,091 | **DEGRAU** |
| 00000180 | pitch | 61,2 | −1,78 | −0,99 | −1,78 | −1,64 | −0,392 | −0,245 | **RAMPA** |
| 00000180 | pitch | 88,6 | −2,47 | −0,84 | −2,47 | −2,40 | −0,332 | −0,365 | **RAMPA** |
| 00000180 | pitch | 132,3 | −1,73 | −1,04 | −1,73 | −0,54 | −0,220 | −0,039 | **RAMPA** |
| 00000180 | pitch | 183,3 | +1,87 | +1,05 | +1,87 | +1,14 | +0,139 | +0,458 | **RAMPA** |
| 00000180 | pitch | 209,0 | +1,87 | +1,80 | +1,87 | +1,41 | +0,085 | +0,067 | **DEGRAU** |
| 00000181 | roll | 207,4 | +2,16 | +2,41 | +2,16 | +2,11 | −0,007 | −0,031 | **DEGRAU** |
| 00000181 | pitch | 200,6 | +2,52 | +0,08 | +2,52 | +2,04 | +0,583 | +0,055 | **RAMPA** |
| 00000183 | roll | 375,6 | +3,37 | +0,89 | +3,37 | +4,81 | +0,541 | +0,357 | **RAMPA** |
| 00000183 | roll | 404,1 | −1,72 | −0,65 | −1,72 | −0,70 | −0,445 | +0,029 | **RAMPA** |
| 00000183 | roll | 448,3 | +1,63 | +1,44 | +1,63 | +1,58 | +0,067 | +0,085 | **DEGRAU** |
| 00000183 | roll | 477,0 | +1,54 | +1,38 | +1,54 | +1,40 | +0,095 | +0,014 | **DEGRAU** |
| 00000183 | roll | 563,0 | +1,93 | +1,27 | +1,93 | +1,89 | +0,061 | +0,317 | AMBÍGUO |
| 00000183 | roll | 608,3 | +1,85 | +2,35 | +1,85 | +1,16 | −0,096 | +0,021 | AMBÍGUO |
| 00000183 | roll | 663,0 | +1,68 | +1,39 | +1,68 | +0,87 | +0,043 | −0,062 | AMBÍGUO |
| 00000183 | roll | 702,6 | −1,30 | −0,59 | −1,30 | −1,37 | −0,150 | −0,178 | **RAMPA** |
| 00000183 | roll | 738,7 | +43,47 | +23,98 | +43,47 | +43,28 | +0,018 | +14,544 | **RAMPA** |
| 00000183 | pitch | 324,0 | −2,83 | n/d | −2,83 | −2,42 | −0,038 | −0,239 | AMBÍGUO (dados insuf.) |
| 00000183 | pitch | 369,8 | −5,41 | −2,02 | −5,41 | −3,30 | −0,314 | −1,010 | **RAMPA** |
| 00000183 | pitch | 403,2 | −2,76 | −1,93 | −2,76 | −2,11 | −0,225 | −0,264 | AMBÍGUO |
| 00000183 | pitch | 447,5 | −2,62 | −2,72 | −2,62 | −1,79 | +0,058 | +0,036 | AMBÍGUO |
| 00000183 | pitch | 472,5 | −1,79 | −0,94 | −1,79 | −1,41 | −0,054 | −0,331 | **RAMPA** |
| 00000183 | pitch | 502,2 | +2,47 | +1,34 | +2,47 | +2,45 | +0,274 | +0,139 | **RAMPA** |
| 00000183 | pitch | 569,0 | −1,14 | −0,55 | −1,14 | −0,53 | −0,187 | −0,132 | **RAMPA** |
| 00000183 | pitch | 598,0 | −2,94 | −2,07 | −2,94 | −0,93 | −0,041 | +0,047 | AMBÍGUO |
| 00000183 | pitch | 642,8 | +2,51 | +2,59 | +2,51 | +2,19 | −0,059 | +0,038 | **DEGRAU** |
| 00000183 | pitch | 685,7 | +2,79 | +1,16 | +2,79 | +1,25 | +0,418 | −0,010 | **RAMPA** |
| 00000183 | pitch | 738,3 | −4,43 | +1,60 | −4,43 | −4,38 | −0,272 | −2,686 | **RAMPA** |

`00000182.BIN`: nenhum evento em nenhum canal (já registrado em `docs/ACHADOS_AUDITORIA.md`
item 10.2), nada a classificar.

**Contagem: DEGRAU=7/38, RAMPA=18/38, AMBÍGUO=12/38, AMBÍGUO por dados insuficientes=1/38.**

## Achado metodológico: a duplicação `(4,2.5)→(8,5)` domina todos os 18 veredictos RAMPA

Conferi separadamente qual duplicação disparou cada RAMPA: **17 dos 18 são disparados só pela
duplicação `(4,2.5)→(8,5)`; a duplicação `(8,5)→(16,10)` sozinha nunca dispara isoladamente** (só
reforça em 1 caso, `00000183` roll t=375,6). Com `gap=1s`, o par `(4, 2.5)` deixa só 1,5s de janela
"depois" — curto para um sinal cujo evento pode legitimamente levar 1-3s para assentar. Isso é
consistente com o par mais estreito simplesmente **subamostrar a transição em si**, não com um
verdadeiro degrau virando artefato de rampa.

Para não jogar fora essa distinção, apliquei uma segunda leitura, **conservadora**: classificar
usando só a duplicação `(8,5)→(16,10)` (ignorando a mais estreita), com o mesmo limiar de 60% —
agora testando tanto crescimento quanto queda acima de 60% como sinal de instabilidade (um degrau
genuíno deveria ficar estável nessa faixa; queda forte indica o sinal fazendo outra coisa numa
escala mais longa, não um degrau assentando). Resultado: **DEGRAU=7 (os mesmos 7), RAMPA=2,
AMBÍGUO=29.** A contagem de RAMPA cai de 18 para 2 — mas os 7 DEGRAU **não mudam**: nenhum evento
que falhou no teste completo passa a ser DEGRAU na leitura conservadora. A leitura conservadora só
reclassifica RAMPA→AMBÍGUO, nunca RAMPA→DEGRAU.

## Os sete eventos centrais (docs/ACHADOS_AUDITORIA.md seção 5) sob as duas leituras

| Evento | Papel na seção 5 | Classificação (regra completa) | Classificação (só dobra larga) |
|---|---|---|---|
| `00000178` roll t=284,1s | roll, erro 0% | AMBÍGUO | AMBÍGUO |
| `00000181` roll t=207,4s | roll, erro 2% | **DEGRAU** | **DEGRAU** |
| `00000180` roll t=180,4s | roll, erro −2% | AMBÍGUO | AMBÍGUO |
| `00000180` roll t=129,9s | roll, erro 9% | AMBÍGUO | AMBÍGUO |
| `00000178` pitch t=280,8s | pitch, erro −15% | AMBÍGUO | AMBÍGUO |
| `00000180` pitch t=183,3s | pitch, erro +1% | RAMPA | AMBÍGUO |
| `00000180` pitch t=132,3s | pitch, erro −6% | RAMPA | **RAMPA** |

**Conclusão sobre pitch, robusta às duas leituras:** nenhum dos três eventos de pitch citados como
segunda validação independente é um DEGRAU confirmado. Um (t=132,3s) é RAMPA nas duas leituras — a
mesma deriva em V que `docs/RASTREABILIDADE.md` seção 7 já tinha achado no evento de t=61,2-66,8s
está presente aqui também. Os outros dois caem para AMBÍGUO na leitura conservadora, mas **em
nenhuma leitura, sob nenhuma das duas variantes, algum dos três chega a DEGRAU.**

**Conclusão sobre roll, mais branda:** dos quatro eventos centrais de roll, só um (`00000181`
t=207,4s) é DEGRAU confirmado nas duas leituras. Os outros três são AMBÍGUOS nas duas leituras —
nenhum deles é RAMPA (diferente do pitch), mas nenhum é confirmado DEGRAU limpo também.

## O que isto implica (sem alterar nada ainda)

- A predição estática de **pitch** (1,85°, seção 5.3 do documento-fonte) foi comparada contra três
  eventos dos quais nenhum é um degrau confirmado — dois são explicitamente instáveis (rampa) sob
  pelo menos uma leitura. O erro de "−15% a +1%" reportado até agora mede a diferença entre uma
  predição de equilíbrio estático e um valor lido em cima de sinais que, em pelo menos 2 dos 3
  casos, não estão em equilíbrio no instante medido.
- A predição estática de **roll** tem uma base mais sólida (nenhum dos quatro eventos centrais é
  RAMPA), mas só 1 de 4 é um DEGRAU inequívoco pelos dois critérios (variação de amplitude E
  inclinação). Os outros três não reprovam no teste de rampa, mas também não passam limpos no
  teste de inclinação/estabilidade — ficam em zona cinzenta.
- Isso é consistente com `docs/ACHADOS_AUDITORIA.md` seção 13.2: o período de roll é "o único
  observável dinâmico testado" com confiança — a predição estática de ângulo depende de identificar
  corretamente um platô, e nem todo evento tabulado tem um platô limpo.

## Pendências explícitas para a decisão do item 2

1. A regra literal (checar as duas duplicações) e a regra conservadora (só a duplicação larga)
   discordam em 16 dos 18 vereditos RAMPA. Preciso de uma decisão: usar a regra literal como
   pedido (mais eventos descartados) ou a conservadora (mais eventos ficam AMBÍGUO em vez de
   excluídos)? Isso muda quantos eventos sobram como evidência nas figuras do item 2.
2. Um caso (`00000181` pitch t=200,6s) tem `d(4,2.5)=+0,08` — quase zero — tornando o crescimento
   percentual (+3055%) numericamente instável (divisão por um valor próximo de zero). Sinalizado,
   não escondido: o veredito RAMPA nesse caso específico é frágil.
3. Nenhuma alteração foi feita em `src/eventos.py`, `results/tabela_validacao.csv` ou nas figuras.
   Aguardando aprovação para prosseguir ao item 2.
