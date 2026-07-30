# REPRO_LOG.md — Log de Reprodução

Commit auditado: `12e6d5aa9b91a4be611181ea5282d03918e5a409` (2026-06-24 14:37:44 -0300, branch `master`, remoto `origin/master`). Data da execução: 2026-07-26.

## Ambiente

Não havia `requirements.txt`, `setup.py` nem `pyproject.toml` no repositório. As dependências foram inferidas do docstring de `Overlay_SimVsExp.py` (`DEPS: pip install pymavlink numpy matplotlib scipy`).

Ambiente reconstruído do zero (não reaproveitando `venv/` nem `env/`, que já vinham commitados no repositório — ver observação em `AUDITORIA_ENTRADA.md`/nota abaixo):

```
python3 -m venv /tmp/venv_repro          # /usr/bin/python3 = 3.10.12
/tmp/venv_repro/bin/pip install pymavlink numpy matplotlib scipy pandas
```

Versões resolvidas (rede disponível, PyPI acessível):

| Pacote | Versão |
|---|---|
| numpy | 2.2.6 |
| scipy | 1.15.3 |
| matplotlib | 3.10.9 |
| pymavlink | 2.4.49 |
| pandas | 2.3.3 |

**Observação sobre `venv/` e `env/` commitados no repositório**: os dois diretórios de ambiente virtual estão rastreados pelo git (17.605 arquivos juntos, ~poucos GB), construídos originalmente para Python 3.12 em `/usr/bin/python3.12` (que não existe nesta máquina — só há Python 3.10). Os `pyvenv.cfg` desses ambientes referenciam caminhos de máquinas antigas (`/home/aline/Experimento_Hydrone/Simula-o_USV_HUAUV/env` e `/home/aline/logs_whiteboat/Simula-o_USV_HUAUV/venv`), evidência de que o projeto já foi renomeado/movido pelo menos duas vezes antes de virar `Validacao_USV/`. Não deletei nem movi esses diretórios (fora do escopo desta fase); apenas não os usei, pois um venv commitado com caminhos absolutos de outra máquina não é reproduzível de forma confiável.

## Execução 1 — `Overlay_SimVsExp.py`

```
cd Validacao_USV && /tmp/venv_repro/bin/python Overlay_SimVsExp.py
```

**Resultado: sucesso, exit code 0, sem exceções.**

Saída completa (stdout):

```
Rodando simulação Diagonal Anterior...
  Status: The solver successfully reached the end of the integration interval. | nfev=8249
  Equilíbrio analítico (pousado): Roll=+5.00°, Pitch=-2.83°

Carregando dados experimentais...

── RELATÓRIO DE VALIDAÇÃO (degrau de pouso) ──────────────
  Pouso (boot): 66.8 s  [auto (Δroll_det=+3.23°)]
  Bias removido: Roll=-5.58°  Pitch=+3.57°

  ROLL
    degrau rápido  exp = +3.21° ± 0.71  (janela (2.0, 7.0) s, n=250)
    degrau rápido  sim = +4.83°   ->  erro = 1.62°
    GM_T implícito p/ casar o exp = 1.83 m  (modelo usa 1.177 m)
    [!] DERIVA pós-pouso = +38.3 m°/s (nível tardio +3.94°). Fase pousada NÃO é platô — provável artefato de barco não restrito; deriva ignorada na métrica.

  PITCH
    degrau rápido  exp = +0.52° ± 0.57  (ruído baseline σ=0.66)
    degrau rápido  sim = -3.05°
    status: INCONCLUSIVO (resposta < K·σ ruído)
──────────────────────────────────────────────────────────

Gerando overlay...
  -> DiagAnt_Angular_SimVsExp.pdf

Concluído.
```

Sem stderr. Efeito colateral: sobrescreveu o arquivo já rastreado `DiagAnt_Angular_SimVsExp.pdf` (o conteúdo numérico é idêntico ao anterior — PDF muda só por metadados/timestamp de geração, já que a simulação é determinística com seed fixo).

## Execução 2 — `Validacao_2026.py`

```
cd Validacao_USV && /tmp/venv_repro/bin/python Validacao_2026.py
```

**Resultado: sucesso, exit code 0. Tempo total: ~21 s.**

Rodou 5 cenários (`Nominal`, `Longitudinal_Fwd`, `Transversal_Stbd`, `Diagonal_Ant`, `Diagonal_Post`) × 3 solvers (`RK23`, `RK45`, `DOP853`) = 15 integrações, todas OK, gerando 20 PDFs (`{cenario}_{LinearPos,AngularPos}_{Landing,Takeoff}.pdf`).

**Aviso não-fatal (stderr), repetido ~12x:**
```
findfont: Font family 'arial' not found.
findfont: Font family ['arial'] not found. Falling back to DejaVu Sans.
```
Causa: `plt.rcParams.update({'font.family': 'arial'})` (linha 254) — fonte Arial não instalada no Linux; matplotlib cai para DejaVu Sans automaticamente. Não interrompe a execução nem invalida a saída numérica; afeta só a fonte usada nos PDFs gerados. Não corrigido (fora do escopo de "não alterar lógica de cálculo"; é só uma preferência estética sem consequência funcional).

**Efeito colateral**: os 20 PDFs gerados não estavam previamente rastreados no git (`git status` os mostra como `??` depois da execução) — ou seja, a saída padrão deste script normalmente não é versionada no repositório.

## Conclusão da reprodução

Nenhuma falha real encontrada. Ambos os scripts rodam de ponta a ponta em um venv limpo, sem patches, com as dependências declaradas no docstring. O único ponto de atrito é a ausência de um arquivo de dependências formal (`requirements.txt`) — não há como fixar as versões exatas de numpy/scipy/matplotlib usadas quando os resultados atuais foram gerados originalmente; as versões acima são as mais recentes disponíveis em 2026-07-26, não necessariamente as mesmas usadas quando os PDFs/relatórios anteriores foram produzidos.
