# CIRCULARIDADE.md — GM_T em scripts/Overlay_SimVsExp.py

## Evidência textual (linhas atuais, commit `3c131aa` em diante)

- Declaração e uso do parâmetro: `GM_T = 1.177` — `scripts/Overlay_SimVsExp.py:82`.
- Docstring que descreve a ambiguidade fast-vs-deriva: `scripts/Overlay_SimVsExp.py:34-37`,
  citando explicitamente `scripts/Overlay_SimVsExp.py:36`: *"GM_T≈2.0 m; a deriva tardia (~+5°)
  implica GM_T≈1.18 m (≈ atual)"*.
- Uso em `params` (dicionário passado à dinâmica): `scripts/Overlay_SimVsExp.py:109`
  (`'GM_T': GM_T, ...` dentro de `base_params`).
- Uso no termo restaurador: `scripts/Overlay_SimVsExp.py:144`
  (`gv[3] = params['GM_T']*params['m_usv']*params['g']*np.sin(eta[3])`, dentro de
  `get_restoring_forces`).
- Existência de `implied_GM_T`: `scripts/Overlay_SimVsExp.py:253-260` — função que calcula, a
  partir de um degrau de roll medido, o `GM_T` que o modelo precisaria ter para reproduzi-lo
  exatamente. Chamada em `scripts/Overlay_SimVsExp.py:316` e `:367`, ambas sobre o degrau
  **experimental** (`mr['step']`), nunca sobre o simulado.

(Nota: estas linhas diferem em +2 das citadas no pedido original de auditoria — `scripts/Overlay_SimVsExp.py`
ganhou duas linhas no bloco de configuração quando `LOG_PATH`/`RESULTS_DIR` foram corrigidos para a
estrutura `data/raw/`/`results/` na reestruturação de diretórios, commit `691743e`. Conteúdo
idêntico, só deslocado.)

## Evidência de commit: o comentário original admitia o ajuste

`git log --follow -S"1.177" -- scripts/Overlay_SimVsExp.py` encontra dois commits: `2b6c6a4`
(2026-05-20, introdução do arquivo) e `7d44c95` (2026-06-18, reescrita "v2 — auto-evento"). O
**valor numérico nunca mudou** entre os dois (1.177 nos dois), mas o **comentário ao lado mudou**:

```
@ 2b6c6a4 (2026-05-20, "Adicionado script de validação do modelo dinâmico"):
GM_T      = 1.177             # m  (era 0.603 — corrigido pelo ensaio)

@ 7d44c95 (2026-06-18, "Atualizado algoritmo de validação"):
GM_T     = 1.177     # ver relatório: degrau rápido sugere ~2.0 m (conv. modelo)
```

O comentário original diz, sem ambiguidade, que `1.177` **substituiu** `0.603` (o valor usado em
`scripts/Validacao_2026.py` e nos demais scripts do "conjunto defesa", ver
`docs/DIVERGENCIA_PARAMETROS.md`) e que a mudança foi **"corrigido pelo ensaio"** — isto é, o
próprio autor registra que o parâmetro foi alterado por causa do resultado do ensaio contra o qual
o script depois compara a simulação. Isso não é mais uma coincidência a ser investigada (como
tratado na fase de auditoria anterior, `docs/AUDITORIA_ENTRADA.md`) — é uma admissão textual do
próprio histórico do repositório. A reescrita de 2026-06-18 removeu essa frase do comentário sem
mudar o valor.

## Quantificação: sensibilidade do degrau simulado a GM_T

Rodado com cópias temporárias de `scripts/Overlay_SimVsExp.py` em
`/tmp/.../scripts/{gmt_0603,gmt_2000}.py` (linha `GM_T` substituída por `sed`, nenhum arquivo do
repositório alterado), apontando para o mesmo `data/raw/00000180.BIN`:

| `GM_T` usado | Degrau de roll simulado | Erro vs. exp (+3,21°) | Observação |
|---|---|---|---|
| 0.603 (conjunto "defesa", `Validacao_2026.py`) | +8,24° | 5,03° | pior ajuste dos três |
| **1.177 (valor atual do repo)** | **+4,83°** | **1,62°** | valor citado em `README.md` |
| 2.0 (valor que o próprio docstring, linha 36, diz que o degrau rápido "sugere") | +2,96° | **0,25°** | melhor ajuste dos três — mais perto do zero que o valor realmente usado |

`GM_T` implícito pelo degrau experimental (`implied_GM_T`, independente do `GM_T` do modelo): 1,83 m
em todos os três casos (não muda, porque é calculado só a partir do dado experimental).

**Leitura:** a relação é monotônica — aumentar `GM_T` (mais rigidez restauradora) reduz o degrau de
roll simulado. Trocar `0.603` por `1.177` já reduz o erro de 5,03° para 1,62° (queda de ~68%); ir
até `2.0` reduziria para 0,25° (queda de ~95% em relação ao valor de `0.603`). O valor realmente
usado no repositório (`1.177`) fica **entre** o valor pré-ensaio (`0.603`) e o valor que minimizaria
o erro (`~2.0`, como o próprio docstring nota) — nem o valor "não corrigido" nem o valor de melhor
ajuste, um ponto intermediário sem justificativa numérica própria no código. Isso mostra que o
resultado de validação reportado (erro de 1,62°) é uma função direta de qual dos `GM_T` circulando
no repositório se escolhe usar, não uma propriedade robusta do modelo.

## Status

Não corrigido — instrução explícita desta fase é auditar e documentar, não alterar valores.
Registrado em `INVARIANTES.md` como terceira circularidade conhecida.
