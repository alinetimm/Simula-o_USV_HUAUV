# _attic/ — quarentena

Nada foi deletado nesta reestruturação. Todo item aqui estava na raiz de `Validacao_USV/` antes
da reorganização e foi movido para cá preservando o nome/caminho original (sem subpastas — todos
estavam soltos na raiz). Cada um está aqui por um de dois motivos: **(A) parece ser material do
Hydrone que ficou para trás** quando o restante do material do Hydrone foi migrado para
`Validacao_modelo_hydrone` nesta mesma sessão, ou **(B) é uma saída órfã** — arquivo gerado por um
script que não existe mais neste repositório (foi migrado) ou por uma versão antiga de um script
que ainda está aqui mas cujo comportamento atual não reproduz mais esse arquivo.

**Nenhum destes 29 itens estava na lista de migração original.** Foram descobertos durante a
reestruturação. Recomendação: revisar e decidir se acompanham o material do Hydrone para
`Validacao_modelo_hydrone` (que ainda não recebeu push — está preparado localmente).

## (A) Material do Hydrone não incluído na migração original

| Item | Por que parece ser do Hydrone |
|---|---|
| `AUDITORIA_MODELO.csv` | Tabela de auditoria de parâmetros do CAD do Hydrone (massa, inércias, CoB/CoG, coeficientes rotacionais identificados em `parte_D`/`parte_E`, migrados). |
| `TABELA_VALIDACOES.csv` | Tabela "o que os ensaios do Hydrone permitem validar" (travessia ar-água, log_498, etc.). |
| `RELATORIO_VALIDACAO.txt` | Título literal: "MODELO DINÂMICO DO VEÍCULO HÍBRIDO AÉREO-SUBAQUÁTICO HYDRONE J v1". |
| `RELATORIO_VALIDACAO_REGIMES.txt` | Título literal: "Hydrone J v1", referencia `modelo_congelado.py` (migrado). |
| `metricas_validacao.csv` | Colunas (`amp_ratio`, `categoria`, `INCONCLUSIVO_SEM_EXCITACAO`) batem exatamente com a saída de `metrics.py`/`validation_decision.py` (migrados). |
| `Hydrone_Validacao_Metodologia.docx` | Documento de metodologia do Hydrone (não é documentação de gestão — ver decisão do item 5). |
| `Autonomia de decolagem e pouso do Hydrone.pdf` | Título literal menciona o Hydrone. |
| `log_498_UnknownDate__{FILE,MSG,PARM,RCIN,RCOU}.csv` (5 arquivos) | Duplicatas byte-a-byte de arquivos já presentes em `csv_out/`, que **foi** migrado. Confirmado com `diff -q` antes de mover. |
| `ensaio_completo_overlay.png`, `overlay_estrutural_ÁGUA_AR.png`, `overlay_estrutural_AR_ÁGUA.png` | Saídas do `parte_C_overlay_estrutural.py`/`generate_results.py` (migrados) — nenhum script restante neste repositório as gera. |
| `parte_D_identificacao.png`, `parte_E_acoplado.png`, `parte_F_ge.png` | Saídas de `parte_D_reparametrizado.py`, `parte_E_acoplamento.py`, `parte_F_efeito_solo.py` (migrados). |
| `1_simulacao_1kg_paper.pdf` … `5_overlay_sim10kg_vs_experimento.pdf` (5 arquivos) | Sequência de figuras de referência comparando 1 kg (massa do artigo) vs 10 kg (Hydrone atual) — nenhum script presente neste repositório os gera. |
| `simulacao_hydrone.pdf`, `validacao_congelado.pdf`, `experimento.pdf`, `fig1_missao_completa.pdf`, `fig3_submerso_quantitativo.pdf` | Nomes e conteúdo (missão completa, submerso) apontam para o Hydrone; nenhum script presente os gera. |

## (B) Saídas órfãs do próprio USV WhiteBoat (script mudou, saída antiga ficou)

| Item | Motivo |
|---|---|
| `DiagAnt_Heave_SimVsExp.pdf`, `DiagAnt_Simulacao.pdf` | Saídas de uma versão **anterior** de `Overlay_SimVsExp.py` (o docstring do script menciona uma reescrita "v2 — auto-evento"). Rodando o script atual (confirmado em `REPRO_LOG.md`) com `00000180.BIN` presente, ele só gera `DiagAnt_Angular_SimVsExp.pdf` — estes dois arquivos não são mais reproduzidos por nenhum caminho de código atual. |
| `overlay_sim_vs_exp.pdf` | Nenhum script em `scripts/` contém a string `overlay_sim_vs_exp` em qualquer chamada de `savefig`. Origem não identificada — provavelmente de um script já removido em versão anterior do repositório. |

## O que NÃO está aqui

Os 21 PDFs que `Overlay_SimVsExp.py` e `Validacao_2026.py` geram **hoje**, confirmados por
reprodução nesta sessão, foram para `results/` (e agora são regenerados a cada execução, não
versionados — ver `.gitignore`).
