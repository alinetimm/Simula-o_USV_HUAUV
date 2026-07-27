"""scripts/fig_6_7_residuo_temporal.py — Figura 6.7: resíduo (exp - sim).
Evento principal (00000180.BIN, t=66.8s), piso de ruído ambiente sombreado
(docs/ACHADOS_AUDITORIA.md seção 8: sigma_roll=0.520°, sigma_pitch=0.769°,
janela quiescente de 8.7s antes do evento)."""
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.ndimage import uniform_filter1d
from pymavlink import DFReader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
RESULTS_DIR = os.path.join(REPO_ROOT, "results")
DATA_RAW = os.path.join(REPO_ROOT, "data", "raw")
sys.path.insert(0, SCRIPT_DIR)
import Overlay_SimVsExp as ov

SIGMA_ROLL = 0.520
SIGMA_PITCH = 0.769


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
    roll_sim = np.rad2deg(sol.sol(t_sim)[3, :])
    pitch_sim = np.rad2deg(sol.sol(t_sim)[4, :])

    log = DFReader.DFReader_binary(os.path.join(DATA_RAW, "00000180.BIN"))
    att = []
    while True:
        m = log.recv_msg()
        if m is None:
            break
        if m.get_type() == "ATT":
            att.append([m.TimeUS / 1e6, m.Roll, m.Pitch])
    att = np.array(att)
    te = 66.8
    t_exp = att[:, 0]
    shift = lambda x: (x - te) + ov.LAND_START
    bias_roll = att[(t_exp >= te - 9) & (t_exp < te - 1), 1].mean()
    bias_pitch = att[(t_exp >= te - 9) & (t_exp < te - 1), 2].mean()
    roll_exp = np.interp(t_sim, shift(t_exp), att[:, 1] - bias_roll)
    pitch_exp = np.interp(t_sim, shift(t_exp), att[:, 2] - bias_pitch)

    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for ax, exp, sim, sigma, nome in zip(axes, [roll_exp, pitch_exp], [roll_sim, pitch_sim],
                                         [SIGMA_ROLL, SIGMA_PITCH], ["Roll", "Pitch"]):
        resid = exp - sim
        ax.axhspan(-sigma, sigma, color="gray", alpha=0.25,
                  label=f"piso de ruído ambiente (±1σ = ±{sigma:.3f}°)")
        ax.plot(t_sim, resid, color="#6a3d9a", lw=1)
        ax.axhline(0, color="k", lw=0.5, alpha=0.5)
        ax.set_ylabel(f"resíduo {nome} [°]  (exp − sim)")
        ax.legend(fontsize=8, loc="upper right")
        ax.grid(True, ls=":", alpha=0.5)
    axes[-1].set_xlabel("tempo de simulação [s]")
    fig.suptitle("Figura 6.7 — Resíduo temporal, evento 00000180.BIN t=66.8s", fontweight="bold")
    plt.tight_layout()
    out = os.path.join(RESULTS_DIR, "fig_6_7_residuo_temporal.pdf")
    plt.savefig(out, dpi=200)
    plt.close()
    print(f"  -> {out}")


if __name__ == "__main__":
    main()
