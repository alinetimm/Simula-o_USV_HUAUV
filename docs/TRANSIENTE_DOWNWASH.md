# Transiente de downwash com efeito solo na decolagem: previsto x campo

Item 3 (prioridade), correção ao prompt 13b/retomada de 2026-07-28. Compara o pico do transiente
de roll/pitch que o modelo prevê na decolagem — atribuído ao downwash do HUAUV amplificado por
efeito solo — contra o que os seis logs de `data/raw/` realmente mostram.

## 0. Achado prévio: a premissa de 14°/7° vinha de um bug numérico, corrigido nesta fase

A premissa desta tarefa era que o modelo prevê picos de **14° em roll e 7° em pitch**. Rodando os
scripts recém-migrados para a configuração única (item 2), esse número não reproduz — e a
investigação achou por quê: `scripts/Cenarios_Metodos_Tipos.py` e
`scripts/Comparação_de_métodos.py` computavam o coeficiente de efeito solo como

```python
k_ge = 1 + (k_ge_max - 1) / (1 + (z_relative / (c_ge * R_rotor)))**2
```

sem nunca impor `z_relative >= 0`. Como `z_relative = z_huauv - z_deck` pode ficar negativo
durante o transiente (o casco oscilando em heave), o denominador `(1 + ratio)²` passa por **zero**
quando `ratio = -1` (`z_relative = -c_ge·R_rotor`) — uma singularidade genuína, não um efeito
físico. Rodar o cenário `Diagonal_Ant` na configuração antiga (massa/GM_T da dissertação, antes
desta fase) reproduz um pico de **10,75° roll / 5,58° pitch**, com `RuntimeWarning: overflow
encountered in scalar power` no mesmo instante do pico — o número não é confiável, é o sintoma da
divisão quase por zero. `scripts/Validacao_2026.py` já tinha a correção certa (`z_relative =
max(z_huauv - z_deck, 0.0)`, com o comentário "Limitar para evitar valores negativos") — os outros
dois não. Corrigido nesta fase (item 2), replicando exatamente a mesma correção.

**Isto não é uma alegação de que "14°/7°" nunca foi um número real** — é o registro de que,
neste repositório, hoje, com o bug de efeito solo corrigido e a configuração única de massa, o
modelo não reproduz 14°/7°. Os dois números (a premissa original e o valor corrigido) são
reportados abaixo lado a lado.

## 1. Previsão corrigida

`scripts/Cenarios_Metodos_Tipos.py`, cenário `Diagonal_Ant` (pad nominal `[L/4, B/4, -0,2]`,
configuração única `m_usv=24,37837kg`), integração `DOP853` de alta precisão
(`rtol=atol=1e-9`, `max_step=0,01s`, sem avisos de overflow):

| | previsto (bug de efeito solo corrigido) | premissa original desta tarefa |
|---|---|---|
| pico de roll | **3,869°** (em `t=10,56s`, fase de decolagem) | 14° |
| pico de pitch | **4,019°** (em `t=10,54s`, fase de decolagem) | 7° |

O equilíbrio pousado (`t=8s`, antes da decolagem) é `roll=+2,121°`, `pitch=-1,852°` — o pico do
transiente de decolagem é uma excursão adicional acima desse patamar, não a partir de zero.

## 2. Dado de campo: pico em `[-5, +15]s`, nível de base removido

Para cada evento de `results/tabela_validacao.csv` (instante próprio de cada canal, `t_roll`/
`t_pitch`), medi o `max(|sinal − mediana da janela de base|)` em `[te-5, te+15]s`, com a janela de
base em `[te-9, te-1]s` (mesma convenção de `BASELINE_WIN`,
`scripts/Overlay_SimVsExp.py`). O piso ambiente pico-a-pico é `max−min` do sinal bruto na mesma
janela de base.

| log | canal | t | pico `[-5,+15]s` | piso ambiente pp | pico/piso |
|---|---|---|---|---|---|
| 178 | roll  | 284,1 | 3,065° | 3,210° | 0,95 |
| 178 | pitch | 280,8 | 2,215° | 3,080° | 0,72 |
| 178 | roll  | 316,9 | 5,545° | 3,750° | 1,48 |
| 178 | pitch | 316,8 | 4,750° | 4,670° | 1,02 |
| 179 | roll  | 94,1  | 2,945° | 1,770° | 1,66 |
| 180 | roll  | 66,9  | 4,780° | 2,690° | 1,78 |
| 180 | pitch | 88,7  | 3,775° | 3,120° | 1,21 |
| 180 | roll  | 129,9 | 3,095° | 5,600° | 0,55 |
| 180 | pitch | 132,3 | 2,035° | 3,620° | 0,56 |
| 180 | roll  | 180,4 | 2,850° | 2,200° | 1,30 |
| 180 | pitch | 183,3 | 3,040° | 2,450° | 1,24 |
| 181 | roll  | 207,4 | 4,080° | 0,690° | 5,91 |
| 181 | pitch | 210,4 | 3,440° | 3,920° | 0,88 |
| 183 | pitch | 328,0 | 3,190° | 1,540° | 2,07 |
| 183 | roll  | 375,6 | 6,010° | 3,760° | 1,60 |
| 183 | pitch | 369,8 | 6,565° | 4,900° | 1,34 |
| 183 | roll  | 404,1 | 1,800° | 3,270° | 0,55 |
| 183 | pitch | 403,2 | 3,500° | 1,930° | 1,81 |
| 183 | roll  | 448,3 | 1,890° | 0,910° | 2,08 |
| 183 | pitch | 447,5 | 3,240° | 2,350° | 1,38 |
| 183 | roll  | 477,0 | 2,150° | 1,570° | 1,37 |
| 183 | pitch | 472,5 | 2,370° | 2,600° | 0,91 |
| 183 | pitch | 502,2 | 4,220° | 3,130° | 1,35 |
| 183 | roll  | 563,0 | 2,400° | 1,470° | 1,63 |
| 183 | pitch | 569,0 | 1,930° | 3,100° | 0,62 |
| 183 | pitch | 598,0 | 2,770° | 4,810° | 0,58 |
| 183 | roll  | 608,3 | 2,415° | 1,730° | 1,40 |
| 183 | pitch | 642,8 | 2,890° | 3,530° | 0,82 |
| 183 | roll  | 663,0 | 2,460° | 1,670° | 1,47 |
| 183 | pitch | 685,7 | 4,105° | 4,170° | 0,98 |
| 183 | roll  | 702,6 | 1,660° | 1,840° | 0,90 |
| **183** | **roll**  | **731,1** | **70,150°** | 1,650° | 42,52 |
| **183** | **pitch** | **724,3** | **7,220°** | 3,250° | 2,22 |

**Os dois eventos em negrito (183, `t≈731/724`) são o recolhimento do barco ao fim da sessão**
(`docs/ACHADOS_AUDITORIA.md` seção 7: "+43,47° em `00000183.BIN`... não é um pouso"), não um
transiente aerodinâmico — a janela `[-5,+15]s` de ambos se sobrepõe ao manuseio físico do barco.
**Excluídos das estatísticas-resumo abaixo**, mas reportados na tabela para transparência (o
detector automático não distingue os dois).

## 3. Comparação e conclusão

| canal | mediana observada (`n`, excl. recolhimento) | máximo observado (excl. recolhimento) | piso ambiente pp mediano | previsto (corrigido) | previsto/mediana | previsto/máximo |
|---|---|---|---|---|---|---|
| roll  | 2,850° (n=15) | 6,010° | 1,805° | 3,869° | **1,36×** | 0,64× |
| pitch | 3,215° (n=16) | 6,565° | 3,130° | 4,019° | **1,25×** | 0,61× |

**Conclusão: o dado de campo é compatível, em ordem de grandeza, com o pico previsto pelo modelo
corrigido — não com a premissa original de 14°/7°.**

- A premissa original (14° roll, 7° pitch) seria **incompatível por um fator de 4,9× (mediana) a
  2,3× (máximo) em roll**, e **2,2× (mediana) a 1,1× (máximo) em pitch** — mas essa premissa vinha
  de um bug de divisão quase por zero (seção 0), não de uma previsão física válida.
- O modelo corrigido (3,869° roll, 4,019° pitch) **superestima a mediana observada em 1,36× (roll)
  e 1,25× (pitch)** — uma superestimativa moderada, na mesma direção e ordem de grandeza do viés
  de 12% já registrado para o degrau estático de roll (`docs/DECISOES.md`, README seção 1), não
  uma discrepância de ordem de grandeza.
- O modelo corrigido fica **abaixo** do pico máximo individual observado (0,64× em roll, 0,61× em
  pitch) — alguns eventos de campo (183@375,6/369,8, o segundo par de eventos com maior amplitude
  de degrau já identificado nesta linha de trabalho) mostram excursões maiores que a previsão do
  modelo.
- **Escala**: o piso ambiente pico-a-pico é `1,8°` em roll e `3,13°` em pitch — **quase idêntico
  à mediana do pico observado em pitch (`3,215°` vs `3,13°`)**. Isso reforça o achado já
  registrado em `docs/PODER_DO_TESTE.md`: o canal de pitch está perto do piso de ruído mesmo numa
  janela de 20s, não só na janela de amplitude de 6-12s usada para medir degraus. Em roll, o pico
  observado (mediana `2,85°`) já está claramente acima do piso (`1,805°`), uma razão sinal-ruído
  de `1,58` nesta janela mais larga.

## 4. Reprodutibilidade

```python
WIN = (-5.0, 15.0)
BASE_WIN = (-9.0, -1.0)

def pico_baseline_removido(t, sig, te):
    mb = (t >= te + BASE_WIN[0]) & (t < te + BASE_WIN[1])
    baseline = np.median(sig[mb])
    mw = (t >= te + WIN[0]) & (t <= te + WIN[1])
    dif = sig[mw] - baseline
    pico = np.abs(dif).max()
    pp_baseline = sig[mb].max() - sig[mb].min()
    return pico, pp_baseline

# para cada linha de results/tabela_validacao.csv, canal roll/pitch, usando
# t_roll/t_pitch como ancora (proprio instante de cada canal); logs lidos
# diretamente de data/raw/*.BIN (nao alterados)
```

Previsão do modelo: `scripts/Cenarios_Metodos_Tipos.py`, cenário `Diagonal_Ant`, `solve_ivp`
`DOP853`, `rtol=atol=1e-9`, `max_step=0,01s`, `t∈[0,15]s`. Script de comparação ad-hoc, não
versionado nesta fase (mesmo status dos demais scripts de diagnóstico desta linha de trabalho).
