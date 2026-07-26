# AUDITORIA_ENTRADA.md — Origem da perturbação do pouso (item mais importante desta fase)

Escopo: onde e como o código define a perturbação que o HUAUV impõe ao USV WhiteBoat no pouso —
massa transferida, força de contato, excentricidade (ponto de pouso) e perfil temporal. Referências
de linha em `Overlay_SimVsExp.py`; `Validacao_2026.py` repete a mesma estrutura com números de
linha próprios, indicados entre colchetes quando o texto difere.

## Resumo executivo

**Nenhum dos quatro componentes da perturbação (massa, força de contato, excentricidade, perfil
temporal) é medido diretamente no ensaio.** Todos os quatro são valores **assumidos/de projeto de
cenário**, escolhidos pelo autor para representar um pouso plausível. O que é comparado contra o
log real (`00000180.BIN`) é só a **resposta de saída** (o degrau de roll), nunca a força de entrada
em si — não existe no repositório nenhuma célula de carga, acelerômetro no HUAUV, ou medição de
força de contato/impacto. Isso não invalida a simulação, mas significa que este é um exercício de
"a resposta do modelo é plausível dado um perfil de entrada assumido", não uma validação
entrada-saída completa.

## 1. Massa transferida — `m_HUAUV = 10.0` (linha 84 `[Validacao_2026.py:25]`)

- **Origem**: valor **arredondado** de uma medição feita em outro lugar do repositório — o HUAUV
  (apelidado "Hydrone" nos scripts `parte_*`) tem massa medida em balança/CAD de **10.24975 kg**,
  documentada em `parte_D_reparametrizado.py:46` (`'m': 10.24975, # kg (balança/CAD)`) e confirmada
  em `AUDITORIA_MODELO.csv` linha 2 (`Massa total,10.24975 kg,10.24966 kg (CAD),OK,manter`).
- **Problema de rastreabilidade**: nem `Overlay_SimVsExp.py` nem `Validacao_2026.py` citam essa
  origem — `m_HUAUV = 10.0` aparece como constante solta, sem comentário, sem link para
  `parte_D_reparametrizado.py` ou para a medição em balança. Um leitor do script de validação do
  USV não tem como saber, sem procurar em outro arquivo completamente diferente (da trilha HUAUV,
  que o próprio pedido desta auditoria classifica como "material que será migrado depois"), que os
  10.0 kg vêm de uma pesagem real arredondada (perdendo ~0.25 kg, ~2.5%, sem justificativa).
- **Classificação**: medição (indireta, de outro subsistema), mas citada de forma não rastreável no
  ponto de uso.

## 2. Força de contato / perfil da força de pouso — `get_huauv_forces()` (linhas 146-162 `[158-200]`)

- **Não existe modelo de força de impacto/contato.** O que existe é:
  1. Antes do pouso (`t < LAND_START`): o rotor sustenta o peso todo, `thr = m_HUAUV·g` (linha 151).
  2. Durante o pouso (`LAND_START` a `LAND_START+LAND_DUR`): o empuxo do rotor é **assumido como
     uma rampa linear para zero** ao longo de `LAND_DUR=1.5 s` (linha 152, `p=(t-LAND_START)/LAND_DUR`),
     multiplicado por um fator de **efeito solo** (`ground effect`) que amplifica o empuxo conforme
     o HUAUV se aproxima do convés: `kge = 1 + (k_ge_max-1)/(1+(zr/(c_ge·R_rotor))**2)` (linha 159),
     com `k_ge_max=1.8`, `c_ge=1.0`, `R_rotor=0.17` (linhas 87-89). Essa é uma forma funcional
     genérica de efeito solo usada na literatura de multirotores (decai com o quadrado da distância
     normalizada ao raio do rotor) — mas **os valores `k_ge_max=1.8` e `c_ge=1.0` não têm nenhuma
     citação de fonte no código**: não há referência a paper, não há ajuste a dado medido, não há
     comentário de origem. São constantes de engenharia por bom senso (plausíveis fisicamente),
     não medidas nem derivadas.
  3. Depois de pousado (`t >= land_end` e antes da decolagem): o rotor desliga e o peso estático do
     HUAUV passa a atuar integralmente sobre o convés como força vertical constante,
     `Fs = m_HUAUV·g` (linha 153) — isto é, o "pouso" é modelado como uma transição de "empuxo
     sustentando o peso" para "peso todo apoiado na estrutura", sem nenhum pico de força de
     impacto/colisão transitório (sem termo de amortecedor de contato, sem coeficiente de
     restituição, sem pico de força além do peso estático).
- **Classificação**: perfil de força **inteiramente assumido** (forma funcional de efeito solo de
  boa prática de engenharia + transição linear de empuxo), sem citação de fonte para os coeficientes
  numéricos, e sem qualquer medição de força de contato real.

## 3. Excentricidade — `R_PAD = [L/4, B/4, -0.2]` (linha 73) e cenários em `Validacao_2026.py:304-310`

- **Origem**: `R_PAD` é a posição de pouso assumida em relação ao centro do convés, definida pelo
  **nome do cenário de simulação** ("Diagonal Anterior" = 1/4 do comprimento à frente + 1/4 da
  boca a estibordo). `Validacao_2026.py` roda 5 cenários geométricos (`Nominal`,
  `Longitudinal_Fwd`, `Transversal_Stbd`, `Diagonal_Ant`, `Diagonal_Post`, linhas 304-310), todos
  com offsets em frações redondas de `L` e `B` (`L/4`, `B/4`) — números de conveniência de projeto
  de cenário, não uma medição de onde o HUAUV realmente tocou o convés durante o ensaio de
  `00000180.BIN`.
- **Não há, em nenhum lugar do repositório, um sistema de captura de movimento, marcação visual ou
  medição que registre a posição real de touchdown do HUAUV no convés do WhiteBoat durante o
  ensaio.** O `R_PAD` usado para comparar com `00000180.BIN` em `Overlay_SimVsExp.py` (`Diagonal
  Anterior`) foi escolhido porque o **sinal** do acoplamento roll-pitch observado no log é
  qualitativamente consistente com um pouso nesse quadrante (comentário do cenário em
  `Validacao_2026.py:317`: "Acoplamento Roll-Pitch Positivo") — ou seja, a excentricidade foi
  **inferida por eliminação/plausibilidade de sinal**, não medida diretamente.
- **Classificação**: assumida/inferida por plausibilidade qualitativa, não medida.

## 4. Perfil temporal — `LAND_START=2.0`, `LAND_DUR=1.5`, `TAKEOFF_START=10.0`, `SPIKE_DUR=0.5`,
   `LIFTOFF_DUR=0.3`, `MAX_THR_F=1.4` (linhas 91-93 `[34-36]`)

- **Origem**: números redondos de conveniência para a linha do tempo **da simulação**, não
  durações medidas do evento real. A duração real do pouso no log não é medida em lugar nenhum do
  pipeline — o que existe é o instante de pouso *detectado* (`t_land`, via `detect_event`), que é
  só um ponto no tempo, não uma duração de transiente.
- **O alinhamento com o log é só um deslocamento (shift), não uma escala/ajuste de forma**: a
  função `shift = lambda x: (x - t_land) + LAND_START` (linha 294) desloca o eixo de tempo
  experimental para que o instante de pouso detectado coincida com `LAND_START=2.0 s` da
  simulação. Isso alinha o **relógio**, mas a **forma** do perfil de força (rampa de 1.5 s, etc.)
  continua sendo a mesma escolha de conveniência independente da duração real observada no log.
  Não há, por exemplo, um ajuste da duração da rampa (`LAND_DUR`) ao tempo de subida do degrau
  medido no `.BIN` — só o autor do docstring (linhas 16-22) menciona qualitativamente que o roll
  "sobe rápido" (implicitamente compatível com uma rampa curta), sem quantificar.
- **Classificação**: assumido, de conveniência para a simulação; alinhado apenas no instante (não
  na forma/duração) ao dado experimental.

## Conclusão da auditoria de entrada

| Componente | Medido? | Assumido? | Ajustado ao dado (`00000180.BIN`)? |
|---|---|---|---|
| Massa transferida (`m_HUAUV=10.0`) | Sim (indireta, balança do HUAUV) | Arredondado sem citação | Não |
| Força de contato (rampa + efeito solo) | Não | Sim (forma genérica de literatura, coeficientes sem fonte) | Não |
| Excentricidade (`R_PAD`) | Não | Sim (escolhida por sinal qualitativo do acoplamento) | Indiretamente (por plausibilidade, não por ajuste numérico) |
| Perfil temporal (durações da rampa/spike) | Não | Sim (números redondos de conveniência) | Só o instante de início é alinhado (shift), não a forma |

Isto é consistente com o que o próprio `TABELA_VALIDACOES.csv` (linha do "Curva PWM->empuxo e
mixer dos atuadores") já reconhece para a trilha HUAUV: força de atuador não é medida, e simular
dirigido por sinais de rádio "seria aproximação, não validação" — o mesmo princípio se aplica aqui
à força de pouso do lado do USV, mas não estava documentado explicitamente para este script antes
desta auditoria.

Ver `AUDITORIA_ENTRADA.md` em conjunto com a seção de circularidade a seguir (seria a "seção 6" do
pedido original — aqui incluída no mesmo documento por tratar do mesmo tema de proveniência de
parâmetros): a pergunta de circularidade é sobre os **parâmetros hidrodinâmicos** (massa
adicionada, amortecimento, `GM_T`), que são conceitualmente diferentes da perturbação de entrada
tratada acima, mas igualmente relevantes para a validade da comparação.

---

# Circularidade (item 6 do pedido)

## Achado principal, com evidência quantitativa: a perturbação ambiental de tanque É calibrada com `00000180.BIN`

`Validacao_2026.py` linhas 39-89 documentam explicitamente:

> "CALIBRAÇÃO: As amplitudes foram determinadas a partir da baseline pré-pouso do log
> `00000180.BIN` (t < 69 s, 795 amostras ATT, 2385 amostras IMU)... σ_roll = 0.5627°, σ_pitch =
> 1.1663°, σ_heave ≈ 2 mm... As frequências foram determinadas via FFT da baseline pré-pouso, com
> picos dominantes em Roll (0.19, 0.70, 0.95 Hz) e Pitch (0.13, 0.19, 0.25 Hz)."

O resultado dessa calibração é o array `DIST_AMPLITUDES = np.array([0.50, 0.50, 7.83, 4.37, 17.05,
0.05])` (linha 89 `[Overlay_SimVsExp.py:98]`) e a faixa `FREQ_MIN, FREQ_MAX = 0.1, 1.0` Hz (linha
92 `[99]`), usados por `get_tank_disturbance()` (linhas 100-115 `[114-123]`) para gerar um ruído
senoidal somado à dinâmica em **toda** simulação, inclusive durante a janela `FAST_WIN` usada para
calcular o número de erro reportado (`sim_roll_fast`/`sim_pitch_fast`).

**Isso é uma calibração formal (não um ajuste automático por otimizador, mas um cálculo de
estatística + FFT) do mesmo log (`00000180.BIN`) que depois é usado para "validar" a simulação.**
É circularidade no sentido estrito: parte da entrada da simulação foi derivada da saída que
supostamente está sendo comparada de forma independente.

**Quantificação do impacto** (testado nesta auditoria, rodando `Overlay_SimVsExp.py` com
`ENABLE_TANK_DISTURBANCE=False` vs. o valor original `True`):

| | Com perturbação calibrada (original) | Sem perturbação (teste) | Diferença |
|---|---|---|---|
| Roll simulado (janela rápida) | +4.83° | +4.92° | 0.09° |
| Erro Roll (sim − exp) | 1.62° | 1.71° | 0.09° |
| Pitch simulado (janela rápida) | −3.05° | −2.85° | 0.20° |

**Conclusão da quantificação**: o impacto da circularidade **no número específico da janela
rápida** (a métrica que hoje é reportada como resultado de validação) é pequeno — a média de um
ruído senoidal de 8 componentes sobre uma janela de 5 s tende a se cancelar parcialmente. **Mas a
circularidade existe, é real, e afeta outras partes do pipeline de forma mais ampla**: os 15
conjuntos de gráficos gerados por `Validacao_2026.py` (5 cenários × 3 solvers) usam a mesma
perturbação calibrada em toda a trajetória plotada, não só na janela de 5 s, incluindo os gráficos
de decolagem e de outros cenários (`Nominal`, `Longitudinal_Fwd`, etc.) que **não são comparados
contra nenhum dado experimental** — ou seja, esses gráficos parecem mais "realistas" (têm ruído
tipo sloshing) precisamente por terem incorporado estatística do único log real disponível, sem
isso ser validação de coisa nenhuma nesses casos.

**Gap de documentação**: `Overlay_SimVsExp.py` **reutiliza o mesmo array `DIST_AMPLITUDES` e o
mesmo `_rng = np.random.RandomState(42)`** (linhas 96-104) **sem repetir a explicação de origem**
que só existe em `Validacao_2026.py`. Um leitor de `Overlay_SimVsExp.py` isoladamente não tem como
saber que esses números vêm de `00000180.BIN` — só descobre isso lendo o outro script.

## GM_T e os coeficientes hidrodinâmicos (`D_coeffs`, massa adicionada): NÃO há ajuste automático encontrado

- Busca por `curve_fit`, `least_squares`, `scipy.optimize`, `minimize` em todo o repositório
  (excluindo `venv/`/`env/`) encontra ajustes **apenas** em `parte_D_reparametrizado.py` e
  `parte_E_acoplamento.py` — ambos da trilha **HUAUV** (ajustam coeficientes do próprio Hydrone —
  `GM` do drone, arrasto rotacional ar/água, massa adicionada do drone — contra `log_37_UnknownDate.bin`
  e `log_38_UnknownDate.bin`, os logs de transição ar-água do próprio Hydrone, **não** contra
  `00000180.BIN` e **não** para os parâmetros do USV WhiteBoat). Não há circularidade cruzada
  direta entre essas identificações e o modelo do USV: são físicas diferentes (o "GM" identificado
  ali é do casco do Hydrone, não o `GM_T` do WhiteBoat).
- Os coeficientes de amortecimento `D_coeffs = [24.6, 172.2, 1500, 800, 300, 500, 200, 400, 0.716,
  -0.05·m_usv·L²]` (linha 382 `[302]`) e as frações de massa adicionada (`MA[0,0]=0.05·m_usv`,
  `MA[1,1]=MA[2,2]=0.8·m_usv`, etc., linhas 378-380 `[298-300]`) são **idênticos** entre
  `Overlay_SimVsExp.py` e `Validacao_2026.py`, e **não têm nenhuma linha de código, comentário ou
  script de ajuste associado em todo o repositório**. Não são citados como medidos, não são
  citados como vindos de CAD, não há optimizer que os produza. São constantes literais órfãs —
  **não é circularidade** (não foram ajustados contra o log), mas é um problema de proveniência
  igualmente sério: não há como saber de onde vieram nem se são razoáveis para este casco
  específico.
- `GM_T` do USV WhiteBoat: **não há optimizer que o ajuste contra `00000180.BIN`.** Mas há uma
  coincidência que o próprio autor sinaliza em prosa e que esta auditoria verificou numericamente
  (ver `RASTREABILIDADE.md`, seção 2): o valor usado, `GM_T=1.177` m, fica na mesma ordem de
  grandeza do `GM_T` implícito pela fase de **deriva lenta** do log (~1.49 m calculado nesta
  auditoria, o docstring cita ~1.18 m) — mas essa fase de deriva é **a mesma que o script descarta
  explicitamente como "artefato de bancada"** e não deveria, por definição do próprio autor, ter
  qualquer peso na escolha de parâmetros físicos. Não há evidência de um ajuste numérico
  automatizado, mas há uma tensão não resolvida entre "a deriva é ruído, ignore-a" e "o parâmetro
  assumido bate com o valor implícito por essa mesma deriva" — vale registrar como uma bandeira
  para revisão humana, não como uma prova de circularidade formal.
- Adicionalmente, `GM_T` **não é consistente entre os próprios scripts do repositório**:
  `Overlay_SimVsExp.py`=1.177, `Validacao_2026.py`=0.603, `Cenarios_Metodos_Tipos.py`=0.603,
  `Animation.py`=0.65, `Comparação_de_métodos.py`=0.65, `Simulação_completa.py`=0.65,
  `Analise_de_sensibilidade.py`=0.65, `Analise_Sensibilidade_2.0.py`=0.603 (nominal). Isso por si
  só é uma inconsistência de rastreabilidade independente da questão de circularidade: não existe
  hoje um único "GM_T atual" — cada script carrega o seu.

## Resumo da circularidade

| Parâmetro | Ajustado contra `00000180.BIN`? | Evidência |
|---|---|---|
| `DIST_AMPLITUDES` / frequências de perturbação de tanque | **Sim, explicitamente** (estatística + FFT da baseline) | `Validacao_2026.py:39-89`, comentários literais citando o arquivo do log |
| `GM_T` (restauração metacêntrica) | Não (nenhum optimizer encontrado) | Busca por `least_squares`/`curve_fit`/`minimize` no repo |
| `D_coeffs` (amortecimento) e massa adicionada do USV | Não (mas também sem fonte declarada) | Idem; constantes idênticas e órfãs nos dois scripts |
| Coeficientes rotacionais do HUAUV (`GM`, `Drot_agua`, etc., em `parte_D`/`parte_E`) | Sim, mas contra os logs do **próprio Hydrone** (`log_37`/`log_38`), não contra `00000180.BIN` | `parte_D_reparametrizado.py:120-151`, `parte_E_acoplamento.py:106-145`; já sinalizado como "CRITICO" pelo próprio `AUDITORIA_MODELO.csv` |
