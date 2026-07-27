"""scripts/fig_6_6_sensibilidade.py — Figura 6.6: erro de predição vs. GM_T.
Varre GM_T de 0.4 a 2.5 m, calcula o erro de predição de roll contra o evento
principal (00000180, degrau exp = +3.21°), marca os cinco pontos de
referência da Figura 6.5."""
import os
import sys

import numpy as np
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from predicao import degrau_roll

M_USV, M_HUAUV = 24.37838, 10.0
B = 1.000
Y_PAD = B / 4  # braço transversal do roll = B/4 (era L/4 — bug, docs/ACHADOS_AUDITORIA.md §12.2)
EXP_ROLL = 3.21  # baseline/overlay_simvsexp_stdout.txt
# Nota: a massa já é tratada corretamente aqui — degrau_roll() (src/predicao.py)
# soma m_usv+m_HUAUV internamente; não havia um segundo bug de massa neste
# script especificamente, ao contrário do que uma leitura literal de
# docs/ACHADOS_AUDITORIA.md §12.2 poderia sugerir (conferido antes de "corrigir"
# algo que já estava certo).


def main():
    gmt_varrido = np.linspace(0.4, 2.5, 300)
    previsto = np.array([degrau_roll(M_USV, M_HUAUV, Y_PAD, g) for g in gmt_varrido])
    erro = previsto - EXP_ROLL

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(gmt_varrido, erro, color="#2166ac", lw=2)
    ax.axhline(0, color="k", lw=0.8, alpha=0.5)

    refs = [("Dissertação\n0.603 m", 0.603, "#d62728"),
            ("Ajustado ao\nensaio, 1.177 m", 1.177, "#ff7f0e"),
            ("Geométrico\n1.966 m", 1.9655, "#2ca02c")]
    for nome, gmt, cor in refs:
        e = degrau_roll(M_USV, M_HUAUV, Y_PAD, gmt) - EXP_ROLL
        ax.plot(gmt, e, "o", color=cor, markersize=10, markeredgecolor="k", zorder=5)
        ax.annotate(f"{nome}\nerro={e:+.2f}°", (gmt, e), textcoords="offset points",
                   xytext=(10, 10), fontsize=8, color=cor)

    ax.set_xlabel("GM_T varrido [m]")
    ax.set_ylabel("erro de predição de roll [°]  (previsto − medido, evento 00000180 t=66.8s)")
    ax.set_title("Figura 6.6 — Sensibilidade do erro de predição a GM_T", fontweight="bold")
    ax.grid(True, ls=":", alpha=0.5)
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_6_sensibilidade.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
