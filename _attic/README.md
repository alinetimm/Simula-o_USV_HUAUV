# _attic/ — quarentena

Nada foi deletado nesta reestruturação. Todo item aqui estava na raiz de `Validacao_USV/` antes
da reorganização e foi movido para cá preservando o nome/caminho original (sem subpastas — todos
estavam soltos na raiz). Cada um está aqui por um de dois motivos: **(A) parece ser material do
Hydrone que ficou para trás** quando o restante do material do Hydrone foi migrado para
`Validacao_modelo_hydrone` nesta mesma sessão, ou **(B) é uma saída órfã** — arquivo gerado por um
script que não existe mais neste repositório (foi migrado) ou por uma versão antiga de um script
que ainda está aqui mas cujo comportamento atual não reproduz mais esse arquivo.

**Nenhum destes itens estava na lista de migração original de item 1.** Foram descobertos durante
a reestruturação (29 ao todo). Doze já foram migrados para `Validacao_modelo_hydrone` (ver seção
"Migrados" abaixo, `docs/DECISOES.md`); os 17 restantes seguem em quarentena aqui.

## Migrados para `Validacao_modelo_hydrone` (2026-07-26, fase de auditoria de parâmetros)

Estes 12 itens eram evidência do Hydrone (não lixo/duplicata), confirmados por conteúdo e não só
por nome, e foram extraídos com `git filter-repo` (autoria/data preservadas) e mesclados no clone
local de `Validacao_modelo_hydrone` — **ainda não empurrado ao remoto**. Ver `docs/DECISOES.md`
para o relato completo, incluindo a colisão com `metricas_validacao.csv` (já existia no destino,
resolvida a favor do conteúdo mais completo — que era o de `Validacao_USV`, não o do destino, ao
contrário do padrão das colisões da migração anterior).

- `AUDITORIA_MODELO.csv`, `TABELA_VALIDACOES.csv`, `RELATORIO_VALIDACAO.txt`,
  `RELATORIO_VALIDACAO_REGIMES.txt`, `metricas_validacao.csv`, `Hydrone_Validacao_Metodologia.docx`
- `ensaio_completo_overlay.png`, `overlay_estrutural_ÁGUA_AR.png`, `overlay_estrutural_AR_ÁGUA.png`,
  `parte_D_identificacao.png`, `parte_E_acoplado.png`, `parte_F_ge.png`

## (A) Material do Hydrone ainda não migrado (quarentena)

| Item | Por que parece ser do Hydrone |
|---|---|
| `Autonomia de decolagem e pouso do Hydrone.pdf` | Título literal menciona o Hydrone. |
| `log_498_UnknownDate__{FILE,MSG,PARM,RCIN,RCOU}.csv` (5 arquivos) | Duplicatas byte-a-byte de arquivos já presentes em `csv_out/`, que **foi** migrado. Confirmado com `diff -q` antes de mover. Não migrados porque são cópias redundantes — o conteúdo já está no destino via `csv_out/`, migrar de novo só duplicaria histórico sem adicionar informação. |
| `1_simulacao_1kg_paper.pdf` … `5_overlay_sim10kg_vs_experimento.pdf` (5 arquivos) | Sequência de figuras de referência comparando 1 kg (massa do artigo) vs 10 kg (Hydrone atual) — nenhum script presente neste repositório os gera. Não confirmado como "evidência" vs. "material de apresentação"; não migrado nesta fase por falta desse julgamento. |
| `simulacao_hydrone.pdf`, `validacao_congelado.pdf`, `experimento.pdf`, `fig1_missao_completa.pdf`, `fig3_submerso_quantitativo.pdf` | Nomes e conteúdo (missão completa, submerso) apontam para o Hydrone; nenhum script presente os gera. Mesma ressalva acima. |

## (B) Saídas órfãs do próprio USV WhiteBoat (script mudou, saída antiga ficou)

| Item | Motivo |
|---|---|
| `DiagAnt_Heave_SimVsExp.pdf`, `DiagAnt_Simulacao.pdf` | Saídas de uma versão **anterior** de `Overlay_SimVsExp.py` (o docstring do script menciona uma reescrita "v2 — auto-evento"). Rodando o script atual (confirmado em `REPRO_LOG.md`) com `00000180.BIN` presente, ele só gera `DiagAnt_Angular_SimVsExp.pdf` — estes dois arquivos não são mais reproduzidos por nenhum caminho de código atual. |
| `overlay_sim_vs_exp.pdf` | Nenhum script em `scripts/` contém a string `overlay_sim_vs_exp` em qualquer chamada de `savefig`. Origem não identificada — provavelmente de um script já removido em versão anterior do repositório. |

## O que NÃO está aqui

Os 21 PDFs que `Overlay_SimVsExp.py` e `Validacao_2026.py` geram **hoje**, confirmados por
reprodução nesta sessão, foram para `results/` (e agora são regenerados a cada execução, não
versionados — ver `.gitignore`).
