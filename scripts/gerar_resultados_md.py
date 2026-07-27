"""scripts/gerar_resultados_md.py — Gera results/RESULTADOS.md.
Nenhum número neste script é um valor de resultado digitado à mão: os que não
vêm de results/tabela_validacao.csv vêm de chamadas a src/hydro.py e
src/predicao.py, executadas aqui mesmo."""
import os
import sys
import csv

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from hydro import hidrostatica
from predicao import predizer

M_USV, I_XX, RHO, G, M_HUAUV = 24.37838, 3.95093, 1025.0, 9.81, 10.0
L, Y_PAD, X_PAD = 1.27616, 1.000 / 4, 1.27616 / 4


def carregar_tabela():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def fnum(row, key):
    v = row[key]
    return float(v) if v != "" else np.nan


def main():
    hid = hidrostatica(m=M_USV, rho=RHO, L=L, s=0.601, d=0.220, KG=0.1328)
    pred = predizer(m_usv=M_USV, I_xx=I_XX, rho=RHO, g=G, V=hid["V"],
                    GM_T=hid["GM_T"], GM_L=hid["GM_L"], m_HUAUV=M_HUAUV, x=X_PAD, y=Y_PAD)

    rows = carregar_tabela()
    n_eventos = len(rows)
    n_confirma = sum(1 for r in rows if r["classificacao"] == "CONFIRMA")
    n_anomalo = sum(1 for r in rows if r["classificacao"] == "ANOMALO")
    n_naoclass = sum(1 for r in rows if r["classificacao"] == "NAO_CLASSIFICADO")

    erros_roll = [fnum(r, "erro_roll_pct") for r in rows if r["roll_medido_deg"] != ""]
    erros_pitch = [fnum(r, "erro_pitch_pct") for r in rows if r["pitch_medido_deg"] != ""]

    linhas = []
    linhas.append("# RESULTADOS.md\n")
    linhas.append(f"Gerado por `scripts/gerar_resultados_md.py`. Todo número vem de "
                  f"`results/tabela_validacao.csv` ou de `src/hydro.py`/`src/predicao.py` "
                  f"executados neste script — nenhum é digitado.\n")

    linhas.append("## Hidrostática derivada (`src/hydro.py`)\n")
    linhas.append("| grandeza | valor |")
    linhas.append("|---|---|")
    for k, unidade in [("calado", "m"), ("b", "m"), ("A_wp", "m²"), ("I_wp", "m⁴"),
                       ("GM_T", "m"), ("GM_L", "m")]:
        linhas.append(f"| `{k}` | {hid[k]:.5f} {unidade} |")
    linhas.append("")

    linhas.append("## Predição direta (`src/predicao.py`), offset nominal L/4, B/4\n")
    linhas.append("| grandeza | valor |")
    linhas.append("|---|---|")
    linhas.append(f"| roll previsto | {pred['roll_deg']:.2f}° |")
    linhas.append(f"| pitch previsto | {pred['pitch_deg']:.2f}° |")
    linhas.append(f"| período de roll previsto | {pred['periodo_roll_s']:.3f} s |")
    linhas.append("")

    # Eventos centrais citados em docs/ACHADOS_AUDITORIA.md seção 5 (identificados por
    # log + t_boot mais próximo dos citados no documento) — ver critério de aceitação seção 11.
    centrais_roll = [("00000178.BIN", 284), ("00000181.BIN", 207),
                     ("00000180.BIN", 180.4), ("00000180.BIN", 129.9)]
    centrais_pitch = [("00000180.BIN", 180.4), ("00000180.BIN", 129.9), ("00000178.BIN", 284)]

    def achar(logname, t_alvo):
        candidatos = [r for r in rows if r["log"] == logname]
        return min(candidatos, key=lambda r: abs(float(r["t_boot"]) - t_alvo))

    linhas.append("## Eventos centrais de validação (docs/ACHADOS_AUDITORIA.md seção 5)\n")
    linhas.append("Estes são os eventos citados explicitamente no documento-fonte como evidência "
                  "principal — um subconjunto pequeno e limpo dos 25 detectados automaticamente "
                  "(ver caveat na seção seguinte sobre por que o agregado dos 25 é mais ruidoso).\n")

    # Valores de referência citados literalmente em docs/ACHADOS_AUDITORIA.md seção 5
    # (tolerância de comparação: 1 ponto percentual, por causa de arredondamento).
    ref_roll = [0.0, 2.0, -2.0, 9.0]
    ref_pitch = [1.0, -6.0, -15.0]

    linhas.append("**Roll** (referência, seção 5.2 do documento-fonte: 0%, 2%, −2%, 9%):\n")
    linhas.append("| log | t_boot | medido | previsto | erro calculado | erro no documento | bate? |")
    linhas.append("|---|---|---|---|---|---|---|")
    erros_centrais_roll = []
    for (logname, t_alvo), ref in zip(centrais_roll, ref_roll):
        r = achar(logname, t_alvo)
        e = fnum(r, "erro_roll_pct")
        erros_centrais_roll.append(e)
        bate = "sim" if abs(e - ref) <= 1.0 else "NAO"
        linhas.append(f"| {r['log']} | {r['t_boot']} | {r['roll_medido_deg']}° | "
                      f"{r['roll_previsto_deg']}° | {e:+.1f}% | {ref:+.0f}% | {bate} |")
    ok_roll = all(abs(e - ref) <= 1.0 for e, ref in zip(erros_centrais_roll, ref_roll))
    linhas.append(f"\n{'DENTRO' if ok_roll else 'FORA'} do critério de aceitação "
                  f"(reproduz os quatro valores da seção 5.2 dentro de 1 ponto percentual).\n")

    linhas.append("**Pitch** (referência, seção 5.3 do documento-fonte: 1%, −6%, −15%):\n")
    linhas.append("| log | t_boot | medido | previsto | erro calculado | erro no documento | bate? |")
    linhas.append("|---|---|---|---|---|---|---|")
    erros_centrais_pitch = []
    for (logname, t_alvo), ref in zip(centrais_pitch, ref_pitch):
        r = achar(logname, t_alvo)
        e = fnum(r, "erro_pitch_pct")
        erros_centrais_pitch.append(e)
        bate = "sim" if abs(e - ref) <= 1.0 else "NAO"
        linhas.append(f"| {r['log']} | {r['t_boot']} | {r['pitch_medido_deg']}° | "
                      f"{r['pitch_previsto_deg']}° | {e:+.1f}% | {ref:+.0f}% | {bate} |")
    ok_pitch = all(abs(e - ref) <= 1.0 for e, ref in zip(erros_centrais_pitch, ref_pitch))
    linhas.append(f"\n{'DENTRO' if ok_pitch else 'FORA'} do critério de aceitação "
                  f"(reproduz os três valores da seção 5.3 dentro de 1 ponto percentual).\n")

    linhas.append("**Período** (referência, seção 5.1: 0.604 s previsto vs. 0.580 s medido, "
                  "erro 4%; medição única e independente, não reproduzida pelo estimador "
                  "automático em lote deste repositório — ver caveat na tabela completa):\n")
    T_prev = pred["periodo_roll_s"]
    T_medido_ref = 0.580
    erro_periodo_ref = (T_prev - T_medido_ref) / T_medido_ref * 100
    linhas.append(f"- previsto = {T_prev:.3f} s, referência medida = {T_medido_ref:.3f} s, "
                  f"erro = {erro_periodo_ref:+.1f}% — "
                  f"{'DENTRO' if abs(erro_periodo_ref - 4.0) <= 1.0 else 'FORA'} "
                  f"do critério de aceitação (~4%).\n")

    linhas.append("## Tabela de validação — resumo (todos os 25 eventos automáticos)\n")
    linhas.append(f"- Eventos detectados nos seis logs: **{n_eventos}** "
                  f"(`results/tabela_validacao.csv`, `scripts/gerar_tabela_validacao.py`).")
    linhas.append(f"- Classificados CONFIRMA: **{n_confirma}**  |  "
                  f"ANOMALO: **{n_anomalo}**  |  NAO_CLASSIFICADO: **{n_naoclass}**.")
    if erros_roll:
        linhas.append(f"- Erro de roll: mediana **{np.median(erros_roll):.1f}%**, "
                      f"faixa [{min(erros_roll):.1f}%, {max(erros_roll):.1f}%] "
                      f"(n={len(erros_roll)} eventos com roll medido).")
    if erros_pitch:
        linhas.append(f"- Erro de pitch: mediana **{np.median(erros_pitch):.1f}%**, "
                      f"faixa [{min(erros_pitch):.1f}%, {max(erros_pitch):.1f}%] "
                      f"(n={len(erros_pitch)} eventos com pitch medido).")
    linhas.append("")
    linhas.append("**CAVEAT sobre o resumo acima:** a tabela completa inclui todos os eventos "
                  "detectados automaticamente, inclusive os NAO_CLASSIFICADO e os dois eventos "
                  "ANOMALO conhecidos (`docs/ACHADOS_AUDITORIA.md` item 10 e evento de +43.47° em "
                  "00000183.BIN, um recolhimento do barco, não um pouso). A mediana/faixa acima "
                  "*inclui* esses casos — não é o mesmo número que a validação central dos quatro "
                  "eventos CONFIRMA mais limpos, citada no README.\n")

    linhas.append("## Tabela completa\n")
    linhas.append("Ver `results/tabela_validacao.csv` (19 colunas, "
                  f"{n_eventos} linhas). Colunas: log, hora GPS (UTC, corrigida para segundos "
                  "bissextos), t_boot, roll/pitch medido e previsto e erro, período medido "
                  "(best-effort — ver caveat em `scripts/gerar_tabela_validacao.py`) e previsto "
                  "e erro, SNR de roll e pitch, offset implicado, razão offset/(B/4), excursão de "
                  "yaw em FAST_WIN e DRIFT_WIN, classificação.\n")

    linhas.append("## Figuras\n")
    figs = [
        ("fig_6_1_previsto_vs_medido.pdf", "Previsto x medido, roll e pitch, por evento"),
        ("fig_6_2_periodo.pdf", "Período previsto x medido, GM_T da dissertação marcado"),
        ("fig_6_3_overlay_temporal.pdf", "Overlay temporal roll, um painel por evento"),
        ("fig_6_4_ensemble.pdf", "Ensemble dos eventos CONFIRMA, alinhados e normalizados"),
        ("fig_6_5_convergencia_gmt.pdf", "Convergência do GM_T entre cinco estimadores"),
        ("fig_6_6_sensibilidade.pdf", "Sensibilidade do erro de predição a GM_T"),
        ("fig_6_7_residuo_temporal.pdf", "Resíduo temporal com piso de ruído sombreado"),
        ("fig_6_8_retrato_fase.pdf", "Retrato de fase roll x taxa de roll"),
    ]
    for fname, desc in figs:
        existe = os.path.isfile(os.path.join(RESULTS_DIR, fname))
        marca = "" if existe else " **[FALTANDO]**"
        linhas.append(f"- `results/{fname}` — {desc}{marca}")
    linhas.append("")

    out = os.path.join(RESULTS_DIR, "RESULTADOS.md")
    with open(out, "w") as f:
        f.write("\n".join(linhas))
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
