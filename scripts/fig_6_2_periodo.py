"""scripts/fig_6_2_periodo.py — Figura 6.2: período previsto x medido.
Marca a incompatibilidade com o GM_T=0.603 da dissertação (docs/ACHADOS_AUDITORIA.md
seção 5.1: com GM_T=0.603 o período previsto seria 1.091 s, contra 0.580 s medido,
erro de 88%)."""
import os
import sys
import csv

import numpy as np
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from hydro import hidrostatica
from predicao import periodo_roll

M_USV, I_XX, RHO, G = 24.37838, 3.95093, 1025.0, 9.81


def carregar():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def main():
    rows = carregar()
    per_medido = np.array([float(r["periodo_medido_s"]) if r["periodo_medido_s"] else np.nan for r in rows])
    per_previsto = float(rows[0]["periodo_previsto_s"])  # constante, mesma predição p/ todos

    hid = hidrostatica(m=M_USV, rho=RHO, L=1.27616, s=0.601, d=0.220, KG=0.1328)
    T_geometria = periodo_roll(I_XX, RHO, G, hid["V"], hid["GM_T"])
    T_dissertacao = periodo_roll(I_XX, RHO, G, hid["V"], GM_T=0.603)

    fig, ax = plt.subplots(figsize=(8, 6))
    idx = np.arange(len(per_medido))
    valid = ~np.isnan(per_medido)
    ax.scatter(idx[valid], per_medido[valid], color="#2166ac", zorder=3,
              label="período medido por evento (best-effort, ver caveat)")
    ax.axhline(T_geometria, color="#2ca02c", lw=2,
              label=f"previsto (GM_T geométrico = {hid['GM_T']:.3f} m) = {T_geometria:.3f} s")
    ax.axhline(T_dissertacao, color="#d62728", lw=2, ls="--",
              label=f"previsto com GM_T da dissertação (0.603 m) = {T_dissertacao:.3f} s "
                    f"— incompatível")
    ax.axhline(0.580, color="k", lw=1, ls=":",
              label="referência: 0,580 s (medição única, seção 5.1 de ACHADOS_AUDITORIA.md)")
    ax.set_xlabel("índice do evento (results/tabela_validacao.csv)")
    ax.set_ylabel("período de roll [s]")
    ax.set_title("Figura 6.2 — Período previsto vs. medido\n"
                "CAVEAT: período medido por evento é ruidoso (sem decaimento livre limpo, "
                "seção 8 de ACHADOS_AUDITORIA.md)", fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, ls=":", alpha=0.5)
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_2_periodo.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
