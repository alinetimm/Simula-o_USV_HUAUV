"""scripts/fig_6_3_overlay_temporal.py — Figura 6.3: overlay temporal roll.
Um painel por evento (results/tabela_validacao.csv), simulado (uma única
integração, GM_T geométrico) contra experimental alinhado, FAST_WIN sombreada,
nível de baseline marcado."""
import os
import sys
import csv

import numpy as np
import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
DATA_RAW = os.path.join(REPO_ROOT, "data", "raw")
sys.path.insert(0, SCRIPT_DIR)
import Overlay_SimVsExp as ov  # reaproveita usv_dynamics/GM_T/R_PAD, não duplica a física

from scipy.integrate import solve_ivp


def carregar_tabela():
    with open(os.path.join(RESULTS_DIR, "tabela_validacao.csv")) as f:
        return list(csv.DictReader(f))


def ler_roll(logname):
    log = DFReader.DFReader_binary(os.path.join(DATA_RAW, logname))
    att = []
    while True:
        m = log.recv_msg()
        if m is None:
            break
        if m.get_type() == "ATT":
            att.append([m.TimeUS / 1e6, m.Roll])
    return np.array(att)


def main():
    rows = [r for r in carregar_tabela() if r["roll_medido_deg"] != ""]

    MRB = np.diag([ov.m_usv] * 3 + [ov.I_xx_cad, ov.I_yy_cad, ov.I_zz_cad])
    MA = np.zeros((6, 6))
    MA[0, 0] = 0.05 * ov.m_usv; MA[1, 1] = 0.8 * ov.m_usv; MA[2, 2] = 0.8 * ov.m_usv
    MA[3, 3] = 0.1 * ov.I_xx_cad; MA[4, 4] = 0.1 * ov.I_yy_cad; MA[5, 5] = 0.1 * ov.I_zz_cad
    Z_qdot = -0.1 * ov.L * ov.m_usv; MA[2, 4] = Z_qdot; MA[4, 2] = Z_qdot
    Mtot = MRB + MA; M_inv = np.linalg.inv(Mtot)
    D_coeffs = [24.6, 172.2, 1500, 800, 300, 500, 200, 400, 0.716, -0.05 * ov.m_usv * ov.L**2]
    params = ov.base_params.copy(); params["r_pad"] = ov.R_PAD

    sol = solve_ivp(ov.usv_dynamics, [0, ov.T_END], np.zeros(12), method="DOP853",
                    dense_output=True, args=(M_inv, Mtot, D_coeffs, params),
                    rtol=1e-6, atol=1e-6, max_step=0.05)
    t_sim = np.linspace(0, ov.T_END, int(ov.T_END * 100))
    roll_sim = np.rad2deg(sol.sol(t_sim)[3, :])

    n = len(rows)
    ncols = 5
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4 * ncols, 3 * nrows), sharey=False)
    axes = np.array(axes).reshape(-1)

    logs_cache = {}
    for i, r in enumerate(rows):
        ax = axes[i]
        logname, te = r["log"], float(r["t_roll"])
        if logname not in logs_cache:
            logs_cache[logname] = ler_roll(logname)
        att = logs_cache[logname]
        t_exp, roll_exp = att[:, 0], att[:, 1]
        bias = roll_exp[(t_exp >= te - 9) & (t_exp < te - 1)].mean()

        shift = lambda x: (x - te) + ov.LAND_START
        mask = (t_exp >= te - 10) & (t_exp <= te + 15)
        ax.plot(shift(t_exp[mask]), roll_exp[mask] - bias, color="#d62728", lw=0.5,
                alpha=0.4, label="exp (bruto)")
        if mask.sum() > 25:
            ax.plot(shift(t_exp[mask]), uniform_filter1d(roll_exp[mask], 25) - bias,
                    color="#d62728", lw=1.3, label="exp (média)")
        ax.plot(t_sim, roll_sim, color="#2166ac", lw=1.5, label="sim")
        fw = (ov.LAND_START + ov.FAST_WIN[0], ov.LAND_START + ov.FAST_WIN[1])
        ax.axvspan(*fw, color="green", alpha=0.1)
        ax.axhline(0, color="k", lw=0.3, alpha=0.4)
        ax.set_xlim(ov.LAND_START - 5, ov.LAND_START + 12)
        ax.set_title(f"{logname[:8]} t={te:.0f}s ({r['roll_classificacao']})", fontsize=8)
        ax.grid(True, ls=":", alpha=0.4)
        if i == 0:
            ax.legend(fontsize=6)
    for j in range(n, len(axes)):
        axes[j].axis("off")

    fig.suptitle("Figura 6.3 — Overlay temporal de roll, simulado x experimental, "
                 "um painel por evento", fontweight="bold")
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_3_overlay_temporal.pdf")
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
