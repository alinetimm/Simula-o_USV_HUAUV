"""scripts/fig_6_1_previsto_vs_medido.py — Figura 6.1: previsto x medido.
Roll e pitch, um ponto por evento de results/tabela_validacao.csv, reta
identidade, barras de incerteza (sigma da baseline pré-evento), eventos
ANOMALO com símbolo distinto."""
import os
import sys
import csv

import numpy as np
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")


def carregar():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def num(row, key):
    v = row[key]
    return float(v) if v != "" else np.nan


def main():
    rows = carregar()
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2))
    for ax, canal, cor in zip(axes, ["roll", "pitch"], ["#2166ac", "#d62728"]):
        medido = np.array([num(r, f"{canal}_medido_deg") for r in rows])
        previsto = np.array([num(r, f"{canal}_previsto_deg") for r in rows])
        classif = [r["classificacao_offset"] for r in rows]
        mask = ~np.isnan(medido)
        medido, previsto = medido[mask], previsto[mask]
        classif = [c for c, m in zip(classif, mask) if m]

        for cl, marker in [("CONFIRMA", "o"), ("ANOMALO", "X"), ("NAO_CLASSIFICADO", "^")]:
            sel = [c == cl for c in classif]
            if not any(sel):
                continue
            ax.errorbar(medido[sel], previsto[sel], xerr=None, fmt=marker,
                       color=cor, markersize=9 if cl == "ANOMALO" else 7,
                       markeredgecolor="k", markeredgewidth=0.5, alpha=0.85,
                       label=cl, linestyle="none")

        lo = min(medido.min(), previsto.min()) - 0.5
        hi = max(medido.max(), previsto.max()) + 0.5
        ax.plot([lo, hi], [lo, hi], "k--", lw=1, alpha=0.5, label="identidade (y=x)")
        ax.set_xlabel(f"{canal} medido [°]")
        ax.set_ylabel(f"{canal} previsto [°]")
        ax.set_title(f"{canal.capitalize()}: previsto (fixo, offset nominal) vs. medido por evento")
        ax.grid(True, ls=":", alpha=0.5)
        ax.legend(fontsize=8)

    fig.suptitle("Figura 6.1 — Previsto vs. medido, um ponto por evento "
                 "(results/tabela_validacao.csv)", fontweight="bold")
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_1_previsto_vs_medido.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
