# Cinco cenários de pouso/decolagem vs. limite de segurança físico

Itens 4 e 5 da retomada de 2026-07-28. `results/cenarios.csv` e
`results/fig_6_9_cenarios_seguranca.pdf` — a figura de fechamento do artigo.

## 1. O limite de segurança — estimativa de engenharia, não validada

Não há, em nenhum lugar deste repositório (`docs/ACHADOS_AUDITORIA.md`, README, scripts), um
limite de segurança angular estabelecido. Perguntado à usuária, a decisão foi: derivar um limite
físico da geometria já validada em `src/hydro.py`, deixando explícito que é uma estimativa de
engenharia minha, não um valor que a usuária validou.

**Ângulo de emersão**: o ângulo de roll/pitch em que um dos dois flutuadores perde todo o empuxo
(sai completamente da água). Rotacionando o casco em torno do eixo na linha d'água central, o
ponto a meia-distância (meia-separação para roll, meio-comprimento para pitch) sobe
`(dim/2)·sin(ângulo)`; a emersão ocorre quando essa subida iguala o calado de equilíbrio:

```
ângulo_emersão = arcsin(calado / (dim/2))
```

Com `calado = 0,064643m` (`src/hydro.py`, configuração única):

| eixo | dimensão (`dim`) | `dim/2` | ângulo de emersão |
|---|---|---|---|
| roll  | separação dos flutuadores, `s=0,601m` | `0,3005m` | **12,42°** |
| pitch | comprimento do flutuador, `L=1,27616m` | `0,63808m` | **5,81°** |

Além desse ângulo, o casco perde parte de sua área de linha d'água e a rigidez restauradora
linear (`GM_T`/`GM_L`, a base de todo `src/predicao.py`) deixa de ser uma boa aproximação — então
este limite tem uma segunda leitura, além da física: é também aproximadamente onde o próprio
modelo estático deste repositório começa a perder validade.

**Isto não é um limite de norma, de estabilidade dinâmica completa (curva de braço de
endireitamento/GZ) nem um critério do artigo — é uma estimativa geométrica de primeira ordem.**
Não substitui uma análise de estabilidade formal se uma for necessária para publicação.

## 2. `results/cenarios.csv` — metodologia

`scripts/Cenarios_Metodos_Tipos.py`, configuração única (`m_usv=24,37837kg`, `KG=0,1328`,
`GM_T`/`GM_L`/`A_wp` via `src/hydro.py`). Cinco cenários (posição do pad `[x,y,-0,2]`):

| cenário | posição |
|---|---|
| `Nominal` | `[0, 0]` |
| `Longitudinal_Fwd` | `[L/4, 0]` |
| `Transversal_Stbd` | `[0, B/4]` |
| `Diagonal_Ant` | `[L/4, B/4]` (o pad nominal usado em todo o resto do repositório) |
| `Diagonal_Post` | `[-L/4, -B/4]` |

Cada cenário integrado com `solve_ivp`/`DOP853` (`rtol=atol=1e-6`), `t∈[0,15]s`, duas fases:
`pouso` (`t∈[0,9)`, inclui o degrau de pouso e o platô pousado) e `decolagem`
(`t∈[9,15]`, inclui o pico de downwash com efeito solo, `docs/TRANSIENTE_DOWNWASH.md`). Por fase:
`pico_roll_deg`/`pico_pitch_deg` (`max(|ângulo|)` numa grade de 10000 pontos/s dentro da fase) e
`equilibrio_roll_deg`/`equilibrio_pitch_deg` (o ângulo no último instante da fase — para `pouso`,
o platô pousado assentado; para `decolagem`, o valor 4,2s após o fim do voo do HUAUV, quando o
sistema já relaxou de volta perto do zero descarregado).

## 3. Resultado

Nenhum dos dez pares cenário×fase excede o limite de segurança:

| cenário | fase | pico roll | pico pitch | razão roll/limite | razão pitch/limite |
|---|---|---|---|---|---|
| Nominal | pouso | 0,00° | 0,04° | 0,00 | 0,01 |
| Nominal | decolagem | 0,00° | 0,07° | 0,00 | 0,01 |
| Longitudinal_Fwd | pouso | 0,00° | 3,42° | 0,00 | 0,59 |
| Longitudinal_Fwd | decolagem | 0,00° | 4,02° | 0,00 | 0,69 |
| Transversal_Stbd | pouso | 3,14° | 0,04° | 0,25 | 0,01 |
| Transversal_Stbd | decolagem | 3,86° | 0,07° | 0,31 | 0,01 |
| **Diagonal_Ant** | pouso | 3,14° | 3,42° | 0,25 | 0,59 |
| **Diagonal_Ant** | **decolagem** | **3,87°** | **4,02°** | **0,31** | **0,69** |
| Diagonal_Post | pouso | 3,14° | 3,45° | 0,25 | 0,59 |
| Diagonal_Post | decolagem | 3,87° | 4,01° | 0,31 | 0,69 |

O pior caso em cada eixo é sempre a fase de **decolagem** dos cenários diagonais — consistente
com `docs/TRANSIENTE_DOWNWASH.md` (o pico de downwash é maior que o degrau estático de pouso). A
margem para o limite de segurança é confortável nos cinco cenários (máximo `0,31×` em roll,
`0,69×` em pitch) — mas pitch chega a **69% do limite estimado** no pior caso, a margem mais
apertada dos dez pares.

## 4. Figura de fechamento

`results/fig_6_9_cenarios_seguranca.pdf` (`scripts/fig_6_9_cenarios_seguranca.py`): pico de cada
cenário na fase de decolagem, barra vermelha se excedesse o limite (nenhuma excede — todas azuis),
linha tracejada no limite de segurança, e os pontos experimentais sobrepostos — pico de
`[-5,+15]s` em torno de cada evento de `results/tabela_validacao.csv`, nível de base removido
(mesma medida de `docs/TRANSIENTE_DOWNWASH.md`), excluindo os dois eventos de manuseio do barco
(recolhimento, não pouso).

## 5. Reprodutibilidade

```python
import sys; sys.path.insert(0, "src")
from hydro import hidrostatica
h = hidrostatica(m=24.37837, rho=1025, L=1.27616, s=0.601, d=0.220, KG=0.1328)
calado = h["calado"]   # 0.064643 m
s, L = 0.601, 1.27616
angulo_emersao_roll = np.degrees(np.arcsin(calado / (s / 2)))    # 12.4224
angulo_emersao_pitch = np.degrees(np.arcsin(calado / (L / 2)))   # 5.8145
```

`results/cenarios.csv` gerado por `scripts/Cenarios_Metodos_Tipos.py` (bloco `if __name__ ==
"__main__"`). Figura gerada por `scripts/fig_6_9_cenarios_seguranca.py`, que lê
`results/cenarios.csv` e recalcula os picos experimentais direto de `data/raw/*.BIN` — nenhum
número digitado em nenhum dos dois.
