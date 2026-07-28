"""scripts/fig_6_4_ensemble.py — Figura 6.4: ensemble dos eventos de roll.
Eventos alinhados no contato (t=0) e normalizados pelo próprio degrau
(pré-evento -> 0, pós-evento -> 1), com média e envoltória (min-max) através
dos eventos com classificação CONFIRMA."""
import os
import sys
import csv

import numpy as np
import matplotlib.pyplot as plt
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
DATA_RAW = os.path.join(REPO_ROOT, "data", "raw")

T_REL = np.linspace(-10, 15, 500)


def carregar_tabela():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def ler_roll(logname, cache={}):
    if logname not in cache:
        log = DFReader.DFReader_binary(os.path.join(DATA_RAW, logname))
        att = []
        while True:
            m = log.recv_msg()
            if m is None:
                break
            if m.get_type() == "ATT":
                att.append([m.TimeUS / 1e6, m.Roll])
        cache[logname] = np.array(att)
    return cache[logname]


def main():
    rows = [r for r in carregar_tabela()
            if r["roll_medido_deg"] != "" and r["classificacao_offset"] == "CONFIRMA"
            and r["roll_classificacao"] != "RAMPA"]

    curvas = []
    for r in rows:
        logname, te = r["log"], float(r["t_roll"])
        degrau = float(r["roll_medido_deg"])
        att = ler_roll(logname)
        t_exp, roll_exp = att[:, 0], att[:, 1]
        bias = roll_exp[(t_exp >= te - 9) & (t_exp < te - 1)].mean()
        t_rel = t_exp - te
        norm = (roll_exp - bias) / degrau  # -> ~0 antes, ~1 depois (mesmo sinal do degrau)
        curva = np.interp(T_REL, t_rel, norm, left=np.nan, right=np.nan)
        curvas.append(curva)

    curvas = np.array(curvas)
    media = np.nanmean(curvas, axis=0)
    p10 = np.nanpercentile(curvas, 10, axis=0)
    p90 = np.nanpercentile(curvas, 90, axis=0)

    fig, ax = plt.subplots(figsize=(9, 5.5))
    for c in curvas:
        ax.plot(T_REL, c, color="#2166ac", lw=0.6, alpha=0.35)
    ax.fill_between(T_REL, p10, p90, color="#2166ac", alpha=0.2, label="envoltória (p10-p90)")
    ax.plot(T_REL, media, color="#08306b", lw=2.2, label="média")
    ax.axhline(1.0, color="g", ls=":", lw=1, alpha=0.6, label="degrau completo (normalizado)")
    ax.axhline(0.0, color="k", lw=0.5, alpha=0.4)
    ax.axvline(0, color="gray", ls="--", lw=0.8, alpha=0.6, label="contato (t=0)")
    ax.set_xlabel("tempo relativo ao evento [s]")
    ax.set_ylabel("roll normalizado pelo degrau [adimensional]")
    ax.set_title(f"Figura 6.4 — Ensemble de {len(rows)} eventos CONFIRMA "
                f"(results/tabela_validacao.csv)", fontweight="bold", fontsize=11)
    ax.legend(fontsize=8)
    ax.grid(True, ls=":", alpha=0.5)
    ax.set_xlim(-10, 15)
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_4_ensemble.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}  ({len(rows)} eventos)")


if __name__ == "__main__":
    main()
