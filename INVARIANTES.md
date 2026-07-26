# Invariantes deste repositório

## data/raw/ é imutável

Os seis `.BIN` em `data/raw/` nunca são editados, renomeados, recomprimidos ou "limpos". Se um
log precisa de tratamento (filtragem, recorte, conversão), o resultado vai para
`data/processed/`, gerado por um script versionado em `scripts/` ou `src/`, nunca sobrescrevendo
o raw. Qualquer script que abrir um arquivo em `data/raw/` deve abri-lo em modo leitura.

## Nenhuma métrica é escrita a mão em documento

Todo número que aparece em `README.md` ou em `docs/*.md` tem que vir de uma saída de script
(stdout capturado, ou um arquivo que o script gravou), com o caminho dessa saída citado ao lado
do número. Se o script não grava a métrica em arquivo, isso é dito explicitamente — não se
transcreve um valor do console para uma tabela markdown e se passa a tratar a tabela como fonte.

**Violação conhecida e registrada:** `baseline/metrics_summary.csv` foi transcrito à mão a partir
de `baseline/overlay_simvsexp_stdout.txt` numa sessão anterior, antes deste invariante existir.
Não editar esse arquivo para "corrigir" retroativamente sem ver `docs/DECISOES.md` primeiro — a
correção correta é gerar esse CSV por script (ex.: `scripts/Overlay_SimVsExp.py` passando a
escrever as métricas que já calcula), não editar o CSV à mão de novo.

## Mudar parâmetro do modelo exige re-rodar a validação inteira e comparar com baseline/

Qualquer alteração em `GM_T`, `D_coeffs`, massa adicionada, `DIST_AMPLITUDES`, ou qualquer
constante física em `scripts/*.py` exige, antes do commit:
1. Rodar `scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py` do zero.
2. Comparar a saída número a número com `baseline/`.
3. Se algum número mudou, isso é esperado (o parâmetro mudou) — mas o commit tem que dizer
   explicitamente quais números mudaram e por quê, e atualizar `baseline/` deliberadamente (nunca
   silenciosamente).
Nunca commitar uma mudança de parâmetro sem essa comparação. Ver `docs/REPRO_LOG.md` para o
procedimento de reprodução.

## O conjunto de identificação e o de validação nunca se cruzam

Nenhum arquivo em `data/raw/` pode ser usado simultaneamente para ajustar/calibrar um parâmetro
ou constante do modelo E para validar a saída desse mesmo modelo. Antes de adicionar qualquer
calibração nova (estatística, FFT, `least_squares`, ajuste manual por inspeção), verificar se o
arquivo-fonte da calibração é usado em algum ponto de validação — se for, a calibração não pode
ser adicionada sem separar os dois usos (janelas de tempo diferentes não contam como conjuntos
separados).

**Violação conhecida e registrada:** `DIST_AMPLITUDES` (`scripts/Overlay_SimVsExp.py:100`,
`scripts/Validacao_2026.py:92`) foi calibrado a partir da baseline pré-pouso (t < 69 s) de
`data/raw/00000180.BIN`, o mesmo arquivo cuja janela pós-pouso valida o degrau de roll. Ver
`README.md` seção 5 e `docs/AUDITORIA_ENTRADA.md`. Não introduzir uma segunda instância do mesmo
problema achando que a primeira já "abriu precedente".

## Qualquer mudança que altere saída numérica precisa de justificativa registrada

Se um commit muda qualquer número que os scripts imprimem ou gravam — não só parâmetros do
modelo, mas também janelas de medição (`FAST_WIN`, `BASELINE_WIN`, `DRIFT_WIN`), o critério de
`detect_event`, ou a lógica de `measure_step` — a mensagem do commit registra o quê mudou
numericamente e por quê, e uma entrada é adicionada a `docs/DECISOES.md` com data. Isso vale
mesmo para mudanças "só de refatoração": se o número não é bit-idêntico depois, não é refatoração,
e precisa de justificativa como qualquer outra mudança numérica.
