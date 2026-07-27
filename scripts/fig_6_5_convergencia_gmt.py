"""scripts/fig_6_5_convergencia_gmt.py — Figura 6.5: convergência do GM_T.
Cinco estimadores independentes de GM_T, com incerteza onde aplicável, e a
faixa de sensibilidade geométrica (docs/ACHADOS_AUDITORIA.md seção 3, s=580mm
vs 601mm) sombreada."""
import os
import sys

import numpy as np
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from hydro import hidrostatica

M_USV, M_HUAUV, RHO = 24.37838, 10.0, 1025.0
B = 1.000
R_PAD_Y = B / 4  # braço transversal do roll = B/4 (era L/4 — bug, docs/ACHADOS_AUDITORIA.md §12.2)


def implied_GM_T(dphi_deg):
    # massa total com o HUAUV pousado (era M_USV sozinho — mesmo bug de §12.1)
    return (M_HUAUV * R_PAD_Y) / ((M_USV + M_HUAUV) * np.sin(np.radians(dphi_deg)))


def main():
    hid_nom = hidrostatica(m=M_USV, rho=RHO, L=1.27616, s=0.601, d=0.220, KG=0.1328)
    hid_sens = hidrostatica(m=M_USV, rho=RHO, L=1.27616, s=0.580, d=0.220, KG=0.1328)
    GM_geo = hid_nom["GM_T"]
    GM_geo_lo, GM_geo_hi = min(hid_sens["GM_T"], GM_geo), max(hid_sens["GM_T"], GM_geo)

    # implícitos do evento principal (00000180, t=66.8s) — degrau ± desvio padrão
    # (baseline/overlay_simvsexp_stdout.txt: exp=+3.21+-0.71, deriva tardia=+3.94)
    GM_fast = implied_GM_T(3.21)
    GM_fast_err = abs(implied_GM_T(3.21 - 0.71) - implied_GM_T(3.21 + 0.71)) / 2
    GM_drift = implied_GM_T(3.94)
    GM_drift_err = GM_fast_err  # mesma ordem de incerteza, sem sigma próprio medido

    GM_dissertacao = 0.603
    GM_ajustado_ensaio = 1.177  # valor usado em Overlay_SimVsExp.py antes desta fase

    estimadores = [
        ("Geométrico\n(desenho, esta fase)", GM_geo, GM_geo_hi - GM_geo, "*", "#2ca02c"),
        ("Implícito\n(degrau rápido, 00000180)", GM_fast, GM_fast_err, "o", "#2166ac"),
        ("Implícito\n(deriva lenta, 00000180)", GM_drift, GM_drift_err, "o", "#2166ac"),
        ("Ajustado ao ensaio\n(usado até esta fase)", GM_ajustado_ensaio, 0, "x", "#ff7f0e"),
        ("Dissertação\n(I_wp subestimado)", GM_dissertacao, 0, "x", "#d62728"),
    ]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.axhspan(GM_geo_lo, GM_geo_hi, color="#2ca02c", alpha=0.12,
              label=f"faixa de sensibilidade geométrica (s=580-601mm): "
                    f"{GM_geo_lo:.3f}-{GM_geo_hi:.3f} m")
    for i, (nome, val, err, marker, cor) in enumerate(estimadores):
        ax.errorbar(i, val, yerr=err if err else None, fmt=marker, color=cor,
                   markersize=12, capsize=5, markeredgecolor="k", markeredgewidth=0.6)
        ax.annotate(f"{val:.3f} m", (i, val), textcoords="offset points",
                   xytext=(12, 0), fontsize=9)
    ax.set_xticks(range(len(estimadores)))
    ax.set_xticklabels([e[0] for e in estimadores], fontsize=8.5)
    ax.set_ylabel("GM_T [m]")
    ax.set_title("Figura 6.5 — Convergência do GM_T entre cinco estimadores independentes",
                fontweight="bold")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(True, ls=":", alpha=0.5, axis="y")
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_5_convergencia_gmt.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
