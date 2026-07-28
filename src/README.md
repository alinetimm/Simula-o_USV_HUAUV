# src/

Três módulos, cada um com um propósito único (nenhuma duplicação de física entre eles):

- **`hydro.py`** — deriva a hidrostática do casco (calado, `A_wp`, `I_wp`, `GM_T`, `GM_L`) da
  geometria do desenho técnico, em vez de constantes digitadas. Autoteste embutido
  (`python src/hydro.py`) contra `docs/ACHADOS_AUDITORIA.md` seção 11.
- **`predicao.py`** — degrau estático de roll/pitch e período natural de roll, a partir da
  hidrostática de `hydro.py` e da posição do pad de pouso. Autoteste embutido
  (`python src/predicao.py`).
- **`eventos.py`** — detector multi-evento de degraus sustentados em roll/pitch, substituindo o
  viés de seleção "maior amplitude" do `detect_event` original de
  `scripts/Overlay_SimVsExp.py` (ver `docs/DECISOES.md`, 2026-07-27).

## Configuração única de massa/geometria (2026-07-28)

**Todos os 8 scripts de simulação usam `hydro.py`** — `m_usv=24,37837kg` (com a caixa de
hardware, o único `KG` medido, `KG=0,1328`), pad de pouso em `[L/4, B/4, -0,2]`. Nenhum script
contém `GM_T`, `GM_L`, `A_wp` ou `I_wp` como constante digitada; todos importam
`hidro.hidrostatica()` e reproduzem `GM_T=1,966m`, `GM_L=2,870m`.

Isto substitui um bloqueio anterior: até 2026-07-27, 6 dos 8 scripts usavam `m_usv=21,987kg`
(a massa da dissertação, sem a caixa de hardware), para a qual não havia `KG` medido — aplicar
`hydro.py` exigiria inventar um `KG`, ou back-calculá-lo do próprio `GM_T=0,603` da dissertação
(circular por construção). Esse bloqueio deixou de existir por decisão da usuária: a validação
passou a usar uma única configuração de massa em todos os scripts, não mais duas
(`docs/DECISOES.md`, 2026-07-28) — a configuração de `21,987kg` não é mais usada por nenhum
script deste repositório. A divergência que essa mudança de massa (e o erro geométrico de
`GM_T`/`GM_L`) introduz em relação aos números publicados na dissertação e no artigo do ICAR está
registrada, não como pendência de correção, em `docs/DIVERGENCIA_DISSERTACAO.md` — esses dois
documentos são fechados e não serão corrigidos.

## Histórico

Este diretório já esteve deliberadamente vazio numa fase anterior (ver `docs/DECISOES.md`,
2026-07-26) — a razão dada então (extrair um módulo compartilhado dos 8 scripts seria
refatoração de código arriscada) não se aplica aos três módulos acima, que são código
genuinamente novo (hidrostática derivada, predição direta, detecção multi-evento), não uma
extração de lógica já existente nos 8 scripts.
