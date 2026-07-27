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

## Por que só 2 dos 8 scripts de simulação usam `hydro.py`/`predicao.py`

`scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py` usam `m_usv=24,37838` kg, a massa para
a qual `docs/ACHADOS_AUDITORIA.md` valida a geometria (`KG=0,1328`, "caixa de hardware a ré"). Os
outros 6 scripts (`Analise_de_sensibilidade.py`, `Analise_Sensibilidade_2.0.py`, `Animation.py`,
`Cenarios_Metodos_Tipos.py`, `Comparação_de_métodos.py`, `Simulação_completa.py`) usam
`m_usv=21,987` kg — uma configuração de carga diferente (anterior à caixa de hardware), para a
qual não há um `KG` validado. Aplicar `hydro.py` a esses 6 exigiria inventar um `KG`, ou
back-calculá-lo do próprio `GM_T=0,603` que o documento-fonte já invalidou (circular por
construção). Não feito — ver `docs/DECISOES.md`, 2026-07-27, para o registro completo e o que
falta para resolver isso (medir/estimar `KG` da configuração antiga).

## Histórico

Este diretório já esteve deliberadamente vazio numa fase anterior (ver `docs/DECISOES.md`,
2026-07-26) — a razão dada então (extrair um módulo compartilhado dos 8 scripts seria
refatoração de código arriscada) não se aplica aos três módulos acima, que são código
genuinamente novo (hidrostática derivada, predição direta, detecção multi-evento), não uma
extração de lógica já existente nos 8 scripts.
