# Divergência com a dissertação e o artigo do ICAR

**Isto não é uma errata.** A dissertação e o artigo do ICAR são documentos fechados — não serão
corrigidos, nem por este documento nem por nenhuma fase futura deste repositório (decisão da
usuária, `docs/DECISOES.md`, 2026-07-28). O que segue é o registro de **por que** os números
calculados neste repositório diferem dos publicados nesses dois documentos — para que a
diferença não seja lida como um erro de reprodução, e para que ninguém tente "bater" com o
número publicado ajustando parâmetro. Toda a aritmética herdada da versão anterior deste
documento (`docs/ERRATA.md`) foi mantida sem alteração — só o enquadramento mudou.

## 0. A primeira e maior razão: a massa do veículo não é a mesma

Antes de qualquer erro de hidrostática, há uma diferença mais simples e mais fundamental:
**a dissertação (e o artigo do ICAR, que compartilha a mesma linhagem de parâmetros —
`docs/DIVERGENCIA_PARAMETROS.md`) foi calculada para `m_usv = 21,987 kg`. Este repositório, a
partir desta fase, usa uma única configuração, `m_usv = 24,37838 kg`** (`docs/DECISOES.md`,
2026-07-28) — o veículo com a caixa de hardware, para o qual há um `KG` medido
(`docs/ACHADOS_AUDITORIA.md` seção 3). A diferença é `2,39138 kg`, quase 11% da massa do veículo
sem a caixa. **Essa diferença, sozinha, já tornaria os dois conjuntos de números não
comparáveis** — mesmo que a hidrostática da dissertação estivesse correta (não está, seção 1
abaixo), a rigidez restauradora (`GM·m`) e todo o resto do modelo dinâmico dependem de `m_usv`
diretamente. Comparar um número deste repositório com um número da dissertação/ICAR é comparar
dois veículos fisicamente diferentes, não duas estimativas do mesmo veículo.

O restante deste documento (seções 1-3) isola e quantifica uma segunda razão, independente desta
— o erro geométrico em `GM_T`/`GM_L` — mantendo `m_usv=21,987kg` fixo para isolar esse efeito. As
duas razões se somam; nenhuma substitui a outra.

## 1. Limitação de proveniência — registrada, não escondida

Este repositório não contém o texto ou o PDF da dissertação, nem o do artigo do ICAR. A fonte
usada para "os valores efetivamente publicados" é `scripts/Analise_Sensibilidade_2.0.py`
**na versão anterior à correção do termo de massa** (`git show <commit-anterior>:
scripts/Analise_Sensibilidade_2.0.py`), que usa exatamente a configuração "defesa"
(`GM_T=0,603`, `GM_L=2,65`, `m_usv=21,987`) identificada em `docs/DIVERGENCIA_PARAMETROS.md` como
a mesma assinatura de parâmetros da dissertação. **Isto é a melhor reconstrução disponível, não
uma confirmação visual contra a Figura 42** — essa confirmação nunca foi feita, e não será, dado
que a dissertação é um documento fechado. Qualquer divergência entre os números abaixo e o
efetivamente impresso na dissertação ou no artigo do ICAR não é um erro deste documento — é
esperado, dado que este repositório não busca mais reproduzir aqueles números.

## 2. Fator composto de rigidez (isolando o erro geométrico, `m_usv=21,987kg` fixo)

Rigidez restauradora = `GM · m_suportada`. Na configuração da dissertação
(`m_usv = 21,987 kg`, `m_HUAUV = 10,0 kg`), dois erros multiplicam-se:
`GM_T`/`GM_L` codificados (não geométricos) e a massa suportada usada no
termo restaurador (só `m_usv`, sem somar `m_HUAUV` quando pousado — o bug
de `docs/ACHADOS_AUDITORIA.md` seção 12.1/13.4, corrigido em todos os 8 scripts nesta fase,
`docs/DECISOES.md`).

`GM_T`/`GM_L` geométricos para `m=21,987 kg` (`src/hydro.py`, reaproveitando
`KG=0,1328` — o único `KG` medido, mas para a configuração de massa **diferente**, com a caixa de
hardware; ver ressalva na seção 4 — cálculo mantido aqui só para isolar o efeito geométrico,
**não porque `m_usv=21,987kg` seja uma configuração que este repositório ainda valida ou vá
voltar a usar**):

| | dissertação (codificado) | geométrico (`src/hydro.py`) |
|---|---|---|
| `GM_T` | 0,603 m | 2,1318 m |
| `GM_L` | 2,650 m | 3,1162 m |

| | rigidez dissertação (`GM·m_usv`) | rigidez correta (`GM·(m_usv+m_HUAUV)`) | fator |
|---|---|---|---|
| roll (`GM_T`)  | 0,603 × 21,987 = 13,258 | 2,1318 × 31,987 = 68,189 | **5,143×** |
| pitch (`GM_L`) | 2,650 × 21,987 = 58,266 | 3,1162 × 31,987 = 99,678 | **1,711×** |

O fator de roll (5,14×) confirma, com o `GM_T` geometricamente recalculado
(2,1318 m, contra o 2,145 m citado sem derivação em ACHADOS
§13.3), o fator ~5,2 já estimado ali — a diferença entre 5,14 e 5,2 é da
precisão do `GM_T` usado, não de método. **O fator de pitch é diferente do
de roll** (1,71× contra 5,14×) — os dois têm proveniência física distinta
(`GM_T` estava muito mais errado que `GM_L` na dissertação: o erro de `I_wp` por um fator ~3,5,
seção 4 de ACHADOS, afeta os dois eixos de forma desigual porque a correção geométrica
de `GM_L` desta massa (3,1162 vs 2,65, +18%) é proporcionalmente menor que
a de `GM_T` (2,1318 vs 0,603, +253%)).

## 3. Aplicado às inclinações publicadas

`scripts/Analise_Sensibilidade_2.0.py`, caso nominal (`gm_t_fac=gm_l_fac=m_fac=1.0`),
pico transiente (`max(|ângulo|)` em `t∈[0,15]s`) — a métrica mais próxima do
que uma figura de sensibilidade tipicamente reporta:

| | publicado (script original, antes desta fase) | com o erro geométrico isolado corrigido (÷ fator composto, `m_usv=21,987kg` ainda fixo) |
|---|---|---|
| roll  | 12,389° | **2,409°** |
| pitch | 3,937°  | **2,301°** |

Nenhum destes dois números — nem o publicado, nem o "corrigido" — é o que este repositório
reporta hoje como predição. A predição atual (seção 0 acima, `m_usv=24,37838kg`, `src/hydro.py`)
é a única usada daqui em diante; os números desta seção só documentam a origem histórica da
divergência.

**Ressalva sobre aplicar um fator estático a um pico dinâmico**: o fator
acima vem de um balanço de torque em equilíbrio (`GM·m·g·sin(ângulo) =
momento aplicado`), não da resposta transiente completa. Rigidez maior
também muda a frequência natural do sistema, o que altera a razão entre
pico transiente e nível de equilíbrio — a divisão direta do pico publicado
pelo fator assume que essa razão não muda entre as duas configurações, o
que é uma aproximação, não um recálculo exato da ODE.

## 4. Ressalva sobre o `GM_T`/`GM_L` "correto" usado na seção 2

Os valores geométricos usados na seção 2 (`GM_T=2,1318`, `GM_L=3,1162`) reaproveitam
`KG=0,1328`, medido apenas para `m_usv=24,37838 kg` (com a caixa de hardware) — uma aproximação
para uma configuração de massa que este repositório não usa mais. Isso é aceitável aqui porque a
seção 2 é um cálculo histórico/diagnóstico (isolar o efeito do erro de `GM_T`/`GM_L`, mantendo a
massa da dissertação fixa para comparação), não uma predição vigente — a predição vigente usa
`m_usv=24,37838kg` com o `GM_T`/`GM_L` geométricos dessa própria massa (seção 0), sem nenhuma
reutilização de `KG` entre configurações.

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

# diferenca de massa (secao 0):
diff_massa = 24.37838 - 21.987   # 2.39138 kg, ~10.9% de 21.987

# roll_pub, pitch_pub: rodar scripts/Analise_Sensibilidade_2.0.py na versao
# anterior a esta fase (git show <commit>:scripts/Analise_Sensibilidade_2.0.py),
# ler max(abs(degrees(sol_nom.y[3]))) e max(abs(degrees(sol_nom.y[4])))
```

Script ad-hoc, não versionado nesta fase (mesmo status dos demais scripts de
diagnóstico desta linha de trabalho).
