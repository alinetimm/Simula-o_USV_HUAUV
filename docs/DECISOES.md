# DECISOES.md — registro de decisões estruturais, com data

Este documento registra decisões que mudaram o repositório de forma não-óbvia a partir do código
ou do `git log` sozinhos — por quê, não só o quê. Para o histórico completo de commits, ver
`git log`. Para os documentos de auditoria numérica, ver `docs/REPRO_LOG.md`,
`docs/INVENTARIO_LOGS.md`, `docs/RASTREABILIDADE.md`, `docs/AUDITORIA_ENTRADA.md`.

## 2026-07-26 — Espelho de segurança

Antes de qualquer operação neste documento, foi criado `git clone --mirror` do estado do
repositório em `/tmp/backup_usv.git` (fora do repositório, não versionado). Atualizado antes de
cada operação destrutiva subsequente (rewrite de história, remoção de arquivos).

## 2026-07-26 — Migração do material do HUAUV para `Validacao_modelo_hydrone`

**O quê:** 22 itens (`parte_A_sync_transicao.py` … `parte_F_efeito_solo.py`,
`modelo_congelado.py`, `hydrone_validacao.py`, `validacao_hydrone_completa.py`,
`Overlay_completo.py`, `Transição_completa_overlay.py`, `gerar_5_resultados.py`, `metrics.py`,
`synchronize.py`, `validation_decision.py`, `generate_results.py`, `log_to_csv.py`, `csv_out/`,
`log_37_UnknownDate.bin`, `log_38_UnknownDate.bin`, `log_498_UnknownDate.bin`, dois `.tlog`) foram
extraídos com `git filter-repo --path ... --path-rename ...` e mesclados (`--allow-unrelated-
histories`) num clone local de `Validacao_modelo_hydrone`, preservando autoria e data originais.
**Não empurrado ao GitHub** — preparado em `$SCRATCH/hydrone_merged` para revisão.

**Por quê excluído da lista:** `Validacao_2026.py` estava na lista original de migração, mas foi
mantido em `Validacao_USV`. Ele usa `m_usv`, `GM_T` de casco e cenários `R_PAD` — a mesma
assinatura de `scripts/Overlay_SimVsExp.py` (modelo do USV WhiteBoat), não a assinatura
`PARAMS_HYDRONE` dos demais 12 arquivos migrados. O commit que o introduziu (`09d869c`,
2026-06-16) também introduziu os seis `.BIN` do Rover e `Overlay_SimVsExp.py` no mesmo commit —
entrelaçado com a trilha USV, não com a do Hydrone. Ele cita `data/raw/00000180.BIN` em
comentário (proveniência de calibração, não leitura em runtime) — ver `README.md` seção 5.

**Bug encontrado e corrigido durante a extração:** 13 dos 22 itens viviam sob
`Simula-o_USV_HUAUV/<nome>` antes de renomeados para a raiz no commit `7d44c95` (2026-06-18). Um
`git filter-repo --path <nome>` simples teria perdido a autoria original de 2026-06-16 para esses
13 arquivos. Corrigido com `--path-rename` explícito para cada caminho antigo.

**Colisões no destino:** `Validacao_modelo_hydrone` já tinha histórico próprio, não relacionado, e
já continha `synchronize.py`, `metrics.py`, `generate_results.py` (conteúdo divergente — a versão
de `Validacao_USV` era estritamente mais avançada nas três) e `log_to_csv.py` (idêntico). Resolvido
a favor de `Validacao_USV` em todos os casos, por decisão explícita, após inspeção de diff e de
autoria (`Validacao_USV` tinha datas de commit mais antigas/reais — 2026-06-16/18/24 — contra um
único commit de importação em massa "Finalização da validação" de 2026-06-28 no destino).

## 2026-07-26 — Reescrita de histórico em `Validacao_USV`

`git filter-repo --invert-paths` removendo `venv/`, `env/`, `__pycache__/`, `files.zip`,
`files (2)/` de todos os commits. Precisou de duas passadas: a primeira só pegou os caminhos
atuais na raiz; sobrou `Simula-o_USV_HUAUV/venv/` e `Simula-o_USV_HUAUV/__pycache__/` (o caminho
anterior à mesma renomeação da seção acima), corrigido numa segunda passada.

Tamanho de `.git`: 180M (15.167 objetos em pacote) → 46M (375 objetos). Conteúdo de `files.zip` e
`files (2)/` verificado antes da remoção (checkout do mirror pré-limpeza): eram cópias duplicadas
de `modelo_congelado.py`, `RELATORIO_VALIDACAO_REGIMES.txt` e `validacao_congelado.pdf`, todos já
presentes normalmente na árvore — nenhum conteúdo único foi perdido.

Tag `baseline-pre-cleanup` preservada através da reescrita (aponta para a árvore equivalente
pós-filtro). Remoto `origin` removido pelo `filter-repo` (comportamento padrão de segurança) e
reconectado manualmente após, sem push.

## 2026-07-26 — Reestruturação em `data/`, `src/`, `scripts/`, `results/`, `docs/`, `_attic/`

Estrutura aplicada via `git mv`. Duas mudanças de código, mínimas e só de caminho (não de lógica
ou constantes): `LOG_PATH` em `scripts/Overlay_SimVsExp.py` passou a apontar para
`data/raw/00000180.BIN`; os `savefig` de `scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py`
passaram a gravar em `results/`. Verificado depois, a partir de um clone novo do commit: stdout de
`Validacao_2026.py` byte-idêntico ao baseline; stdout de `Overlay_SimVsExp.py` idêntico em todo
número, só a linha do caminho do PDF impresso mudou (esperado). Os seis `.BIN` verificados por
md5 contra o mirror pré-reorg: idênticos.

`src/` ficou vazio deliberadamente — ver `src/README.md`: os 8 scripts têm cada um sua própria
cópia do modelo 6-GDL, não byte-idênticas entre si; extrair um módulo compartilhado seria
refatoração de código, fora do escopo de uma reorganização de arquivos com exigência de
comparação numérica exata.

`.gitignore` passou a cobrir `venv/env/__pycache__` e as saídas de `results/`/`data/processed/`.
`results/` foi `git rm --cached` (conteúdo físico mantido no disco, só parou de ser versionado
daqui para frente).

`Hydrone_Cronograma_2026_2027.csv` movido para fora do repositório (`$SCRATCH/fora_do_repo/`), por
decisão explícita.

**Erro cometido e corrigido nesta mesma data:** um `git add -A` amplo antes das edições de caminho
citadas acima, seguido de `git add` por arquivo específico depois, deixou essas duas edições fora
do commit de reestruturação (`89d6cf3`). Descoberto ao conferir o diff pós-commit; corrigido com
um commit seguinte (`691743e`) antes de qualquer validação ser reportada como concluída.

### Razão de cada item em `_attic/` (29 itens, nenhum estava na lista de migração original)

Duplicado de `_attic/README.md` aqui por pedido explícito de registro com data; `_attic/README.md`
é a referência a manter atualizada se novos itens entrarem em quarentena.

**Material do Hydrone, descoberto solto na raiz durante a reestruturação (não a lista original):**
`AUDITORIA_MODELO.csv` e `TABELA_VALIDACOES.csv` (tabelas de auditoria do CAD/ensaios do Hydrone);
`RELATORIO_VALIDACAO.txt` e `RELATORIO_VALIDACAO_REGIMES.txt` (título literal "Hydrone J v1");
`metricas_validacao.csv` (colunas idênticas à saída de `metrics.py`/`validation_decision.py`,
migrados); `Hydrone_Validacao_Metodologia.docx` (metodologia técnica do Hydrone, não documento de
gestão); `Autonomia de decolagem e pouso do Hydrone.pdf` (título cita o Hydrone); cinco CSVs soltos
`log_498_UnknownDate__{FILE,MSG,PARM,RCIN,RCOU}.csv` (duplicatas byte-a-byte, confirmadas por
`diff -q`, de arquivos já presentes em `csv_out/`, que foi migrado); seis PNGs
(`ensaio_completo_overlay.png`, `overlay_estrutural_{ÁGUA_AR,AR_ÁGUA}.png`,
`parte_{D_identificacao,E_acoplado,F_ge}.png`) que são saídas de scripts migrados — nenhum script
restante neste repositório os gera; dez PDFs de referência (`1_simulacao_1kg_paper.pdf` …
`5_overlay_sim10kg_vs_experimento.pdf`, `simulacao_hydrone.pdf`, `validacao_congelado.pdf`,
`experimento.pdf`, `fig1_missao_completa.pdf`, `fig3_submerso_quantitativo.pdf`) sem script gerador
presente.

**Saídas órfãs do próprio USV WhiteBoat:** `DiagAnt_Heave_SimVsExp.pdf` e `DiagAnt_Simulacao.pdf`
são saída de uma versão anterior de `scripts/Overlay_SimVsExp.py` (o docstring do script cita uma
reescrita "v2 — auto-evento"); a versão atual, com `data/raw/00000180.BIN` presente, só gera
`DiagAnt_Angular_SimVsExp.pdf` (confirmado em `docs/REPRO_LOG.md`). `overlay_sim_vs_exp.pdf` não
tem nenhuma chamada `savefig` correspondente em nenhum script presente — origem não identificada.

**Pendência:** nenhum destes 29 itens foi migrado para `Validacao_modelo_hydrone` — ficaram em
quarentena aqui por decisão explícita, para revisão posterior.

## 2026-07-26 — Violação registrada: `baseline/metrics_summary.csv`

Este arquivo foi transcrito à mão a partir de `baseline/overlay_simvsexp_stdout.txt` na sessão de
auditoria anterior a este documento e a `INVARIANTES.md` existirem. Registrado aqui como violação
conhecida do invariante "nenhuma métrica é escrita a mão em documento" (`INVARIANTES.md`). Não
corrigido nesta data — a correção correta é fazer `scripts/Overlay_SimVsExp.py` gravar essas
métricas em arquivo (o script já as calcula; só não as grava), não editar o CSV à mão de novo.

## 2026-07-26 — Auditoria de parâmetros e reenquadramento

### `docs/DIVERGENCIA_PARAMETROS.md`

Matriz de constantes físicas dos 8 scripts em `scripts/`. Achado central: três gerações de
parâmetros coexistem — "dissertação" (`m_usv=21.987`, `GM_T=0.65`, commit `cf9b18f`,
2025-09-17, commit inicial do repositório), "defesa" (`GM_T=0.603`, `GM_L=2.65`, mesma
massa/inércia antiga, commit `c81df59`, 2026-01-20, que introduziu `Cenarios_Metodos_Tipos.py` e
`Analise_Sensibilidade_2.0.py`) e "validação de campo" (massa/inércia do CAD atualizado,
`GM_T=1.177`, commit `2b6c6a4`, 2026-05-20, que introduziu `Overlay_SimVsExp.py` e
`Validacao_2026.py`). `Validacao_2026.py` é híbrido (massa nova, `GM_T` da geração "defesa").
Achado secundário, não coberto por auditoria anterior: `Analise_Sensibilidade_2.0.py` tem os dois
termos de acoplamento heave-pitch (`Z_q_lin` no amortecimento, `MA[2,4]` na massa adicionada) com
sinal invertido em relação aos outros 7 scripts. Não corrigido — fora do escopo desta fase
(instrução explícita de não alterar valores/lógica); precisa de revisão humana.

### `docs/CIRCULARIDADE.md`

`git log -S"1.177" --follow -- scripts/Overlay_SimVsExp.py` encontrou o comentário original do
commit de introdução (`2b6c6a4`, 2026-05-20): `GM_T = 1.177 # m (era 0.603 — corrigido pelo
ensaio)`. O valor nunca mudou desde então; o comentário foi reescrito em `7d44c95` (2026-06-18)
removendo a frase "corrigido pelo ensaio". Quantificado com cópias temporárias em `/tmp` (nenhum
arquivo do repositório alterado): `GM_T=0.603` → erro de validação 5,03°; `GM_T=1.177` (valor
atual) → 1,62°; `GM_T=2.0` (o que o próprio docstring diz que o degrau sugere) → 0,25°, o melhor
ajuste dos três. Adicionado como terceira circularidade conhecida em `INVARIANTES.md`.

### Reconciliação do docstring (docs/RASTREABILIDADE.md seção 6)

Testei se o docstring de `scripts/Overlay_SimVsExp.py` ("+2,9°", "~+5°") ficou obsoleto por uma
mudança posterior no código, rodando o conteúdo exato do arquivo no commit que escreveu esse texto
(`7d44c95`) contra `data/raw/00000180.BIN`: produz `+3,21°`, não `+2,9°`. Ou seja, o texto nunca
bateu com a saída do próprio script, desde a origem — não é uma mudança que o tornou obsoleto.
Corrigido `scripts/Overlay_SimVsExp.py` (docstring apenas, sem tocar lógica/parâmetros): "+2,9°" →
"+3,21°", "~+5°" → "+3,94°", "GM_T≈2.0 m"/"GM_T≈1.18 m (≈ atual)" → "GM_T≈1.83 m"/"GM_T≈1.49 m"
(removida a alegação de que a deriva bate com o valor atual — não bate). Confirmado que a saída
numérica do script não mudou (só o texto do docstring, que não afeta execução).

### `results/metrics_overlay.csv` — correção da violação registrada

`scripts/Overlay_SimVsExp.py` passou a gravar as métricas do relatório em
`results/metrics_overlay.csv` (função `write_metrics_csv`, reaproveitando os mesmos
dicts/variáveis de `print_report`, nenhum valor recalculado). `baseline/metrics_summary.csv`
substituído pela saída gerada. Comparação com o arquivo transcrito à mão anteriormente: **nenhum
valor numérico difere** nas 13 métricas em comum; o arquivo antigo tinha 2 linhas a mais
(`roll_sim_fast_sem_disturbio_tanque`, `pitch_sim_fast_sem_disturbio_tanque`) de um teste manual
pontual (`ENABLE_TANK_DISTURBANCE=False`) que não faz parte da execução normal do script — não
reproduzidas no CSV gerado, e não deveriam ser (não é uma métrica que o script calcula por padrão).

### Migração de evidência do Hydrone em `_attic/`

12 dos 29 itens de `_attic/` (ver `_attic/README.md` para a lista) migrados para
`Validacao_modelo_hydrone` com `git filter-repo` (autoria/data preservadas, incluindo o caminho
histórico `Simula-o_USV_HUAUV/*` para os PNGs que passaram por essa renomeação). Colisão:
`metricas_validacao.csv` já existia no destino (commit `e009ac7`, 2026-06-28, formato antigo sem
`categoria`/`amp_ratio`/`justificativa`).

**Erro cometido e corrigido nesta mesma sessão:** resolvi a colisão inicialmente a favor do
destino (`--ours`), presumindo (sem checar) que era a versão mais recente/completa — mesma
suposição que tinha sido correta nas colisões da migração anterior, mas errada aqui. Conferindo
`metrics.py` (já migrado), a função `build_table` produz exatamente as colunas do lado de
`Validacao_USV` (`categoria`, `amp_ratio`, `sensor`, `justificativa`), não as do destino. Corrigido
com um commit seguinte antes de qualquer push. Lição registrada: checar contra o código
já-migrado, não assumir por data do commit de importação.

Os 17 itens restantes de `_attic/` continuam em quarentena — 5 são duplicatas confirmadas
(`log_498_UnknownDate__*.csv`, já presentes em `csv_out/` migrado), os demais 12 não foram
migrados por falta de julgamento sobre se são evidência ou material de apresentação (ver
`_attic/README.md`).
