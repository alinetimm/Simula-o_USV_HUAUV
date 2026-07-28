"""scripts/fig_6_9_cenarios_seguranca.py — Figura 6.9 (fechamento): os cinco
cenários previstos (results/cenarios.csv, fase de decolagem — a mais crítica,
docs/TRANSIENTE_DOWNWASH.md) contra o limite de segurança físico (ângulo de
emersão do flutuador, estimativa de engenharia — docs/CENARIOS_SEGURANCA.md),
com os picos experimentais (docs/TRANSIENTE_DOWNWASH.md) sobrepostos.
"""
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

WIN = (-5.0, 15.0)
BASE_WIN = (-9.0, -1.0)
# Eventos de manuseio do barco (recolhimento, não pouso — docs/ACHADOS_AUDITORIA.md
# seção 7, docs/TRANSIENTE_DOWNWASH.md seção 2), excluídos dos pontos experimentais
# por não serem transiente aerodinâmico.
EXCLUIR = {("00000183.BIN", "roll"), ("00000183.BIN", "pitch")}
EXCLUIR_PROXIMO_S = 15.0  # exclui qualquer evento a <15s de um t de manuseio conhecido
T_MANUSEIO = [731.1, 724.3]


def carregar_tabela():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def ler_log(logname, cache={}):
    if logname not in cache:
        log = DFReader.DFReader_binary(os.path.join(DATA_RAW, logname))
        att = []
        while True:
            m = log.recv_msg()
            if m is None:
                break
            if m.get_type() == "ATT":
                att.append([m.TimeUS / 1e6, m.Roll, m.Pitch])
        cache[logname] = np.array(att)
    return cache[logname]


def pico_baseline_removido(t, sig, te):
    mb = (t >= te + BASE_WIN[0]) & (t < te + BASE_WIN[1])
    if mb.sum() < 5:
        return np.nan
    baseline = np.median(sig[mb])
    mw = (t >= te + WIN[0]) & (t <= te + WIN[1])
    if mw.sum() < 5:
        return np.nan
    return float(np.abs(sig[mw] - baseline).max())


def picos_experimentais():
    rows = carregar_tabela()
    picos_roll, picos_pitch = [], []
    for r in rows:
        att = ler_log(r["log"])
        t, roll, pitch = att[:, 0], att[:, 1], att[:, 2]
        for canal, sig, tcol, lst in [("roll", roll, "t_roll", picos_roll),
                                       ("pitch", pitch, "t_pitch", picos_pitch)]:
            tc = r[tcol]
            if tc == "":
                continue
            te = float(tc)
            if any(abs(te - tm) < EXCLUIR_PROXIMO_S for tm in T_MANUSEIO):
                continue
            pico = pico_baseline_removido(t, sig, te)
            if not np.isnan(pico):
                lst.append(pico)
    return np.array(picos_roll), np.array(picos_pitch)


def main():
    with open(os.path.join(RESULTS_DIR, "cenarios.csv")) as f:
        cenarios = list(csv.DictReader(f))
    decolagem = [r for r in cenarios if r["fase"] == "decolagem"]
    nomes = [r["cenario"] for r in decolagem]
    pico_roll_sim = np.array([float(r["pico_roll_deg"]) for r in decolagem])
    pico_pitch_sim = np.array([float(r["pico_pitch_deg"]) for r in decolagem])
    lim_roll = float(decolagem[0]["limite_seguranca_roll_deg"])
    lim_pitch = float(decolagem[0]["limite_seguranca_pitch_deg"])

    picos_roll_exp, picos_pitch_exp = picos_experimentais()

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    x = np.arange(len(nomes))

    for ax, pico_sim, picos_exp, lim, canal in [
        (axes[0], pico_roll_sim, picos_roll_exp, lim_roll, "roll"),
        (axes[1], pico_pitch_sim, picos_pitch_exp, lim_pitch, "pitch"),
    ]:
        cores = ["#2166ac" if p < lim else "#d62728" for p in pico_sim]
        ax.bar(x, pico_sim, color=cores, alpha=0.85, width=0.55,
               label="previsto (decolagem, DOP853)")
        ax.axhline(lim, color="k", ls="--", lw=1.5,
                  label=f"limite de segurança (ângulo de emersão, estimativa)\n{lim:.2f}°")
        if len(picos_exp):
            jitter = (np.random.RandomState(0).rand(len(picos_exp)) - 0.5) * 0.5
            ax.scatter(len(nomes) - 0.5 + jitter, picos_exp, color="darkorange",
                      edgecolor="k", linewidth=0.4, s=35, zorder=5, alpha=0.85,
                      label=f"campo, pico [-5,+15]s (n={len(picos_exp)})")
        ax.set_xticks(list(x) + [len(nomes) - 0.5])
        ax.set_xticklabels(nomes + ["Campo\n(medido)"], rotation=30, ha="right", fontsize=8)
        ax.set_ylabel(f"pico de {canal} [°]")
        ax.set_title(f"{canal.capitalize()}: cenários previstos x limite de segurança x campo",
                    fontsize=10, fontweight="bold")
        ax.grid(True, ls=":", alpha=0.4, axis="y")
        ax.legend(fontsize=7, loc="upper left")

    fig.suptitle("Figura 6.9 — Cinco cenários de pouso/decolagem, limite de segurança físico "
                "e pontos experimentais (docs/TRANSIENTE_DOWNWASH.md, docs/CENARIOS_SEGURANCA.md)",
                fontweight="bold", fontsize=11)
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_9_cenarios_seguranca.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
