"""scripts/fig_6_8_retrato_fase.py — Figura 6.8: retrato de fase roll x taxa de roll.
Evento principal (00000180.BIN, t=66.8s), simulado (p = d(roll)/dt do modelo)
contra experimental (taxa de roll numérica do ATT)."""
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
DATA_RAW = os.path.join(REPO_ROOT, "data", "raw")
sys.path.insert(0, SCRIPT_DIR)
import Overlay_SimVsExp as ov


def main():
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
    state_sim = sol.sol(t_sim)
    roll_sim = np.rad2deg(state_sim[3, :])
    p_sim = np.rad2deg(state_sim[9, :])  # nu[3] = p (taxa de roll)

    log = DFReader.DFReader_binary(os.path.join(DATA_RAW, "00000180.BIN"))
    att = []
    while True:
        m = log.recv_msg()
        if m is None:
            break
        if m.get_type() == "ATT":
            att.append([m.TimeUS / 1e6, m.Roll])
    att = np.array(att)
    te = 66.8
    t_exp = att[:, 0]
    bias = att[(t_exp >= te - 9) & (t_exp < te - 1), 1].mean()
    mask = (t_exp >= te - 5) & (t_exp <= te + 15)
    t_e, roll_e = t_exp[mask], att[mask, 1] - bias
    p_e = np.gradient(roll_e, t_e)  # taxa numérica [graus/s]

    fw_mask = (t_sim >= ov.LAND_START + ov.FAST_WIN[0]) & (t_sim <= ov.LAND_START + ov.FAST_WIN[1])

    fig, ax = plt.subplots(figsize=(8, 7))
    ax.plot(roll_e, p_e, color="#d62728", lw=0.7, alpha=0.6, label="experimental")
    ax.plot(roll_sim, p_sim, color="#2166ac", lw=1.6, label="simulado")
    ax.plot(roll_sim[fw_mask], p_sim[fw_mask], color="green", lw=3, alpha=0.6,
           label="simulado, janela rápida (FAST_WIN)")
    ax.plot(0, 0, "k+", markersize=14, mew=2, label="origem (repouso pré-pouso)")
    ax.set_xlabel("roll [°]")
    ax.set_ylabel("taxa de roll [°/s]")
    ax.set_title("Figura 6.8 — Retrato de fase, evento 00000180.BIN t=66.8s", fontweight="bold")
    ax.legend(fontsize=8)
    ax.grid(True, ls=":", alpha=0.5)
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_8_retrato_fase.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
