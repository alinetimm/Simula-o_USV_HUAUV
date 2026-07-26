# Validação USV WhiteBoat — pouso de um HUAUV

## 1. Escopo

Este repositório simula um USV de superfície (WhiteBoat, casco único) sob a perturbação de
massa e empuxo de um HUAUV (veículo híbrido aéreo-subaquático) pousando em um ponto excêntrico
do convés, e compara a resposta de atitude prevista com um ensaio real. O modelo é 6-GDL corpo
rígido, `M·ν̇ + C(ν)ν + D(ν)ν + g(η) = τ_HUAUV + τ_ambiente`, integrado numericamente
(`scipy.integrate.solve_ivp`, método DOP853) — ver `scripts/Overlay_SimVsExp.py:166-187`. A
hipótese sob teste é estreita: o degrau de roll que o modelo prevê nos primeiros segundos após o
pouso (`FAST_WIN`, `scripts/Overlay_SimVsExp.py:69`) tem a mesma ordem de grandeza do degrau de
roll medido no ensaio registrado em `data/raw/00000180.BIN` — nada além disso é reivindicado como
validado (ver seção 8).

## 2. Requisitos e instalação

Testado com Python 3.10.12 (`/usr/bin/python3`), em venv limpo, rede disponível. Versões
resolvidas e testadas nesta sessão (`baseline/environment.txt`):

```
python3 -m venv .venv
source .venv/bin/activate
pip install numpy==2.2.6 scipy==1.15.3 matplotlib==3.10.9 pymavlink==2.4.49
```

`pymavlink` só é importado por `scripts/Overlay_SimVsExp.py` (dentro de `load_experimental`,
`scripts/Overlay_SimVsExp.py:263`, para ler o `.BIN`). Os outros sete scripts em `scripts/`
precisam apenas de `numpy`, `scipy` e `matplotlib` (conferido por `grep -n "^import\|^from"
scripts/*.py`). `pandas` aparece em `baseline/environment.txt` porque foi instalado numa
reprodução anterior por precaução, mas nenhum script o importa — não é uma dependência real.

Não há `requirements.txt` neste repositório. As versões acima são as que produziram os números
citados neste documento; não há garantia de que versões mais novas de `numpy`/`scipy` reproduzam
os mesmos dígitos (ver `docs/REPRO_LOG.md`).

## 3. Reprodução completa

```
python3 -m venv .venv && source .venv/bin/activate
pip install numpy scipy matplotlib pymavlink
python scripts/Overlay_SimVsExp.py
python scripts/Validacao_2026.py
```

`Overlay_SimVsExp.py` lê `data/raw/00000180.BIN`, imprime o relatório de validação no console e
grava `results/DiagAnt_Angular_SimVsExp.pdf`. `Validacao_2026.py` não lê nenhum arquivo; roda 5
cenários × 3 solvers e grava 20 PDFs em `results/`. `results/` é gerado, não versionado
(`.gitignore`). A captura de referência dessas duas execuções está em
`baseline/overlay_simvsexp_stdout.txt` e `baseline/validacao_2026_stdout.txt`; o procedimento
completo, incluindo o que foi testado e as saídas de erro observadas (nenhuma), está em
`docs/REPRO_LOG.md`.

## 4. Origem dos dados

Seis `.BIN` do ArduPilot em `data/raw/`, todos do mesmo veículo: autopiloto CubeBlack, número de
série `00330030 3238510A 38383435`, firmware `ArduRover V4.5.7 (52bed8d5)` — idêntico nos seis
arquivos, confirmado via mensagens `VER`/`MSG` lidas diretamente de cada `.BIN` com pymavlink
nesta sessão (não há script commitado que grave essa checagem; ver `docs/DECISOES.md`). Data/hora
vêm da primeira mensagem `GPS` com fix 3D (`Status>=3`), convertendo `GWk`/`GMS` para UTC —
detalhe do método e tabela completa em `docs/INVENTARIO_LOGS.md`.

| Arquivo | Data/hora (UTC) | Duração | Usado por |
|---|---|---|---|
| `data/raw/00000178.BIN` | 2026-05-13 13:53:51 | 77.2 s | nenhum script |
| `data/raw/00000179.BIN` | 2026-05-13 13:56:05 | 49.8 s | nenhum script |
| `data/raw/00000180.BIN` | 2026-05-13 13:57:48 | 160.9 s | `scripts/Overlay_SimVsExp.py` (única corrida usada na validação) |
| `data/raw/00000181.BIN` | 2026-05-13 14:03:36 | 46.2 s | nenhum script |
| `data/raw/00000182.BIN` | 2026-05-13 14:05:05 | 52.6 s | nenhum script |
| `data/raw/00000183.BIN` | 2026-05-13 14:11:07 | 433.9 s | nenhum script |

Os seis arquivos são da mesma sessão de ensaio (mesma tarde, ~18 min entre o primeiro e o
último fix GPS). Local: não determinável a partir do GPS — o fix fica em torno de
(−0.0000032°, −0.0000052°), essencialmente a origem (0°N, 0°E), comportamento típico de receptor
sem visada de céu (ensaio indoor em tanque). Só `00000180.BIN` é lido por algum script hoje.
`docs/INVENTARIO_LOGS.md` roda o mesmo detector de degrau usado na validação (`detect_event`,
`scripts/Overlay_SimVsExp.py:194-232`) nos outros cinco e encontra candidatos adicionais a
evento de pouso/decolagem não incorporados (ver seção 7).

## 5. Identificação vs. validação

Não há, neste repositório, um conjunto de identificação separado para os parâmetros
hidrodinâmicos do casco (`GM_T`, coeficientes de amortecimento, massa adicionada). Busca por
`least_squares`/`curve_fit`/`minimize` não encontrou nenhum ajuste desses parâmetros contra
`data/raw/00000180.BIN` ou qualquer outro log (`docs/AUDITORIA_ENTRADA.md`, seção "Resumo da
circularidade"). São constantes literais sem fonte citada: `GM_T` em
`scripts/Overlay_SimVsExp.py:82`, `D_coeffs` em `scripts/Overlay_SimVsExp.py:384`, frações de
massa adicionada em `scripts/Overlay_SimVsExp.py:380`.

Isso não significa que identificação e validação estão limpas: os coeficientes da perturbação de
tanque (`DIST_AMPLITUDES`, `scripts/Overlay_SimVsExp.py:100` e `scripts/Validacao_2026.py:92`)
**são** derivados estatisticamente (σ e FFT) da baseline pré-pouso (t < 69 s) de
`data/raw/00000180.BIN` (documentado em `scripts/Validacao_2026.py:51-64,76-89`), e essa mesma
perturbação entra na simulação cuja janela pós-pouso (t > 66,8 s) do **mesmo arquivo** é usada
como métrica de validação (`FAST_WIN`, `scripts/Overlay_SimVsExp.py:69`). Ou seja: identificação
(da perturbação de tanque) e validação (do degrau de roll) usam hoje o mesmo arquivo, em janelas
de tempo diferentes — não conjuntos independentes. Isso viola o invariante declarado em
`INVARIANTES.md`. Impacto medido (rodando com e sem a perturbação,
`docs/AUDITORIA_ENTRADA.md` seção de circularidade): 0,09° de diferença no degrau de roll rápido
(4,83° com perturbação vs. 4,92° sem) — pequeno para essa métrica específica, mas presente, e
maior para outras saídas do pipeline (ver o mesmo documento).

## 6. Métricas

Todas definidas e calculadas em `scripts/Overlay_SimVsExp.py`; nenhuma é escrita em arquivo
estruturado pelo script — só impressas no console por `print_report`
(`scripts/Overlay_SimVsExp.py:304-332`).

| Métrica | Definição | Função / linha |
|---|---|---|
| Instante de pouso | `t` que maximiza `\|mediana(sinal, t+gap..t+post) − mediana(sinal, t−pre..t−gap)\|` sobre uma grade de candidatos | `detect_event`, `scripts/Overlay_SimVsExp.py:194-232` |
| Degrau (experimental ou simulado) | `média(sinal, janela_rápida) − média(sinal, janela_baseline)` | `measure_step`, `scripts/Overlay_SimVsExp.py:234-252` |
| Erro | `\|degrau_sim − degrau_exp\|` | `scripts/Overlay_SimVsExp.py:314-315` |
| `GM_T` implícito | `(m_HUAUV·R_PAD[1]) / (m_usv·sin(Δφ))` aplicado ao degrau experimental | `implied_GM_T`, `scripts/Overlay_SimVsExp.py:253-260` |
| Inconclusivo (pitch) | `\|degrau_pitch\| < 1,5·σ_baseline` (`PITCH_NOISE_K`, `scripts/Overlay_SimVsExp.py:71`) | `scripts/Overlay_SimVsExp.py:323` |

**Arquivo de saída: nenhum.** O script imprime no console; não grava CSV/JSON. A captura usada
como referência (`baseline/overlay_simvsexp_stdout.txt`) é um redirecionamento manual de uma
execução em 2026-07-26, não uma saída própria do script. `baseline/metrics_summary.csv` foi
transcrito à mão a partir dessa mesma captura numa sessão anterior — viola o invariante de
`INVARIANTES.md` ("nenhuma métrica é escrita a mão em documento") e está registrado como pendência em
`docs/DECISOES.md`.

Valores desta execução (`baseline/overlay_simvsexp_stdout.txt`): degrau de roll rápido
exp = +3,21° ± 0,71 (n=250), sim = +4,83°, erro = 1,62°; `GM_T` implícito = 1,83 m (modelo usa
1,177 m); pitch exp = +0,52° ± 0,57, sim = −3,05°, status INCONCLUSIVO.

## 7. Limitações

- **n de eventos disponíveis: 1.** Só `data/raw/00000180.BIN` é usado; a validação roda com uma
  única amostra. `docs/INVENTARIO_LOGS.md` roda o mesmo detector nos outros cinco `.BIN` e encontra
  2 candidatos adicionais a pouso (`00000181.BIN`, e um segundo evento dentro de
  `00000183.BIN`) e 3 candidatos a decolagem (`00000178.BIN`, `00000179.BIN`, um segundo evento em
  `00000182.BIN`) — nenhum incorporado à validação.
- **Canal inconclusivo:** pitch. Degrau medido (+0,52°) fica abaixo de 1,5×σ da baseline (0,66°) —
  `scripts/Overlay_SimVsExp.py:323`. Heave: `BARO` citado como inútil neste regime (ruído ±0,3 m,
  sem degrau de calado) — `scripts/Overlay_SimVsExp.py:39`.
- **Entrada assumida vs. medida** (`docs/AUDITORIA_ENTRADA.md`): massa transferida (`m_HUAUV=10.0`,
  `scripts/Overlay_SimVsExp.py:86`) vem de uma pesagem do HUAUV feita em outro repositório, citada
  sem rastro no ponto de uso; força de contato (rampa de empuxo + efeito solo,
  `scripts/Overlay_SimVsExp.py:148-162`) é assumida, sem citação de fonte para `k_ge_max`/`c_ge`;
  excentricidade (`R_PAD`, `scripts/Overlay_SimVsExp.py:75`) é escolhida por plausibilidade
  qualitativa do sinal do acoplamento roll-pitch, não medida; perfil temporal (`LAND_START`,
  `LAND_DUR`, `scripts/Overlay_SimVsExp.py:93`) são valores redondos de conveniência, só o
  instante é alinhado ao log (`shift`, `scripts/Overlay_SimVsExp.py:296`), não a duração.
- **Faixa de `GM_T` e origem:** o valor usado difere por script — `1,177` m
  (`scripts/Overlay_SimVsExp.py:82`), `0,603` m (`scripts/Validacao_2026.py:23`), `0,65` m em
  `scripts/Animation.py`, `scripts/Comparação_de_métodos.py`, `scripts/Simulação_completa.py`,
  `scripts/Analise_de_sensibilidade.py`. Nenhum tem fonte citada. O degrau rápido medido implica
  `GM_T`=1,83 m; a deriva lenta pós-pouso implica ≈1,49 m (`docs/RASTREABILIDADE.md`, seção 2) —
  nenhum dos dois bate com nenhum valor usado nos scripts.

## 8. O que este modelo NÃO valida

Pitch (resposta no piso de ruído, seção 7). Heave/calado (`BARO` inadequado para este regime,
sem sensor de profundidade). Surge, sway e yaw (sem perturbação medida nessas direções — a
perturbação de tanque nesses eixos usa "amplitudes mínimas para evitar drift não-físico",
`scripts/Validacao_2026.py:85-87`, não dado experimental). A manobra de decolagem (não presente ou
não sincronizada em `data/raw/00000180.BIN` — `scripts/Overlay_SimVsExp.py:11-14`). O valor
absoluto de `GM_T`, dos coeficientes de amortecimento (`D_coeffs`) e da massa adicionada — sem
fonte, sem ajuste, sem comparação independente. O perfil de força de contato do pouso em si (só a
resposta de saída é comparada ao log, nunca a força de entrada). A localização geográfica do
ensaio (seção 4).

## 9. Estrutura de diretórios

```
data/raw/        Seis .BIN do ArduRover. Imutáveis (ver INVARIANTES.md).
data/processed/  Derivados regeneráveis. Vazio hoje.
scripts/         8 entrypoints de simulação (modelo + execução no mesmo arquivo — ver src/README.md
                 para por que não há separação em src/ nesta fase).
src/             Vazio de propósito; ver src/README.md.
results/         Saídas dos scripts (PDFs). Regenerado a cada execução, gitignored.
baseline/        Saídas numéricas congeladas para comparação (tag baseline-pre-cleanup).
docs/            Documentos de auditoria e rastreabilidade (REPRO_LOG, INVENTARIO_LOGS,
                 RASTREABILIDADE, AUDITORIA_ENTRADA, DECISOES).
_attic/          Quarentena: material encontrado solto na raiz, não deletado. Ver _attic/README.md.
```
