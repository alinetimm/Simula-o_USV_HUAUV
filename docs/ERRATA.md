# Errata — fator composto de rigidez na análise de sensibilidade da dissertação

Item 5, `docs/ACHADOS_AUDITORIA.md` seção 13.3 (fator estimado em ~5,2,
"confirmar contra os valores publicados na Figura 42 antes de redigir a
errata"). **Este documento NÃO edita a dissertação** — só calcula, a partir
do código deste repositório, o que os números publicados na análise de
sensibilidade (Figura 42 e correlatas) deveriam ter sido com a física
correta.

## 1. Limitação de proveniência — registrada, não escondida

Este repositório não contém o texto ou o PDF da dissertação. A fonte usada
para "os valores efetivamente publicados" é `scripts/Analise_Sensibilidade_2.0.py`
**na versão anterior à correção do termo de massa desta fase** (commit
anterior a esta sessão — `git show <commit-anterior>:scripts/Analise_Sensibilidade_2.0.py`),
que usa exatamente a configuração "defesa" (`GM_T=0,603`, `GM_L=2,65`,
`m_usv=21,987`) identificada em `docs/DIVERGENCIA_PARAMETROS.md` como a
mesma assinatura de parâmetros da dissertação. **Isto é a melhor
reconstrução disponível, não uma confirmação visual contra a Figura 42** —
essa confirmação continua pendente, como já registrado em ACHADOS §13.3.
Qualquer divergência entre o número abaixo e o efetivamente impresso na
dissertação deve ser resolvida contra o PDF, não contra este documento.

## 2. Fator composto de rigidez

Rigidez restauradora = `GM · m_suportada`. Na configuração da dissertação
(`m_usv = 21,987 kg`, `m_HUAUV = 10,0 kg`), dois erros multiplicam-se:
`GM_T`/`GM_L` codificados (não geométricos) e a massa suportada usada no
termo restaurador (só `m_usv`, sem somar `m_HUAUV` quando pousado — o bug
de `docs/ACHADOS_AUDITORIA.md` seção 12.1/13.4, corrigido nos 6 scripts
pendentes nesta mesma fase, `docs/DECISOES.md`).

`GM_T`/`GM_L` geométricos para `m=21,987 kg` (`src/hydro.py`, reaproveitando
`KG=0,1328` — o único `KG` validado, mas para uma configuração de massa
**diferente**, com a caixa de hardware; ver ressalva na seção 4):

| | dissertação (codificado) | geométrico (`src/hydro.py`) |
|---|---|---|
| `GM_T` | 0,603 m | 2,1318 m |
| `GM_L` | 2,650 m | 3,1162 m |

| | rigidez dissertação (`GM·m_usv`) | rigidez correta (`GM·(m_usv+m_HUAUV)`) | fator |
|---|---|---|---|
| roll (`GM_T`)  | 0,603 × 21,987 = 13,258 | 2,1318 × 31,987 = 68,189 | **5,143×** |
| pitch (`GM_L`) | 2,650 × 21,987 = 58,266 | 3,1162 × 31,987 = 99,678 | **1,711×** |

O fator de roll (5,14×) confirma, com o `GM_T` geometricamente recalculado
nesta fase (2,1318 m, contra o 2,145 m citado sem derivação em ACHADOS
§13.3), o fator ~5,2 já estimado ali — a diferença entre 5,14 e 5,2 é da
precisão do `GM_T` usado, não de método. **O fator de pitch é diferente do
de roll** (1,71× contra 5,14×) — ACHADOS §13.3 só calculou o fator de roll
e a instrução desta fase generaliza "as inclinações" para os dois canais;
os dois têm proveniência física distinta (`GM_T` estava muito mais errado
que `GM_L` na dissertação: o erro de `I_wp` por um fator ~3,5, seção 4 de
ACHADOS, afeta os dois eixos de forma desigual porque a correção geométrica
de `GM_L` desta massa (3,1162 vs 2,65, +18%) é proporcionalmente menor que
a de `GM_T` (2,1318 vs 0,603, +253%)).

## 3. Aplicado às inclinações publicadas

`scripts/Analise_Sensibilidade_2.0.py`, caso nominal (`gm_t_fac=gm_l_fac=m_fac=1.0`),
pico transiente (`max(|ângulo|)` em `t∈[0,15]s`) — a métrica mais próxima do
que uma figura de sensibilidade tipicamente reporta:

| | publicado (script original, antes desta fase) | corrigido (÷ fator composto) |
|---|---|---|
| roll  | 12,389° | **2,409°** |
| pitch | 3,937°  | **2,301°** |

**Ressalva sobre aplicar um fator estático a um pico dinâmico**: o fator
acima vem de um balanço de torque em equilíbrio (`GM·m·g·sin(ângulo) =
momento aplicado`), não da resposta transiente completa. Rigidez maior
também muda a frequência natural do sistema, o que altera a razão entre
pico transiente e nível de equilíbrio — a divisão direta do pico publicado
pelo fator assume que essa razão não muda entre as duas configurações, o
que é uma aproximação, não um recálculo exato da ODE. O número exato,
recalculado rodando a ODE com `GM_T`/`GM_L` geométricos e massa corrigida
simultaneamente, seria mais correto — não foi feito aqui porque a
configuração de `m_usv=21,987 kg` não tem `KG` validado (seção 4) e trocar
`GM_T`/`GM_L` no código, mesmo só para este documento, reintroduziria a
mesma pendência que bloqueia a correção completa dos 6 scripts.

## 4. Ressalva sobre o `GM_T`/`GM_L` "correto" usado aqui

`docs/ACHADOS_AUDITORIA.md` seção 13.4 e `README.md` seção 7 já registram:
não há `KG` validado para `m_usv=21,987 kg` (a configuração sem a caixa de
hardware). Os valores geométricos usados neste documento (`GM_T=2,1318`,
`GM_L=3,1162`) reaproveitam `KG=0,1328`, validado apenas para
`m_usv=24,37838 kg` (com a caixa de hardware) — a mesma aproximação, já
sinalizada como não plenamente válida, que `docs/ACHADOS_AUDITORIA.md`
seção 13.3 já havia feito ao citar "GM_T geométrico 2,145 para essa massa"
sem derivação explícita. Os fatores e números corrigidos acima herdam essa
incerteza — são a melhor estimativa disponível, não uma medição
independente do `KG` real desta configuração.

## 5. Reprodutibilidade

```python
import sys; sys.path.insert(0, "src")
from hydro import hidrostatica
h = hidrostatica(m=21.987, rho=1025, L=1.27616, s=0.601, d=0.220, KG=0.1328)
GM_T_correto, GM_L_correto = h["GM_T"], h["GM_L"]   # 2.1318, 3.1162

m_usv, m_HUAUV = 21.987, 10.0
GM_T_diss, GM_L_diss = 0.603, 2.65
fator_roll  = (GM_T_correto*(m_usv+m_HUAUV)) / (GM_T_diss*m_usv)   # 5.143
fator_pitch = (GM_L_correto*(m_usv+m_HUAUV)) / (GM_L_diss*m_usv)   # 1.711

# roll_pub, pitch_pub: rodar scripts/Analise_Sensibilidade_2.0.py na versao
# anterior a esta fase (git show <commit>:scripts/Analise_Sensibilidade_2.0.py),
# ler max(abs(degrees(sol_nom.y[3]))) e max(abs(degrees(sol_nom.y[4])))
```

Script ad-hoc, não versionado nesta fase (mesmo status dos demais scripts de
diagnóstico desta linha de trabalho).
