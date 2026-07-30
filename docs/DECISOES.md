# DECISOES.md — registro de decisões estruturais, com data

Este documento registra decisões que mudaram o repositório de forma não-óbvia a partir do código ou do `git log` sozinhos — por quê, não só o quê. Para o histórico completo de commits, ver `git log`. Para os documentos de auditoria numérica, ver `docs/REPRO_LOG.md`, `docs/INVENTARIO_LOGS.md`, `docs/RASTREABILIDADE.md`, `docs/AUDITORIA_ENTRADA.md`.

## 2026-07-26 — Espelho de segurança

Antes de qualquer operação neste documento, foi criado `git clone --mirror` do estado do repositório em `/tmp/backup_usv.git` (fora do repositório, não versionado). Atualizado antes de cada operação destrutiva subsequente (rewrite de história, remoção de arquivos).

## 2026-07-26 — Migração do material do HUAUV para `Validacao_modelo_hydrone`

**O quê:** 22 itens (`parte_A_sync_transicao.py` … `parte_F_efeito_solo.py`, `modelo_congelado.py`, `hydrone_validacao.py`, `validacao_hydrone_completa.py`, `Overlay_completo.py`, `Transição_completa_overlay.py`, `gerar_5_resultados.py`, `metrics.py`, `synchronize.py`, `validation_decision.py`, `generate_results.py`, `log_to_csv.py`, `csv_out/`, `log_37_UnknownDate.bin`, `log_38_UnknownDate.bin`, `log_498_UnknownDate.bin`, dois `.tlog`) foram extraídos com `git filter-repo --path ... --path-rename ...` e mesclados (`--allow-unrelated- histories`) num clone local de `Validacao_modelo_hydrone`, preservando autoria e data originais. **Não empurrado ao GitHub** — preparado em `$SCRATCH/hydrone_merged` para revisão.

**Por quê excluído da lista:** `Validacao_2026.py` estava na lista original de migração, mas foi mantido em `Validacao_USV`. Ele usa `m_usv`, `GM_T` de casco e cenários `R_PAD` — a mesma assinatura de `scripts/Overlay_SimVsExp.py` (modelo do USV WhiteBoat), não a assinatura `PARAMS_HYDRONE` dos demais 12 arquivos migrados. O commit que o introduziu (`09d869c`, 2026-06-16) também introduziu os seis `.BIN` do Rover e `Overlay_SimVsExp.py` no mesmo commit — entrelaçado com a trilha USV, não com a do Hydrone. Ele cita `data/raw/00000180.BIN` em comentário (proveniência de calibração, não leitura em runtime) — ver `README.md` seção 5.

**Bug encontrado e corrigido durante a extração:** 13 dos 22 itens viviam sob `Simula-o_USV_HUAUV/<nome>` antes de renomeados para a raiz no commit `7d44c95` (2026-06-18). Um `git filter-repo --path <nome>` simples teria perdido a autoria original de 2026-06-16 para esses 13 arquivos. Corrigido com `--path-rename` explícito para cada caminho antigo.

**Colisões no destino:** `Validacao_modelo_hydrone` já tinha histórico próprio, não relacionado, e já continha `synchronize.py`, `metrics.py`, `generate_results.py` (conteúdo divergente — a versão de `Validacao_USV` era estritamente mais avançada nas três) e `log_to_csv.py` (idêntico). Resolvido a favor de `Validacao_USV` em todos os casos, por decisão explícita, após inspeção de diff e de autoria (`Validacao_USV` tinha datas de commit mais antigas/reais — 2026-06-16/18/24 — contra um único commit de importação em massa "Finalização da validação" de 2026-06-28 no destino).

## 2026-07-26 — Reescrita de histórico em `Validacao_USV`

`git filter-repo --invert-paths` removendo `venv/`, `env/`, `__pycache__/`, `files.zip`, `files (2)/` de todos os commits. Precisou de duas passadas: a primeira só pegou os caminhos atuais na raiz; sobrou `Simula-o_USV_HUAUV/venv/` e `Simula-o_USV_HUAUV/__pycache__/` (o caminho anterior à mesma renomeação da seção acima), corrigido numa segunda passada.

Tamanho de `.git`: 180M (15.167 objetos em pacote) → 46M (375 objetos). Conteúdo de `files.zip` e `files (2)/` verificado antes da remoção (checkout do mirror pré-limpeza): eram cópias duplicadas de `modelo_congelado.py`, `RELATORIO_VALIDACAO_REGIMES.txt` e `validacao_congelado.pdf`, todos já presentes normalmente na árvore — nenhum conteúdo único foi perdido.

Tag `baseline-pre-cleanup` preservada através da reescrita (aponta para a árvore equivalente pós-filtro). Remoto `origin` removido pelo `filter-repo` (comportamento padrão de segurança) e reconectado manualmente após, sem push.

## 2026-07-26 — Reestruturação em `data/`, `src/`, `scripts/`, `results/`, `docs/`, `_attic/`

Estrutura aplicada via `git mv`. Duas mudanças de código, mínimas e só de caminho (não de lógica ou constantes): `LOG_PATH` em `scripts/Overlay_SimVsExp.py` passou a apontar para `data/raw/00000180.BIN`; os `savefig` de `scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py` passaram a gravar em `results/`. Verificado depois, a partir de um clone novo do commit: stdout de `Validacao_2026.py` byte-idêntico ao baseline; stdout de `Overlay_SimVsExp.py` idêntico em todo número, só a linha do caminho do PDF impresso mudou (esperado). Os seis `.BIN` verificados por md5 contra o mirror pré-reorg: idênticos.

`src/` ficou vazio deliberadamente — ver `src/README.md`: os 8 scripts têm cada um sua própria cópia do modelo 6-GDL, não byte-idênticas entre si; extrair um módulo compartilhado seria refatoração de código, fora do escopo de uma reorganização de arquivos com exigência de comparação numérica exata.

`.gitignore` passou a cobrir `venv/env/__pycache__` e as saídas de `results/`/`data/processed/`. `results/` foi `git rm --cached` (conteúdo físico mantido no disco, só parou de ser versionado daqui para frente).

`Hydrone_Cronograma_2026_2027.csv` movido para fora do repositório (`$SCRATCH/fora_do_repo/`), por decisão explícita.

**Erro cometido e corrigido nesta mesma data:** um `git add -A` amplo antes das edições de caminho citadas acima, seguido de `git add` por arquivo específico depois, deixou essas duas edições fora do commit de reestruturação (`89d6cf3`). Descoberto ao conferir o diff pós-commit; corrigido com um commit seguinte (`691743e`) antes de qualquer validação ser reportada como concluída.

### Razão de cada item em `_attic/` (29 itens, nenhum estava na lista de migração original)

Duplicado de `_attic/README.md` aqui por pedido explícito de registro com data; `_attic/README.md` é a referência a manter atualizada se novos itens entrarem em quarentena.

**Material do Hydrone, descoberto solto na raiz durante a reestruturação (não a lista original):** `AUDITORIA_MODELO.csv` e `TABELA_VALIDACOES.csv` (tabelas de auditoria do CAD/ensaios do Hydrone); `RELATORIO_VALIDACAO.txt` e `RELATORIO_VALIDACAO_REGIMES.txt` (título literal "Hydrone J v1"); `metricas_validacao.csv` (colunas idênticas à saída de `metrics.py`/`validation_decision.py`, migrados); `Hydrone_Validacao_Metodologia.docx` (metodologia técnica do Hydrone, não documento de gestão); `Autonomia de decolagem e pouso do Hydrone.pdf` (título cita o Hydrone); cinco CSVs soltos `log_498_UnknownDate__{FILE,MSG,PARM,RCIN,RCOU}.csv` (duplicatas byte-a-byte, confirmadas por `diff -q`, de arquivos já presentes em `csv_out/`, que foi migrado); seis PNGs (`ensaio_completo_overlay.png`, `overlay_estrutural_{ÁGUA_AR,AR_ÁGUA}.png`, `parte_{D_identificacao,E_acoplado,F_ge}.png`) que são saídas de scripts migrados — nenhum script restante neste repositório os gera; dez PDFs de referência (`1_simulacao_1kg_paper.pdf` … `5_overlay_sim10kg_vs_experimento.pdf`, `simulacao_hydrone.pdf`, `validacao_congelado.pdf`, `experimento.pdf`, `fig1_missao_completa.pdf`, `fig3_submerso_quantitativo.pdf`) sem script gerador presente.

**Saídas órfãs do próprio USV WhiteBoat:** `DiagAnt_Heave_SimVsExp.pdf` e `DiagAnt_Simulacao.pdf` são saída de uma versão anterior de `scripts/Overlay_SimVsExp.py` (o docstring do script cita uma reescrita "v2 — auto-evento"); a versão atual, com `data/raw/00000180.BIN` presente, só gera `DiagAnt_Angular_SimVsExp.pdf` (confirmado em `docs/REPRO_LOG.md`). `overlay_sim_vs_exp.pdf` não tem nenhuma chamada `savefig` correspondente em nenhum script presente — origem não identificada.

**Pendência:** nenhum destes 29 itens foi migrado para `Validacao_modelo_hydrone` — ficaram em quarentena aqui por decisão explícita, para revisão posterior.

## 2026-07-26 — Violação registrada: `baseline/metrics_summary.csv`

Este arquivo foi transcrito à mão a partir de `baseline/overlay_simvsexp_stdout.txt` na sessão de auditoria anterior a este documento e a `INVARIANTES.md` existirem. Registrado aqui como violação conhecida do invariante "nenhuma métrica é escrita a mão em documento" (`INVARIANTES.md`). Não corrigido nesta data — a correção correta é fazer `scripts/Overlay_SimVsExp.py` gravar essas métricas em arquivo (o script já as calcula; só não as grava), não editar o CSV à mão de novo.

## 2026-07-26 — Auditoria de parâmetros e reenquadramento

### `docs/DIVERGENCIA_PARAMETROS.md`

Matriz de constantes físicas dos 8 scripts em `scripts/`. Achado central: três gerações de parâmetros coexistem — "dissertação" (`m_usv=21.987`, `GM_T=0.65`, commit `cf9b18f`, 2025-09-17, commit inicial do repositório), "defesa" (`GM_T=0.603`, `GM_L=2.65`, mesma massa/inércia antiga, commit `c81df59`, 2026-01-20, que introduziu `Cenarios_Metodos_Tipos.py` e `Analise_Sensibilidade_2.0.py`) e "validação de campo" (massa/inércia do CAD atualizado, `GM_T=1.177`, commit `2b6c6a4`, 2026-05-20, que introduziu `Overlay_SimVsExp.py` e `Validacao_2026.py`). `Validacao_2026.py` é híbrido (massa nova, `GM_T` da geração "defesa"). Achado secundário, não coberto por auditoria anterior: `Analise_Sensibilidade_2.0.py` tem os dois termos de acoplamento heave-pitch (`Z_q_lin` no amortecimento, `MA[2,4]` na massa adicionada) com sinal invertido em relação aos outros 7 scripts. Não corrigido — fora do escopo desta fase (instrução explícita de não alterar valores/lógica); precisa de revisão humana.

### `docs/CIRCULARIDADE.md`

`git log -S"1.177" --follow -- scripts/Overlay_SimVsExp.py` encontrou o comentário original do commit de introdução (`2b6c6a4`, 2026-05-20): `GM_T = 1.177 # m (era 0.603 — corrigido pelo ensaio)`. O valor nunca mudou desde então; o comentário foi reescrito em `7d44c95` (2026-06-18) removendo a frase "corrigido pelo ensaio". Quantificado com cópias temporárias em `/tmp` (nenhum arquivo do repositório alterado): `GM_T=0.603` → erro de validação 5,03°; `GM_T=1.177` (valor atual) → 1,62°; `GM_T=2.0` (o que o próprio docstring diz que o degrau sugere) → 0,25°, o melhor ajuste dos três. Adicionado como terceira circularidade conhecida em `INVARIANTES.md`.

### Reconciliação do docstring (docs/RASTREABILIDADE.md seção 6)

Testei se o docstring de `scripts/Overlay_SimVsExp.py` ("+2,9°", "~+5°") ficou obsoleto por uma mudança posterior no código, rodando o conteúdo exato do arquivo no commit que escreveu esse texto (`7d44c95`) contra `data/raw/00000180.BIN`: produz `+3,21°`, não `+2,9°`. Ou seja, o texto nunca bateu com a saída do próprio script, desde a origem — não é uma mudança que o tornou obsoleto. Corrigido `scripts/Overlay_SimVsExp.py` (docstring apenas, sem tocar lógica/parâmetros): "+2,9°" → "+3,21°", "~+5°" → "+3,94°", "GM_T≈2.0 m"/"GM_T≈1.18 m (≈ atual)" → "GM_T≈1.83 m"/"GM_T≈1.49 m" (removida a alegação de que a deriva bate com o valor atual — não bate). Confirmado que a saída numérica do script não mudou (só o texto do docstring, que não afeta execução).

### `results/metrics_overlay.csv` — correção da violação registrada

`scripts/Overlay_SimVsExp.py` passou a gravar as métricas do relatório em `results/metrics_overlay.csv` (função `write_metrics_csv`, reaproveitando os mesmos dicts/variáveis de `print_report`, nenhum valor recalculado). `baseline/metrics_summary.csv` substituído pela saída gerada. Comparação com o arquivo transcrito à mão anteriormente: **nenhum valor numérico difere** nas 13 métricas em comum; o arquivo antigo tinha 2 linhas a mais (`roll_sim_fast_sem_disturbio_tanque`, `pitch_sim_fast_sem_disturbio_tanque`) de um teste manual pontual (`ENABLE_TANK_DISTURBANCE=False`) que não faz parte da execução normal do script — não reproduzidas no CSV gerado, e não deveriam ser (não é uma métrica que o script calcula por padrão).

### Migração de evidência do Hydrone em `_attic/`

12 dos 29 itens de `_attic/` (ver `_attic/README.md` para a lista) migrados para `Validacao_modelo_hydrone` com `git filter-repo` (autoria/data preservadas, incluindo o caminho histórico `Simula-o_USV_HUAUV/*` para os PNGs que passaram por essa renomeação). Colisão: `metricas_validacao.csv` já existia no destino (commit `e009ac7`, 2026-06-28, formato antigo sem `categoria`/`amp_ratio`/`justificativa`).

**Erro cometido e corrigido nesta mesma sessão:** resolvi a colisão inicialmente a favor do destino (`--ours`), presumindo (sem checar) que era a versão mais recente/completa — mesma suposição que tinha sido correta nas colisões da migração anterior, mas errada aqui. Conferindo `metrics.py` (já migrado), a função `build_table` produz exatamente as colunas do lado de `Validacao_USV` (`categoria`, `amp_ratio`, `sensor`, `justificativa`), não as do destino. Corrigido com um commit seguinte antes de qualquer push. Lição registrada: checar contra o código já-migrado, não assumir por data do commit de importação.

Os 17 itens restantes de `_attic/` continuam em quarentena — 5 são duplicatas confirmadas (`log_498_UnknownDate__*.csv`, já presentes em `csv_out/` migrado), os demais 12 não foram migrados por falta de julgamento sobre se são evidência ou material de apresentação (ver `_attic/README.md`).

## 2026-07-27 — Auditoria de parâmetros geométricos e reenquadramento (`docs/ACHADOS_AUDITORIA.md`)

### Verificação do documento-fonte antes de qualquer mudança

Antes de escrever qualquer código, reproduzi de forma independente a cadeia de fórmulas hidrostáticas da seção 3 (calado, `b`, `A_wp`, `I_wp`, `BM_T`, `BM_L`, `GM_T`, `GM_L` a partir de `m`, `rho`, `L`, `s`, `d`, `KG`, `KB`) e as predições da seção 5 — todas batem exatamente com os números do documento. Também cruzei os fatos `[LOG]` contra `data/raw/*.BIN` diretamente: taxa de `ATT` (~50 Hz, confere), `AHRS_TRIM_X`=−0,1216 rad (confere, todos os 6 logs), constância de `THR`/`STER`/`RCOU` em `00000180.BIN` (1609 amostras, confere exatamente), e o detector multi-evento da seção 6 (implementado antes de tocar em qualquer script) reproduz a tabela da seção 7 evento a evento para 5 dos 6 logs (a exceção, `00000183.BIN`, encontra mais candidatos do que o documento lista — log mais longo e mais confuso, 6 ciclos de armar/desarmar; não investigado a fundo, não bloqueia os critérios de aceitação, que não dependem desse log).

**Achado incidental, fora do escopo do documento-fonte:** os horários GPS→UTC em `docs/INVENTARIO_LOGS.md` (fase anterior) estavam sistematicamente 18s adiantados — a conversão não subtraía o offset de segundos bissextos GPS↔UTC. Corrigido nesta data; ver `docs/INVENTARIO_LOGS.md` para o detalhe. `docs/ACHADOS_AUDITORIA.md` já usava a conversão correta.

### `src/hydro.py`, `src/predicao.py`, `src/eventos.py`

Implementados com autoteste obrigatório contra os alvos da seção 11 (tolerância 0,5%) — os dois passam. `src/eventos.py` é um terceiro módulo, além dos dois pedidos explicitamente, para não duplicar o detector multi-evento em `Overlay_SimVsExp.py`, no gerador da tabela e em 5 das 8 figuras (ver docstring do módulo).

### `detect_event` corrigido (`scripts/Overlay_SimVsExp.py`)

Substituído por um wrapper de `eventos.detectar_degraus`, retornando o **primeiro** evento sustentado cronologicamente (não mais o de maior amplitude). Impacto medido: para `00000180.BIN`, o primeiro evento cronologicamente e o de maior amplitude são o mesmo (t=66,8s) — **saída de `Overlay_SimVsExp.py` para este log é numericamente idêntica** à anterior (confirmado rodando e comparando byte-a-byte contra `baseline/`, único diff é a linha do caminho do CSV/PDF, já esperada de fase anterior). O ganho é algorítmico: o detector agora encontra todos os eventos em qualquer log, usado por `scripts/gerar_tabela_validacao.py`.

### `GM_T`, `GM_L`, `A_wp` substituídos por `src/hydro.py` — só em 2 dos 8 scripts

**Aplicado em `scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py`** (os dois com `m_usv=24,37838 kg`, a mesma massa para a qual `docs/ACHADOS_AUDITORIA.md` seção 3 deriva `KG` e valida a geometria). `L` também atualizado de 1,276 para 1,27616 m (`[DESENHO]`, mais preciso).

Diferença medida em `Overlay_SimVsExp.py` (evento 00000180, t=66,8s): `GM_T` 1,177→1,966 m; degrau de roll simulado +4,83°→+3,01°; **erro de validação 1,62°→0,20°**. Diferença **esperada e desejada** — é o resultado central desta fase (ver README). `GM_L` 2,65→2,870 m; `A_wp` 0,5104→0,51155 m² (mudança pequena). Nenhum outro número do relatório mudou.

Em `Validacao_2026.py`: mesma substituição; `Z_qdot`/`Z_q` mudam de −3,1107/−1,9846 para −3,1111/−1,9851 (efeito da precisão maior de `L`, não do `GM_T`); os vetores de posição dos cenários mudam de `0.319` para `0.31904` (mesmo motivo). PDFs de saída mudam (esperado — `GM_T` mudou), não comparados byte-a-byte (não há baseline de imagem, só de `stdout`, que é idêntico exceto pelos números de posição citados).

**NÃO aplicado nos outros 6 scripts** (`Analise_de_sensibilidade.py`, `Analise_Sensibilidade_2.0.py`, `Animation.py`, `Cenarios_Metodos_Tipos.py`, `Comparação_de_métodos.py`, `Simulação_completa.py` — todos com `m_usv=21,987 kg`, a massa/carga "dissertação"/"defesa" antes da caixa de hardware, ver `docs/DIVERGENCIA_PARAMETROS.md`). **Motivo: falta um `KG` validado para essa configuração.** `docs/ACHADOS_AUDITORIA.md` só fornece `KG=0,1328` para a configuração com `m=24,37838` ("caixa de hardware a ré e centralizada", seção 3). `A_wp`/`I_wp`/calado/`b` NÃO dependem de `KG` e poderiam ser calculados para `m=21,987` (testado: `A_wp`≈0,500 m², ~2% diferente do valor digitado atual) — mas `GM_T`/`GM_L` dependem de `KG`, e usar o mesmo `KG=0,1328` da configuração nova seria inventar um dado para uma configuração física diferente. Tentei back-calcular um `KG` a partir do próprio `GM_T=0,603` da dissertação (que o documento-fonte já invalidou) — o resultado seria circular por construção (reproduziria o próprio 0,603). **Isso é reportado, não resolvido**, conforme instrução desta fase de parar diante de input faltante em vez de fabricar um valor. Pendência: medir ou estimar `KG` para a configuração sem a caixa de hardware, se esses 6 scripts precisarem da mesma correção no futuro. Os 6 scripts foram testados (smoke test, rodam sem erro) e continuam com `GM_T`/`GM_L`/`A_wp` digitados como antes — nenhuma mudança numérica neles.

**Critério de aceitação "nenhum script contém GM_T, GM_L, A_wp ou I_wp como constante digitada" não está totalmente satisfeito** — está satisfeito nos 2 scripts com `KG` válido, não nos outros 6, pelo motivo acima.

### `scripts/gerar_tabela_validacao.py` → `results/tabela_validacao.csv`

25 eventos detectados nos 6 logs. Os 4 eventos de roll e 3 de pitch citados literalmente na seção 5 do documento-fonte são reproduzidos dentro de 1 ponto percentual dos valores publicados (0%, 2%, −2%, 9% para roll; 1%, −6%, −15% para pitch) — ver `results/RESULTADOS.md`, seção "Eventos centrais de validação". **O agregado dos 25 eventos automáticos é muito mais ruidoso** (mediana de erro de roll −8,6%, mas faixa até +1950% por causa do evento de +43,47° em `00000183.BIN`; erro de pitch com mediana +34,6%) — a heurística de classificação (CONFIRMA/ANOMALO/NAO_CLASSIFICADO) não separa perfeitamente os casos limpos dos ruidosos, e a suposição de offset nominal fixo (L/4, B/4) para todo evento é conhecidamente inválida para os eventos anômalos (seção 10 do documento-fonte). Isto está declarado explicitamente em `results/RESULTADOS.md` para não ser lido como "erro de 0-9%" generalizado a todos os eventos.

O estimador de período por evento (`periodo_medido` em `scripts/gerar_tabela_validacao.py`) é best-effort e ruidoso por natureza (seção 8 do documento-fonte: sem decaimento livre limpo) — retorna `NaN` para a maioria dos eventos, inclusive o principal (00000180, t=66,8s). O número de período validado (0,604s previsto vs. 0,580s medido, erro 4%) é a referência citada na seção 5.1 do documento-fonte, não reproduzida por este estimador automático.

### 8 figuras (`scripts/fig_6_1*.py` a `fig_6_8*.py`) e `results/RESULTADOS.md`

Todas rodam e geram PDF. `results/RESULTADOS.md` é gerado por `scripts/gerar_resultados_md.py` — nenhum número é digitado nele; vem de `results/tabela_validacao.csv` ou de chamadas diretas a `src/hydro.py`/`src/predicao.py`.

### Erro cometido e corrigido nesta mesma sessão: exclusão acidental de 13 arquivos novos

Depois de rodar os 6 scripts não tocados como smoke-test (fora do repositório em termos de resultado — só para conferir que continuam rodando), limpei os PDFs perdidos que esses scripts escreveram na raiz do repositório com um comando que listava arquivos `??` (não rastreados) do `git status` e apagava todos. **O comando também apagou os 13 arquivos novos desta fase** (`src/hydro.py`, `src/predicao.py`, `src/eventos.py`, `scripts/gerar_tabela_validacao.py`, `scripts/gerar_resultados_md.py`, as 8 figuras), que também estavam `??` por ainda não terem sido adicionados ao git. Percebido ao conferir `git status` logo em seguida (o diretório `src/` não devia estar quase vazio). Recuperados a partir do conteúdo já escrito nesta mesma sessão (nunca commitado, então não recuperável por `git`) e reexecutados — `results/tabela_validacao.csv` e `results/RESULTADOS.md` regenerados são **byte-a-byte idênticos** aos gerados antes do incidente, confirmando que a reconstrução foi fiel. Lição: nunca apagar em lote a partir de uma lista de arquivos não rastreados sem antes inspecionar a lista item a item — `??` mistura lixo genuíno com trabalho novo ainda não commitado.

## 2026-07-27 — Correção de FÍSICA: termo restaurador usava massa errada (docs/ACHADOS_AUDITORIA.md §12)

**Esta é uma mudança de física, não de caminho ou de refatoração.** A fase anterior (mesma data) tornou `GM_T`/`GM_L`/`A_wp` geometricamente derivados, mas manteve um bug pré-existente: o termo restaurador (`get_restoring_forces`) e as fórmulas fechadas correlatas (`implied_GM_T`, o equilíbrio analítico impresso) calculavam a rigidez restauradora com `m_usv` sozinho, mesmo com o HUAUV pousado. Fisicamente, o volume deslocado quando o HUAUV está no convés suporta `m_usv+m_HUAUV` (34,378 kg), não `m_usv` (24,378 kg) — a rigidez estava subestimada em 41% enquanto pousado. **Todas as saídas numéricas da simulação 6-GDL mudam porque a física do modelo mudou** — não é uma mudança de contabilidade, é uma correção da equação de movimento em si; o ângulo de equilíbrio, a amplitude de qualquer transiente simulado durante o pouso, e qualquer `GM_T` inferido a partir de um ângulo simulado ou medido dependem diretamente dessa massa.

### Item 1 — confirmação antes de corrigir (§12.1)

Rodei `scripts/Overlay_SimVsExp.py` sem alterar nada e conferi: `Equilíbrio analítico (pousado): Roll=+2.99°, Pitch=-2.61°`. `src/predicao.py` prevê roll=2,1203°, pitch=1,8526°. Razão de massa `(m_usv+m_HUAUV)/m_usv = 34,37837/24,37837 = 1,41020`. `2,1203×1,41020=2,9900°` (bate com +2,99° impresso); `1,8526×1,41020=2,6125°` (bate com -2,61°, sinal à parte). Confirmado exatamente — prosseguido para a correção.

### Item 2 — correção do termo restaurador

`scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py`: nova função `massa_pousada(t)`, reaproveitando a mesma máquina de fases de `get_huauv_forces` (`LAND_START+LAND_DUR` até `spike_end+LIFTOFF_DUR`), retornando `m_HUAUV` enquanto o HUAUV está sobre o convés e `0` antes do contato. `get_restoring_forces` passou a receber `t` e usar `m_total = m_usv + massa_pousada(t)`. `implied_GM_T` e o `eq_roll`/`eq_pitch` impressos (`Overlay_SimVsExp.py`) corrigidos pela mesma razão — usavam `m_usv` sozinho nas próprias fórmulas fechadas, independentes da ODE.

**Confirmação pós-correção:** `Equilíbrio analítico (pousado): Roll=+2.12°, Pitch=-1.85°` — agora bate exatamente com `src/predicao.py` (critério de aceitação §12.4, primeiro item). `src/predicao.py` não foi tocado (fora do escopo, e já estava correto).

**Por que só a rigidez restauradora (`gv[3]`/`gv[4]`), não a matriz de massa `M`/`M_inv` inteira:** o escopo desta fase (`docs/ACHADOS_AUDITORIA.md` §12.1) só pede a correção do termo restaurador — a matriz de massa/inércia usada em `M_inv @ (...)` continua baseada só no USV, sem acoplamento inercial com o HUAUV pousado. Isso é uma simplificação deliberada, consistente com `src/predicao.py` (que também não modela acoplamento inercial, só a estática). Não expandido nesta fase.

### Item 3 — fig_6_5, fig_6_6, implied_GM_T

`fig_6_5_convergencia_gmt.py`: `R_PAD_Y` corrigido de `L/4` para `B/4` (braço transversal do roll); `implied_GM_T` local corrigido para `(M_USV+M_HUAUV)` no denominador. `fig_6_6_sensibilidade.py`: `Y_PAD` corrigido de `L/4` para `B/4`. **A massa em `fig_6_6` já estava correta** — o script chama `src/predicao.degrau_roll()`, que já soma `m_usv+m_HUAUV` internamente; não havia um segundo bug de massa ali, ao contrário do que uma leitura literal de `docs/ACHADOS_AUDITORIA.md` §12.2 sugeriria — conferido antes de "corrigir" algo que já estava certo.

### Item 4 — varredura completa (`docs/CONVENCOES.md`)

Tabela completa em `docs/CONVENCOES.md`. Achados centrais: (a) o bug de braço de alavanca (`L/4` no lugar de `B/4`) é exclusivo dos dois scripts de figura desta fase — nenhum dos 8 scripts de simulação erra o índice `r_pad[1]`(roll)/`r_pad[0]`(pitch); (b) o bug de massa no termo restaurador é sistêmico — estava presente nos 8 scripts de simulação antes desta fase, e continua presente nos 6 fora do escopo (`Analise_de_sensibilidade.py`, `Analise_Sensibilidade_2.0.py`, `Animation.py`, `Cenarios_Metodos_Tipos.py`, `Comparação_de_métodos.py`, `Simulação_completa.py`) — registrado, não corrigido, conforme instrução explícita desta fase.

### Item 5 — reconciliação `measure_step` vs. `detectar_degraus` (§12.3)

Detalhe completo em `docs/RASTREABILIDADE.md` seção 7. Resumo: a divergência (+0,52° vs. −1,78° para "o mesmo evento") não é um bug de código — as duas funções medem em **instantes-âncora diferentes** (66,8s, do roll, vs. 61,2s, que `detectar_degraus` acha buscando só no canal de pitch), e o pitch bruto nessa faixa não tem um degrau real: é uma deriva em V (desce de +7,15° em t=53s até ~+2,8° em t≈66s, sobe de novo até +5° em t=80s), não um evento discreto. `detectar_degraus` confunde a perna descendente dessa deriva com um "degrau sustentado". Não corrigido — fora do escopo desta fase (só o termo restaurador e os braços de alavanca de `fig_6_5`/`fig_6_6` podiam ser alterados). Implicação registrada: os valores de pitch pareados em `results/tabela_validacao.csv` podem ter o mesmo problema em outros eventos — não verificado individualmente.

### Item 6 — números que mudaram, `baseline/` (antigo) vs. `baseline_v2/` (novo)

`results/tabela_validacao.csv` e `results/RESULTADOS.md` (a predição estática central) **não mudam** — dependem só de `src/hydro.py`/`src/predicao.py`/`src/eventos.py`, intocados nesta fase. Só a simulação 6-GDL de `Overlay_SimVsExp.py`/`Validacao_2026.py` muda:

| Métrica (evento 00000180, t=66,8s) | `baseline/` (antigo) | `baseline_v2/` (novo) | Razão |
|---|---|---|---|
| Equilíbrio analítico Roll | +5,00° | +2,12° | Soma de dois efeitos: `GM_T` geométrico (fase anterior, nunca refletido em `baseline/`) + esta correção. Só esta correção, isolada (com `GM_T` geométrico já presente): +2,99°→+2,12°. |
| Equilíbrio analítico Pitch | −2,83° | −1,85° | idem (isolado: −2,61°→−1,85°) |
| Degrau de roll simulado (`FAST_WIN`) | +4,83° | +2,18° | Rigidez maior (GM_T geométrico + massa total) reduz a amplitude da resposta ao mesmo impulso de pouso |
| Erro de roll (vs. exp +3,21°) | 1,62° | 1,03° | Segue da mudança acima. **Não é "o modelo melhorou" em geral** — 00000180 t=66,8s é um dos dois eventos anômalos (§10); não comparável ao erro 0-9% dos 4 eventos centrais da predição estática |
| `GM_T` implícito p/ casar o exp | 1,83 m | 1,30 m | `implied_GM_T` agora divide por `(m_usv+m_HUAUV)`, não `m_usv` sozinho |
| Degrau de pitch simulado | −3,05° | −2,02° | Mesma causa do roll |
| `nfev` (avaliações do solver) | 8249 | 8582 | Efeito colateral esperado — rigidez agora descontínua no instante do contato, integrador adaptativo pede mais avaliações perto da transição. Não é um resultado, é desempenho numérico. |
| `Validacao_2026.py` stdout | — | — | Sem mudança visível em texto (não imprime equilíbrio/degrau); os 20 PDFs gerados mudam (trajetórias angulares durante o pouso), não comparados byte-a-byte (sem baseline de imagem) |
| `fig_6_5`/`fig_6_6` | braço `L/4`, `GM_T` implícito com `m_usv` sozinho | braço `B/4`, massa total | Corrigido — ver item 3 |

`baseline_v2/` criado com a mesma estrutura de `baseline/` (`environment.txt`, `overlay_simvsexp_stdout.txt`, `validacao_2026_stdout.txt`, `metrics_summary.csv`, mais `tabela_validacao.csv` e `RESULTADOS.md`, que não existiam quando `baseline/` foi congelado). `baseline/` **não foi apagado nem sobrescrito**.

## 2026-07-27 — Correção da metodologia degrau-vs-rampa: `gap=1,0` invalidado, refeito com `gap=4,0`/janelas simétricas

**Esta é uma correção de método de diagnóstico, não uma mudança de física ou de pipeline.** `docs/DEGRAU_OU_RAMPA.md` (commit `de710b5`, item 1 da fase anterior) usava `gap=1,0s` e pares de janela assimétricos `(4, 2,5)`, `(8, 5)`, `(16, 10)`. O usuário apontou o erro: com período natural de roll de 0,604s, a acomodação a 5% leva de 1,9s (`ζ=0,15`) a 5,8s (`ζ=0,05`); o par `(4, 2,5)` deixa só 1,5s de dado depois do evento — menos que o pior caso de acomodação. Isso faz `|delta|` crescer da janela estreita para a larga **mesmo em cima de um degrau verdadeiro** (a janela estreita mede o transiente, não o nível assentado), o que fez 17 dos 18 veredictos RAMPA da versão anterior dispararem só por causa dessa janela curta — não por deriva real. **Nenhuma das duas leituras oferecidas no relatório anterior era válida.**

### Metodologia nova

`gap=4,0s` (exclui só a subida abrupta) com janelas **simétricas** `W=3, 6, 12s` dos dois lados do evento. Classificação com precedência: `SNR=|delta(W=6)|/σ_canal<3,0` → INDISCRIMINAVEL (o teste não tem poder estatístico, não é lido como rampa); senão RAMPA se `|delta|` cresce >60% de `W=6` para `W=12` E as duas inclinações em `W=12` superam 0,1°/s com o mesmo sinal; senão DEGRAU se `|delta|` varia <25% entre `W=6`/`W=12` E ambas inclinações <0,1°/s; senão AMBIGUO. Eventos cujo log não comporta `W=12` simétrico são `SEM_JANELA_SUFICIENTE`, reportados com o `W` máximo disponível, nunca extrapolados.

### Resultado, 38 eventos (25 da tabela + os que a tabela não pareou)

**Nenhum evento é RAMPA** sob a metodologia corrigida — confirma que a categoria RAMPA anterior era artefato de janela. 2/38 DEGRAU, 11/38 AMBIGUO, 13/38 INDISCRIMINAVEL, 12/38 SEM_JANELA_SUFICIENTE. Dos 4 eventos de roll centrais (seção 5, ACHADOS): 2 DEGRAU (178@284,1, 181@207,4 — os mesmos citados como validação, erro 0% e −2%), 2 AMBIGUO (180@129,9, 180@180,4). Dos 3 eventos de pitch centrais: **todos os 3 são INDISCRIMINAVEL**, não RAMPA.

### `docs/PODER_DO_TESTE.md` — por que pitch é indiscriminável

Modelando o ruído ambiente com tempo de correlação `τ=1/f_pico` (picos FFT de `scripts/Validacao_2026.py`: roll 0,19Hz→τ=5,26s; pitch 0,13Hz→τ=7,69s), `SE(delta)=σ√(2τ/W)`. Em `W=12s`, `k=3` (mesmo limiar de SNR usado acima): menor degrau discriminável = 1,461° para roll (< previsto 2,12° — discriminável) e 2,612° para pitch (> previsto 1,85° — **não discriminável em nenhuma largura testada, mesmo em princípio**). Conclusão: pitch não é indiscriminável por azar destes eventos específicos — é indiscriminável por construção, dado o nível de ruído ambiente medido (`σ_pitch=0,769°`, 48% maior que roll), a correlação temporal mais longa (`τ_pitch=7,69s`) e a amplitude prevista menor (1,85° vs 2,12°).

### Teste de razão roll:pitch (`|pitch/roll|` vs. nominal 0,874)

Independente de janela. Nenhum dos pares de sinal "nominal" (opostos) reproduz 0,874 com proximidade (desvios de +1,5% a −93%). 4 dos 13 pares medidos têm sinais **iguais** (outro quadrante de pouso, ou delta de pitch de baixo SNR com sinal não confiável — 3 dos 4 têm parceiro pitch de SNR baixo/janela insuficiente). O par `181@207,4/200,6` (citado explicitamente pelo usuário, `t≈204`) é um desses — roll é DEGRAU sólido (SNR 3,8), mas o pitch parceiro tem janela incompleta (9,3s) e delta instável (queda de 65% entre `W=3` e `W=6`), então a razão medida não é lida como prova de outro quadrante de pouso.

### Escopo desta fase

Só `docs/DEGRAU_OU_RAMPA.md` (reescrito por completo) e `docs/PODER_DO_TESTE.md` (novo) foram alterados. `src/eventos.py`, `results/tabela_validacao.csv` e as figuras **não foram tocados**. Os dois scripts de apoio (`degrau_ou_rampa3.py`, `razao_test.py`) rodaram em scratchpad fora do repositório — não versionados nesta fase; ao formalizar a próxima fase (adicionar a classificação como coluna da tabela, pendente de aprovação explícita do usuário), essa lógica deve ser promovida a um módulo versionado com saída gravada em arquivo, não transcrita à mão.

## 2026-07-28 — `τ` do ruído ambiente medido por autocorrelação: veredito de pitch muda, fase parada no item 1

**Contexto.** Uma fase de sete itens foi solicitada (regenerar `results/tabela_validacao.csv` com a amplitude medida na janela correta, separar em `src/eventos.py` a janela de discriminação degrau-vs-rampa da janela de amplitude, corrigir o termo de massa nos 6 scripts pendentes, `docs/ERRATA.md`, reescrever a seção 1 do README, regenerar figuras/baseline_v4). O item 1 tinha prioridade e uma condição de parada explícita: se o `τ` usado em `docs/PODER_DO_TESTE.md` (`τ_pitch=7,69s`, derivado de `1/f_pico` de uma FFT no docstring de `scripts/Validacao_2026.py`) fosse recalculado empiricamente e o piso de discriminação do pitch caísse abaixo do degrau previsto (1,85°), a fase para no item 1 para reavaliação, sem prosseguir aos itens 2-7.

**Por que o `τ` antigo era inválido.** A FFT citada foi calculada "sobre a baseline pré-pouso" — a janela quiescente de `00000180.BIN`, que `docs/ACHADOS_AUDITORIA.md` seção 8 já registra ter apenas 8,7s, insuficiente para resolver um pico perto de 0,13 Hz (resolução espectral `1/8,7≈0,115 Hz` — o próprio pico fica a uma distância da origem menor que um bin).

**Medição nova (`docs/TAU_EMPIRICO.md`).** Autocorrelação direta (não espectral) em 105,8s de trechos sem evento de `00000183.BIN` (o log mais longo, 434s), cada trecho com 10s de folga em relação ao evento mais próximo. Dois estimadores: `τ_e` (atraso onde a autocorrelação cai a `1/e`) e `τ_int` (integral da autocorrelação até o primeiro cruzamento de zero). Resultado: `τ_e_roll` = 2,590s, `τ_e_pitch` = 2,934s; `τ_int_roll` = 2,042s, `τ_int_pitch` = 2,367s — **cerca de metade** do valor espectral antigo nos dois canais.

**Impacto em `docs/PODER_DO_TESTE.md` (revisão 2).** Com `σ` inalterado (0,520°/0,769°, seção 8 ACHADOS) e o `τ` novo, o piso de discriminação de pitch em `W=12s`, `k=3` cai de 2,612° (`τ` antigo, acima do previsto 1,85° — não discriminável) para 1,613° (`τ_e`) ou 1,449° (`τ_int`), **abaixo** do previsto — discriminável em princípio. O SNR teórico em `W=12s` sobe de 2,12 para 3,44-3,83. **O veredito muda com os dois estimadores**, então a condição de parada do item 1 foi acionada.

**O que não muda.** Em `W=6s` — a única janela válida para amplitude, dado que `W=12s` mistura deriva de yaw pós-evento (seção 8, ACHADOS: 17° em `DRIFT_WIN` contra 3° em `FAST_WIN`) — o piso de pitch continua acima do previsto (2,281° `τ_e`, 2,049° `τ_int`) — pitch continua não discriminável na janela que efetivamente mede amplitude. A classificação empírica por evento em `docs/DEGRAU_OU_RAMPA.md` (`SNR=|delta(W=6)|/σ`, os três eventos centrais de pitch em 0,8-1,0) também não muda — não dependia de `τ`, usa `σ` bruto, não `SE(delta)` propagado.

**Leitura**: a alegação anterior ("pitch indiscriminável por construção, em qualquer largura, mesmo em princípio") não se sustenta — a leitura correta é mais restrita: o degrau de pitch previsto teria sinal suficiente numa janela larga (12s), mas essa é a janela contaminada por deriva, não a de amplitude. Isso tem consequência potencial para a seção 1 do README (item 6 da fase, pendente) e para o desenho da classificação por evento (que usa `σ` bruto em vez de `SE(delta)` propagado por `τ` — um desenho mais permissivo poderia mudar a classificação dos dois canais, não só pitch). Ambos ficam para decisão do usuário.

**Escopo desta fase (parcial, parada no item 1).** Só `docs/TAU_EMPIRICO.md` (novo) e `docs/PODER_DO_TESTE.md` (revisão 2) foram alterados. `src/eventos.py`, `results/tabela_validacao.csv`, os 6 scripts pendentes, as figuras e o README **não foram tocados** — itens 2-7 aguardam decisão do usuário sobre a mudança de veredito do item 1.

## 2026-07-28 — Retomada dos itens 2-7: pitch deixa de validar, vira medida; janela de amplitude por canal; SE(delta) substitui sigma bruto

**Decisão do usuário sobre o item 1 anterior.** O `τ` medido está correto e muda o piso teórico de discriminação, mas não muda a conclusão prática: o sinal medido de pitch nos três eventos centrais é 0,68° em `W=6s` e 0,40° em `W=12s`, contra 1,85° previsto — pitch encolheu 77% ao sair da janela transiente (contra 12% do roll). Pitch deixa de validar o modelo e passa a ser lido como **medida** do offset longitudinal do pouso — o `x=L/4` usado até aqui era ele mesmo ajustado contra pitch medido em janela contaminada, sem proveniência independente.

### Item 0 — teste de assimetria de contaminação (`docs/JANELAS_POR_CANAL.md`)

A contaminação de `W=12s` por deriva (seção 8, ACHADOS) foi estabelecida para roll a partir de UM evento (translação lateral/abatimento). Testado se isso generaliza para pitch: correlação de Pearson entre `delta(W=12s)` e (excursão de yaw, velocidade GPS) na mesma janela, nos dois canais, `n=18` (roll) / `n=20` (pitch) eventos. **Nenhuma das oito correlações é significativa** (maior `|r|=0,32`, `p=0,165`). Seguindo a regra estabelecida (`docs/DECISOES.md`, 2026-07-27 — "se pitch não correlacionar, passa a usar W=12, roll continua em W=6"): pitch passa a `W=12s`, roll continua em `W=6s` — este último por causa da evidência de evento único já registrada, não por este teste (que não mostrou significância para nenhum dos dois canais nesta definição de janela). Registrado explicitamente para não implicar uma assimetria mais forte do que os dados sustentam.

### Item 1 — SNR revisado com `SE(delta)` (`docs/DEGRAU_OU_RAMPA.md` seção 7)

`SNR=|delta(W=6)|/σ` trocado por `SNR=|delta(W=6)|/SE(delta)`, `SE(delta)=σ√(2τ/W)` com `τ_e` (`docs/TAU_EMPIRICO.md`). Como `SE(delta)` só depende de `(canal,W)`, a troca equivale a um fator fixo por canal: **1,076× para roll, 1,011× para pitch** (o `τ` medido é menor que `W=6s`, então `SE(delta)<σ`, e o SNR novo é sistematicamente maior, não menor). Recalculado evento a evento nos 26 eventos classificáveis: **0/26 vereditos mudaram**. Quatro eventos ficam a ≤10% do limiar 3,0 (não três, como uma estimativa inicial sugeriu — verificado um a um: 183 roll 448,3 a 0,6%, 178 pitch 316,8 a 2,5%, 183 pitch 403,2 a 7,7%, 183 roll 702,6 a 9,6%), nenhum cruza o limiar.

### Item 2 — `src/eventos.py`: duas janelas explícitas, mais uma correção de viés de seleção

Reescrito com `medir_amplitude` (janela de amplitude, `W_AMPLITUDE={"roll":6.0,"pitch":12.0}`), `medir_discriminacao` (sempre `W=6/12`, os dois canais), `classificar_evento` (`SE(delta)`, seção acima) e `detectar_degraus` (assinatura agora exige `canal`).

**Erro cometido e corrigido nesta mesma sessão, antes de qualquer número ser reportado.** A primeira versão de `detectar_degraus` pontuava candidatos usando a PRÓPRIA janela de amplitude do canal (`gap=4s`, `W=6/12s`) — a mesma janela depois usada para reportar o delta. Isso é uma busca gulosa por `tc` que MAXIMIZA `|delta|` dentro de uma janela larga, o que tende a "cavar" o próprio ruído/oscilação pós-degrau para inflar a amplitude reportada, em vez de localizar o início real da transição — um viés de seleção clássico (otimizar e reportar com a mesma métrica). Descoberto ao regenerar `results/tabela_validacao.csv` e comparar contra `docs/DEGRAU_OU_RAMPA.md` (que já usava detecção e medição em janelas diferentes): a média dos quatro eventos centrais de roll saiu **2,087° ± 0,114°** (viés de seleção) em vez dos **1,865° ± 0,100°** já publicados — mudando a leitura de "superestimativa sistemática de 12%" para "~1,5%", sem nenhum dado novo, só por onde o detector escolhia medir. Corrigido: `detectar_degraus` agora **localiza** o candidato numa janela fixa e independente (`_delta_localizacao`, `gap=1s`/`pre=8s`/`post=5s` — os parâmetros originais deste detector, anteriores a `docs/JANELAS_POR_CANAL.md`) e só então **remede** o delta na janela de amplitude oficial do canal, via `medir_amplitude`. Confirmado após a correção: os quatro eventos centrais de roll voltam a 284,1/207,4/180,4/129,9s com delta 1,81/1,98/−1,94/1,73° — idêntico a `docs/DEGRAU_OU_RAMPA.md`. Lição: nunca usar a mesma janela para decidir "onde" e para medir "quanto" — mesmo quando as duas parecem a mesma escolha natural.

### Item 3 — `results/tabela_validacao.csv` regenerado

36 colunas, 22 eventos (antes: 19 colunas, 25 eventos — a queda em número de eventos é esperada: a janela de amplitude de pitch (`W=12s`) exige mais margem do log, e a correção de viés de seleção acima elimina candidatos espúrios). Novas colunas: `t_roll`/`t_pitch` (em vez de um único `t_boot` pareado — RASTREABILIDADE §7), `roll_incerteza_deg`/`pitch_incerteza_deg` (`SE(delta)`), `roll_snr`/`pitch_snr`, `roll_classificacao`/`pitch_classificacao` (DEGRAU/RAMPA/AMBIGUO/INDISCRIMINAVEL/SEM_JANELA_SUFICIENTE), `*_amp_w3/w6/w12_deg` e `*_dispersao_deg` (diagnóstico, não a amplitude oficial), `y_implicado_m`/`x_implicado_m` com incerteza propagada (`offset_implicado_incerteza`, derivada de 1ª ordem de `SE(delta)`) e razão ao nominal, `classificacao_offset` (renomeado de `classificacao`, CONFIRMA/ANOMALO/NAO_CLASSIFICADO, baseado só em roll agora). `scripts/fig_6_1/6_3/6_4.py` e `gerar_resultados_md.py` atualizados para os novos nomes de coluna; `fig_6_4_ensemble.py` passou a excluir explicitamente `roll_classificacao == "RAMPA"` da evidência (nenhum evento é RAMPA hoje, mas o filtro agora é estrutural, não incidental — critério de aceitação §13.5).

### Item 4 — termo de massa nos 6 scripts pendentes

`massa_pousada(t)` (ou equivalente) adicionada a `Analise_de_sensibilidade.py`, `Analise_Sensibilidade_2.0.py`, `Animation.py`, `Cenarios_Metodos_Tipos.py`, `Comparação_de_métodos.py`, `Simulação_completa.py` — mesmo padrão de `scripts/Overlay_SimVsExp.py` (2026-07-27). `Animation.py` precisou de assinatura nova (`get_restoring_forces(eta, t)`, antes só `(eta)`, sem acesso a `t`). `Analise_Sensibilidade_2.0.py` não tem `SPIKE_DURATION`/`LIFTOFF_DURATION` (empuxo de decolagem é um degrau, não uma rampa) — massa pousada cai a zero em `TAKEOFF_START` diretamente, não numa janela de liftoff separada, registrado no docstring da função. Equilíbrio analítico antes/depois (razão de massa `(m_usv+m_HUAUV)/m_usv=31,987/21,987=1,4548`, idêntica nos 6 porque a correção é a mesma fórmula):

| script | roll eq. antes→depois | pitch eq. antes→depois |
|---|---|---|
| Analise_de_sensibilidade.py, Animation.py, Comparação_de_métodos.py, Simulação_completa.py (`GM_T=0,65`,`GM_L=2,67`,lever 0,05/0,1) | +2,005°→+1,378° | +0,976°→+0,671° |
| Analise_Sensibilidade_2.0.py, Cenarios_Metodos_Tipos.py (`GM_T=0,603`,`GM_L=2,65`,lever 0,3/0,4) | ±13,078°→±8,948° | ±3,937°→±2,705° |

Todos os 6 rodados como smoke-test após a correção (sem erro; `Animation.py` verificado por probe parcial — a renderização de vídeo é lenta por natureza, não relacionada à correção). `GM_T`/`GM_L` continuam digitados nos 6 — sem `KG` validado para `m_usv=21,987 kg`, pendência inalterada (ACHADOS §13.4).

### Item 5 — `docs/ERRATA.md`

Fator composto de rigidez, configuração da dissertação: **5,143× para roll** (`GM_T`), **1,711× para pitch** (`GM_L`) — fatores DIFERENTES, porque `GM_T` estava muito mais errado que `GM_L` na dissertação (ACHADOS §4: erro de `I_wp` por ~3,5×, afeta os dois eixos de forma desigual). Aplicado ao pico transiente publicado por `scripts/Analise_Sensibilidade_2.0.py` **na versão anterior a esta fase** (`git show <commit>:...`, mesma assinatura de parâmetros "defesa" da dissertação): roll 12,389°→2,409° corrigido; pitch 3,937°→2,301° corrigido. Duas ressalvas registradas explicitamente: (a) sem o PDF da dissertação, a "confirmação contra a Figura 42" pedida em ACHADOS §13.3 continua pendente — usado o script congelado como melhor proxy disponível; (b) o fator estático aplicado a um pico dinâmico é uma aproximação (rigidez maior também muda a frequência natural, não só a amplitude de equilíbrio).

### Item 6 — README seção 1 reescrita

VALIDADO (hidrostática, período 4%, roll 1,865°±0,100° vs 2,12° previsto — superestimativa sistemática de 12,0%, equivalente a `GM_T` efetivo de 2,2345m contra 1,9655m geométricos, com a cota `s` como hipótese candidata não confirmada); MEDIDO não validado (offset `x`: 6,88-11,86cm conforme a janela, contra 31,90cm assumidos — `x=L/4` excluído a ~2,7σ da medida em `W=12s`); NÃO VALIDADO (amortecimento, Coriolis, acoplamento, efeito de solo, heave, surge, sway, yaw, e resposta estática de pitch). Toda alegação de erro "0% a 9%" removida da seção 1 e das seções 6-7 (que citavam os mesmos números como se ainda fossem a validação central) — substituída pela leitura acima, com nota explícita de que a comparação antiga usava a janela transiente já invalidada.

### Item 7 — figuras, `RESULTADOS.md`, `baseline_v4/`

`results/RESULTADOS.md` reescrito: seção de eventos centrais separa roll (VALIDADO, tabela com `SE(delta)` e classificação por evento) de pitch (MEDIDO, tabela com as duas larguras candidatas e `x_implicado` com incerteza, medido diretamente nos instantes historicamente citados — a correspondência automática por `t_pitch` mais próximo deixou de ser confiável para estes três eventos específicos, dado que a detecção de pitch agora usa margem de 16s e o SNR é baixo). Oito figuras regeneradas sem erro. `baseline_v4/` criado (`environment.txt`, `overlay_simvsexp_stdout.txt`, `validacao_2026_stdout.txt`, `metrics_summary.csv`, `tabela_validacao.csv`, `RESULTADOS.md`). Diferença de `stdout` de `Overlay_SimVsExp.py`/`metrics_summary.csv` contra `baseline_v2/`: só o instante de pouso detectado (66,8s→66,9s) e o degrau lido (+3,23°→+3,04°) — efeito da correção de viés de seleção do item 2 (`detect_event` chama o mesmo `detectar_degraus`), não de física nova. `Validacao_2026.py` stdout **byte-idêntico** a `baseline_v2/` (não depende de `eventos.py`). `baseline/`, `baseline_v1/`, `baseline_v2/` não foram apagados nem sobrescritos.

### Escopo desta fase

Todos os arquivos autorizados (`src/eventos.py`, `scripts/gerar_tabela_validacao.py`, os 6 scripts pendentes, `scripts/Overlay_SimVsExp.py` — só a assinatura de `detect_event`, `README.md`, `results/*`, `baseline_v4/`, `docs/JANELAS_POR_CANAL.md`, `docs/ERRATA.md`, `docs/DEGRAU_OU_RAMPA.md`) foram alterados. `src/hydro.py` e `src/predicao.py` não foram tocados. `data/raw/` não foi tocado. Nenhum push executado.

## 2026-07-28 — Correção ao item 6 anterior: geometria do pad é fixada, pitch não mede `x` — vira discrepância aberta

**Decisão do usuário.** A geometria do pad de pouso é fixada pela usuária (`x=L/4`, `y=B/4`) — não deve ser tratada como algo que o pitch medido re-infere. A leitura de `x_implicado` como "medida do offset" (entrada anterior, item 6) foi substituída: a discrepância entre `1,85°` previsto e `~0,40-0,68°` medido é entre **modelo e medida**, não entre duas hipóteses de posição de pouso. Só o item 6 do prompt anterior foi substituído — itens 0-5 e 7 permanecem como executados e commitados.

### README seção 1 — nova estrutura de três blocos

VALIDADO (hidrostática, período 4%, roll 1,86°±0,10° vs 2,12°, 12% sistemático, `GM_T` efetivo 2,2345m) inalterado. **"Medido, não validado" removido, substituído por "Discrepância aberta":** pitch previsto `1,85°` (`x=L/4` do flutuador, fixo) contra medido `0,40°±0,54°` (`W=12s`) ou `0,68°±0,76°` (`W=6s`) — `1,5σ` a `2,7σ` abaixo da predição conforme a janela. Três explicações listadas, nenhuma testável com os dados atuais: erro em `I_L`, amortecimento longitudinal não identificado, ou sinal no piso de ruído. Declarado explicitamente que a discrepância **não** é lida como medida de `x`.

### `docs/AMBIGUIDADE_GEOMETRICA.md` (novo)

"1/4 do comprimento" admite duas leituras não resolvidas pelo texto de ACHADOS: `1/4` do comprimento do flutuador (`L=1276,16mm` → `x=319,04mm` → pitch previsto `1,8528°`) ou `1/4` de uma cota de convés de `1000mm` (→ `x=250,00mm` → `1,4517°`) — diferença de **27,6% (~28%)**, confirmada por `src/predicao.py` com os dois valores de `x`. Todos os scripts hoje usam a leitura do flutuador. Registrado como pendente de medição — nenhum dado deste repositório resolve qual cota o pad realmente referencia.

### `docs/TRIM_ESTATICO.md` (novo)

Examina se `+5,11°` de trim estático de pitch é explicável pela caixa de hardware (`m_caixa=24,37838−21,987=2,39138kg`). Medido, para contexto, o pitch de baseline nos 6 logs: varia de `0,33°` a `6,92°` (média `≈3,6°`) — variação de ~20× entre sessões, ela mesma um indício de artefato de calibração por sessão, não de trim estrutural fixo. `AHRS_TRIM_Y=−1,96°`, idêntico nos 6 logs, pequeno e na direção errada para explicar `+5,11°`. Braço necessário para a caixa explicar `5,11°` via o mesmo balanço de torque estático usado em todo o repositório: `d = sin(5,11°) × m_usv × GM_L / m_caixa = 2,606m` — **mais de duas vezes o comprimento do flutuador (`L=1,27616m`) — fisicamente impossível.** Conclusão: offset de montagem/calibração do AHRS, não a caixa. Não afeta nenhum degrau (toda métrica é diferença entre janelas, um viés constante cancela). Verificado por busca em todo `scripts/*.py`/`src/*.py`: nenhum script usa atitude absoluta de pitch (só diferenças de janela ou `eta=zeros(12)` no início da simulação).

### Escopo desta correção

Só `README.md` (seção 1), `docs/AMBIGUIDADE_GEOMETRICA.md` (novo) e `docs/TRIM_ESTATICO.md` (novo) foram alterados. Nada de `src/`, `scripts/*.py`, `results/*`, `baseline_v4/` foi tocado — os itens 0-5 e 7 da fase anterior continuam válidos como estavam. Nenhum push executado.

## 2026-07-28 — Configuração única em todos os 8 scripts; bug de efeito solo corrigido; transiente de downwash reavaliado

**Decisão da usuária.** A dissertação e o artigo do ICAR são documentos fechados, não serão corrigidos — `docs/ERRATA.md` renomeado para `docs/DIVERGENCIA_DISSERTACAO.md` e reenquadrado como registro de divergência, não pendência de correção. Toda a validação passa a usar uma única configuração: `m_usv=24,37837kg`, `KG=0,1328`, pad `[L/4,B/4,-0,2]`, `m_HUAUV=10,0kg` — o bloqueio de `KG` que impedia migrar os 6 scripts pendentes deixa de existir porque a configuração antiga (`21,987kg`) não é mais usada por nenhum script.

### Item 1 — `docs/DIVERGENCIA_DISSERTACAO.md`

Renomeado de `docs/ERRATA.md`, aritmética mantida integralmente. Nova seção 0: a diferença de massa sozinha (`m_usv` dissertação `21,987kg` vs. este repositório `24,37837kg`, `2,39138kg`, ~11%) já tornaria os números não comparáveis, antes mesmo do erro geométrico de `GM_T`/`GM_L` já quantificado (fatores 5,143×/1,711×, seção 2 do documento, mantidos como diagnóstico histórico com `m_usv=21,987kg` isolado, não mais como um alvo a perseguir).

### Item 2 — configuração única nos 8 scripts de simulação

`Analise_de_sensibilidade.py`, `Analise_Sensibilidade_2.0.py`, `Animation.py`, `Cenarios_Metodos_Tipos.py`, `Comparação_de_métodos.py`, `Simulação_completa.py` migrados para `m_usv=24,37837kg`/`KG=0,1328`/`I_xx,I_yy,I_zz=3,95093/2,24630/5,86435` via `hidro.hidrostatica()` (mesmo padrão de `Overlay_SimVsExp.py`/`Validacao_2026.py`), pad `[L/4,B/4,-0,2]` (antes, `[0,1,0,05,-0,2]` arbitrário em 4 deles, `[-0,4,0,3,-0,2]` em `Analise_Sensibilidade_2.0.py`). `src/README.md` reescrito — o bloqueio de `KG` documentado ali (2026-07-27) não existe mais.

Equilíbrio analítico antes→depois, os 6 scripts convergem todos para o mesmo valor (roll `2,120°`, pitch `1,853°`, batendo exatamente com `src/predicao.py` — confirma a migração):

| script(s) | roll antes→depois | pitch antes→depois |
|---|---|---|
| Analise_de_sensibilidade, Animation, Comparação_de_métodos, Simulação_completa | `1,378°→2,120°` | `0,671°→1,853°` |
| Analise_Sensibilidade_2.0 | `8,948°→2,120°` | `2,705°→1,853°` |
| Cenarios_Metodos_Tipos (Diagonal_Ant) | `7,447°→2,120°` | `2,157°→1,853°` |

**Bug encontrado e corrigido nesta mesma fase, antes de reportar o item 3.** Rodando o cenário `Diagonal_Ant` pós-migração, o pico do transiente de decolagem saiu com `RuntimeWarning: overflow encountered in scalar power` e um valor não confiável. Achado: `Cenarios_Metodos_Tipos.py` e `Comparação_de_métodos.py` computavam `k_ge = 1 + (k_ge_max-1)/(1+(z_relative/(c_ge*R_rotor)))**2` sem impedir `z_relative<0` — o denominador `(1+ratio)²` zera em `ratio=-1`, uma singularidade genuína. `scripts/Validacao_2026.py` já tinha a correção certa (`z_relative = max(z_huauv-z_deck, 0.0)`, comentário "Limitar para evitar valores negativos"); os outros 3 scripts com a mesma fórmula (`Analise_de_sensibilidade.py`, `Animation.py`, `Simulação_completa.py`) já tinham um guarda equivalente (`if z_rel<=0: return k_ge_max`) que evita a singularidade por outro caminho — não precisaram de correção. Corrigidos os 2 vulneráveis, mesmo padrão de `Validacao_2026.py`.

### Item 3 (prioridade) — `docs/TRANSIENTE_DOWNWASH.md`

A premissa de picos de 14°/7° na decolagem vinha do bug acima — rodando a versão pré-fase (massa antiga, bug presente), o cenário `Diagonal_Ant` reproduz `10,75°`/`5,58°` com o mesmo aviso de overflow, confirmando que o número não era confiável. **Corrigido (configuração única, bug sanado): pico previsto `3,869°` roll / `4,019°` pitch** (`DOP853`, `rtol=atol=1e-9`, sem avisos).

Comparado ao campo (pico em `[-5,+15]s` de cada evento de `results/tabela_validacao.csv`, nível de base removido, excluindo os 2 eventos de manuseio do barco em `00000183.BIN`): mediana observada `2,850°` roll / `3,215°` pitch, máximo `6,010°`/`6,565°`. **O modelo corrigido superestima a mediana em 1,36× (roll) / 1,25× (pitch)** — moderado, mesma ordem de grandeza do viés de 12% já registrado para o degrau estático — e fica **abaixo** do máximo individual observado (0,64×/0,61×). A premissa original (14°/7°) seria incompatível por 4,9×/2,2× (mediana). Piso ambiente pico-a-pico: `1,805°` roll, `3,130°` pitch — quase igual à mediana observada de pitch, reforçando `docs/PODER_DO_TESTE.md` (pitch perto do piso de ruído mesmo numa janela de 20s).

### Itens 4-5 — `results/cenarios.csv`, `docs/CENARIOS_SEGURANCA.md`, figura de fechamento

Perguntado à usuária o limite de segurança (não estabelecido em nenhum lugar do repositório) — decisão: derivar um limite físico da geometria, marcado explicitamente como estimativa de engenharia não validada. Usado o **ângulo de emersão** (ângulo em que um flutuador perde todo o empuxo): `arcsin(calado/(dim/2))` — `12,42°` roll (`dim=s=0,601m`), `5,81°` pitch (`dim=L`).

`scripts/Cenarios_Metodos_Tipos.py` estendido para gravar `results/cenarios.csv` (5 cenários x 2 fases, `pico`/`equilíbrio` de roll/pitch, `DOP853`). Nenhum dos 10 pares excede o limite; pior caso roll `Diagonal_Ant/decolagem` (31% do limite), pior caso pitch `Longitudinal_Fwd/decolagem` (69%). `scripts/fig_6_9_cenarios_seguranca.py` (novo): pico por cenário (fase decolagem) x limite x pontos experimentais (mesma medida do item 3) sobrepostos — a figura de fechamento do artigo.

### Item 6 — README/RESULTADOS.md

Seção 1 e seção 7 (Limitações) atualizadas: "só 2 dos 8 scripts usam a hidrostática derivada" removido, substituído pelo achado do bug de efeito solo + resultado do item 3. Contagens de `results/tabela_validacao.csv` corrigidas (25→22 eventos, 19→36 colunas, stale desde a fase anterior). `scripts/gerar_resultados_md.py` ganha a seção "Cinco cenários x limite de segurança" (lida de `results/cenarios.csv`, nenhum número digitado) e a entrada da `fig_6_9`.

### Item 7 — `baseline_v5/`

`overlay_simvsexp_stdout.txt`, `validacao_2026_stdout.txt`, `metrics_summary.csv` e `tabela_validacao.csv` são **byte-idênticos** a `baseline_v4/` — esta fase não tocou `src/eventos.py` nem `scripts/gerar_tabela_validacao.py`. `RESULTADOS.md` ganha só a seção de cenários e a entrada de figura; resto idêntico. Novo: `cenarios.csv`. `baseline/`, `baseline_v1/`, `baseline_v2/`, `baseline_v3/`, `baseline_v4/` não foram apagados nem sobrescritos.

### Escopo desta fase

`docs/DIVERGENCIA_DISSERTACAO.md` (renomeado), os 6 scripts pendentes + `scripts/Cenarios_Metodos_Tipos.py` estendido, `scripts/gerar_resultados_md.py`, `src/README.md`, `README.md`, `results/*`, `baseline_v5/`, `docs/TRANSIENTE_DOWNWASH.md` (novo), `docs/CENARIOS_SEGURANCA.md` (novo), `scripts/fig_6_9_cenarios_seguranca.py` (novo). `src/hydro.py`, `src/predicao.py`, `data/raw/` não tocados. Nenhum push executado.
