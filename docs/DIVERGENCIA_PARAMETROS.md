# DIVERGENCIA_PARAMETROS.md — matriz de constantes físicas dos 8 scripts

Método: `grep` das constantes em cada arquivo de `scripts/*.py` (linhas citadas abaixo), seguido de
`git log --follow -S"<valor>" -- <arquivo>` para achar o commit que introduziu cada valor
divergente. `--follow` é necessário porque todos os 8 scripts passaram por duas renomeações de
caminho (`Simula-o_USV_HUAUV/<nome>` → raiz → `scripts/<nome>`, ver `docs/DECISOES.md`).

Abreviações de coluna: **ADS**=`Analise_de_sensibilidade.py`, **AS2**=`Analise_Sensibilidade_2.0.py`,
**ANI**=`Animation.py`, **CMT**=`Cenarios_Metodos_Tipos.py`, **CDM**=`Comparação_de_métodos.py`,
**OSV**=`Overlay_SimVsExp.py`, **SC**=`Simulação_completa.py`, **V26**=`Validacao_2026.py`.

## Matriz completa

| Parâmetro | ADS | AS2 | ANI | CMT | CDM | OSV | SC | V26 | Diverge? |
|---|---|---|---|---|---|---|---|---|---|
| `m_usv` (kg) | 21.987 | 21.987 | 21.987 | 21.987 | 21.987 | **24.37837** | 21.987 | **24.37837** | **SIM** |
| `I_xx` (kg·m²) | 3.450 | 3.450 | 3.450 | 3.450 | 3.450 | **3.95093** | 3.450 | **3.95093** | **SIM** |
| `I_yy` (kg·m²) | 2.124 | 2.124 | 2.124 | 2.124 | 2.124 | **2.24630** | 2.124 | **2.24630** | **SIM** |
| `I_zz` (kg·m²) | 5.317 | 5.317 | 5.317 | 5.317 | 5.317 | **5.86435** | 5.317 | **5.86435** | **SIM** |
| `GM_T` (m) | 0.65 | 0.603 | 0.65 | 0.603 | 0.65 | **1.177** | 0.65 | 0.603 | **SIM** |
| `GM_L` (m) | 2.67 | 2.65 | 2.67 | 2.65 | 2.67 | 2.65 | 2.67 | 2.65 | **SIM** |
| `A_wp` (m²) | 0.5104 | 0.5104 | 0.5104 | 0.5104 | 0.5104 | 0.5104 | 0.5104 | 0.5104 | não (`2·L·0.20`, `L=1.276` em todos) |
| `rho_water` (kg/m³) | 1025 | 1025 | 1025 | 1025 | 1025 | 1025 | 1025 | 1025 | não |
| `m_HUAUV` (kg) | 10.0 | 10.0 | 10.0 | 10.0 | 10.0 | 10.0 | 10.0 | 10.0 | não |
| `R_PAD`/`r_pad` (m) | [0.1,0.05,−0.2] | [−0.4,0.3,−0.2] | [0.1,0.05,−0.2] | dict, 5 cenários¹ | [0.1,0.05,−0.2] | [L/4,B/4,−0.2] | [0.1,0.05,−0.2] | dict, 5 cenários¹ | SIM, mas provavelmente intencional (cenário) — ver nota |
| Amortecimento `[Xuu,Yvv,Zw,Zww,Kp,Kpp,Mq,Mqq,Nrr]` | 24.6,172.2,1500,800,300,500,200,400,0.716 (base, escalado por `variation_factor`) | **1500,300,200 / 24.6,172.2,800,500,400,0.716 (estrutura diferente)** | 24.6,172.2,1500,800,300,500,200,400,0.716 | 24.6,172.2,1500,800,300,500,200,400,0.716 | 24.6,172.2,1500,800,300,500,200,400,0.716 | 24.6,172.2,1500,800,300,500,200,400,0.716 | 24.6,172.2,1500,800,300,500,200,400,0.716 | 24.6,172.2,1500,800,300,500,200,400,0.716 | **SIM** (AS2 só) |
| `Z_q` (acoplamento heave-pitch, amortecimento) | `-0.05·m_usv·L²` = −1.7902 | **`Z_q_lin = +1.79`** | `-0.05·m_usv·L²` = −1.7902 | `-0.05·m_usv·L²` = −1.7902 | `-0.05·m_usv·L²` = −1.7902 | `-0.05·m_usv·L²` = −1.9846 | `-0.05·m_usv·L²` = −1.7902 | `-0.05·m_usv·L²` = −1.9846 | **SIM — sinal invertido em AS2** |
| Massa adicionada `MA[0,0..2,2]` (frações de `m_usv`) | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | **1.10, 17.59, 17.59 (literal)** | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | `0.05·m_usv, 0.8·m_usv, 0.8·m_usv` | não numericamente (1.10=0.05×21.987, 17.59=0.8×21.987 arredondados) — só de forma (literal vs. fórmula) |
| `MA[2,4]` (acoplamento heave-pitch, massa adicionada) | `-0.1·L·m_usv` = −2.806 | **`+2.81` (literal, sinal invertido)** | `-0.1·L·m_usv` = −2.806 | `-0.1·L·m_usv` = −2.806 | `-0.1·L·m_usv` = −2.806 | `-0.1·L·m_usv` = −3.111 | `-0.1·L·m_usv` = −2.806 | `-0.1·L·m_usv` = −3.111 | **SIM — sinal invertido em AS2** |

¹ CMT e V26 usam o mesmo dicionário de 5 cenários: `Nominal=[0,0,-0.2]`, `Longitudinal_Fwd=[L/4,0,-0.2]`,
`Transversal_Stbd=[0,B/4,-0.2]`, `Diagonal_Ant=[L/4,B/4,-0.2]`, `Diagonal_Post=[-L/4,-B/4,-0.2]`
(`scripts/Cenarios_Metodos_Tipos.py:207-213`, `scripts/Validacao_2026.py:304-310`, idênticos).
`Diagonal_Ant` é o cenário que OSV usa isoladamente para comparar com `data/raw/00000180.BIN`.

## Origem de cada valor divergente (`git log --follow -S`)

| Valor | Primeiro commit | Data | Mensagem |
|---|---|---|---|
| `m_usv = 21.987` (+ `I_xx=3.450`, `GM_L=2.67`, `r_pad=[0.1,0.05,-0.2]`, `X_uu=24.6` — todo o "pacote" antigo) | `cf9b18f` | 2025-09-17 | "first commit" |
| `GM_T = 0.65` | `cf9b18f` | 2025-09-17 | "first commit" |
| `GM_T = 0.603` (em `Validacao_2026.py`) | `c81df59` | 2026-01-20 | "Atualização dos scripts para defesa e novo README" |
| `Cenarios_Metodos_Tipos.py` inteiro (novo, `GM_T=0.603`, `GM_L=2.65`) | `c81df59` | 2026-01-20 | "Atualização dos scripts para defesa e novo README" |
| `Analise_Sensibilidade_2.0.py` inteiro (novo — `MA` literal, `Z_q_lin=+1.79`, `r_pad_diagonal`) | `c81df59` | 2026-01-20 | "Atualização dos scripts para defesa e novo README" |
| `m_usv = 24.37837` (+ `I_xx=3.95093`, `GM_L=2.65`, `R_PAD=[L/4,B/4,-0.2]`) | `2b6c6a4` | 2026-05-20 | "Adicionado script de validação do modelo dinâmico" |
| `GM_T = 1.177` (`Overlay_SimVsExp.py`, comentário original — ver seção seguinte e `docs/CIRCULARIDADE.md`) | `2b6c6a4` | 2026-05-20 | "Adicionado script de validação do modelo dinâmico" |

## Conclusão: dois (na verdade três) conjuntos de parâmetros

1. **Conjunto "dissertação"** (`cf9b18f`, 2025-09-17 — commit inicial do repositório): `m_usv=21.987`,
   `I_xx/I_yy/I_zz=3.450/2.124/5.317`, `GM_T=0.65`, `GM_L=2.67`, `r_pad=[0.1,0.05,-0.2]`. Presente,
   inalterado desde o primeiro commit, em `ADS`, `ANI`, `CDM`, `SC` — os quatro scripts que o
   `README.md` antigo (antes da reescrita) chamava de "arquivos da qualificação" e "simulações
   finais/defesa" de forma ambígua. Estes quatro **não foram tocados** desde 2025-09-17 no que
   toca a estas constantes.
2. **Conjunto "defesa"** (`c81df59`, 2026-01-20 — "Atualização dos scripts para defesa e novo
   README"): mantém a massa/inércia antiga (`21.987`/`3.450`...) mas atualiza `GM_T` para `0.603` e
   `GM_L` para `2.65`. Presente em `CMT` e `AS2` (ambos criados neste commit) e em `V26` (que herda
   `GM_T=0.603` mesmo já usando a massa nova — ver próximo item).
3. **Conjunto "validação de campo"** (`2b6c6a4`, 2026-05-20 — "Adicionado script de validação do
   modelo dinâmico"): massa/inércia do CAD atualizado (`24.37837`/`3.95093`...), `GM_L=2.65`
   (igual ao conjunto 2), e `GM_T=1.177` **só em `Overlay_SimVsExp.py`** — o único script que
   carrega o log real (`data/raw/00000180.BIN`) e compara contra ele.

`Validacao_2026.py` é um caso híbrido: massa/inércia do conjunto 3 (novo CAD) mas `GM_T=0.603` do
conjunto 2 — ou seja, o único script com massa nova que **não** usa o `GM_T` "corrigido pelo
ensaio". Isso por si só demonstra que a atualização de `GM_T` para `1.177` não foi uma atualização
de CAD/medição que se propagou a todos os scripts com a massa nova — foi uma mudança isolada em
`Overlay_SimVsExp.py`, no mesmo commit em que esse script passou a ler o log experimental. Ver
`docs/CIRCULARIDADE.md` para a evidência textual direta desse ponto.

**Resposta à pergunta do item 1** ("qual conjunto produziu os números da dissertação e qual
produziu a validação de campo"): o conjunto 1 (`cf9b18f`, 2025-09-17) é o conjunto da
dissertação/qualificação original. O conjunto 3 (`2b6c6a4`, 2026-05-20, especificamente `GM_T` em
`Overlay_SimVsExp.py`) é o que produz os números apresentados como "validação de campo" contra
`data/raw/00000180.BIN` — e esse conjunto inclui um parâmetro (`GM_T=1.177`) cujo próprio commit de
introdução o descreve como corrigido pelo resultado do ensaio, não derivado independentemente dele.

## Duas divergências de sinal em `Analise_Sensibilidade_2.0.py`, não investigadas antes

Este documento encontrou algo que as auditorias anteriores não cobriram: em
`Analise_Sensibilidade_2.0.py`, os dois termos de acoplamento heave-pitch — `Z_q_lin` no
amortecimento (`scripts/Analise_Sensibilidade_2.0.py:39,59`) e `MA[2,4]`/`MA[4,2]` na massa
adicionada (`scripts/Analise_Sensibilidade_2.0.py:33`) — têm **sinal positivo** (`+1.79`, `+2.81`),
enquanto em todos os outros 7 scripts o termo equivalente é **negativo** (`-1.79` a `-1.98`,
conforme a massa usada). A magnitude bate (arredondamento de `-0.05·m_usv·L²` e `-0.1·L·m_usv`
com `m_usv=21.987`), só o sinal está trocado. Isso inverteria a direção do acoplamento
heave→atitude neste script especificamente. Não corrigido nesta fase (instrução explícita de não
alterar valores/lógica); registrado aqui e não verificado se é erro de digitação ou convenção de
sinal deliberada — precisa de revisão humana antes de qualquer correção.
