"""
PARTE E — Acoplamento de massa adicionada (o termo causal que faltava)
=======================================================================
Diagnóstico da Parte D (identificabilidade): a inadequação estrutural residual
não era restauração nem impacto — era a AUSÊNCIA do acoplamento de massa
adicionada 6-DOF. Aqui ele é implementado.

Mecanismo: na água, a matriz de massa ganha termos FORA DA DIAGONAL que acoplam
heave a pitch (Z_q) e heave a roll (K_p,z). Quando a travessia injeta um grande
impulso vertical (empuxo + arrasto na entrada/saída d'água), M(z)^{-1} converte
parte dele em aceleração de pitch/roll — i.e., o transiente de atitude NASCE do
impulso de heave, sem nenhum torque de impacto ad-hoc. A massa adicionada é
interpolada por fração submersa (≈0 no ar, plena na água).

Correções herdadas do diagnóstico:
  - removido o torque de impacto inventado (A_impact);
  - restauração na forma SUBMERSA correta: M = -rho_w g V_sub · BG · sin(ang),
    com BG (braço empuxo-peso) identificável — não mais o "GM" metacêntrico;
  - massa adicionada agora física e na matriz de massa (não um termo solto).

DEPS: pip install pymavlink numpy scipy matplotlib
Requer parte_A_sync_transicao.py e parte_B_modelo_transmeio.py na pasta.
"""

import os
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

from parte_B_modelo_transmeio import (
    v_sub, frac_sub, empuxo, peso, arrasto_z, massa_adic_z, thrust_cmd,
)
from parte_A_sync_transicao import read_bin, detect_transicao
from parte_D_reparametrizado import PARAMS_HYDRONE, _exp_att

# ── coeficientes do canal rotacional/acoplado ─────────────────────
# Massa adicionada plena (água); interpolada por frac_sub(z).
MA = {
    'Zw':  4.0,     # heave  [kg]      ~0,5·rho_w·V
    'Kp':  0.05,    # roll   [kg·m²]
    'Mq':  0.06,    # pitch  [kg·m²]
    'Zq':  0.40,    # ACOPLAMENTO heave-pitch [kg·m]   <- mecanismo
    'Kpz': 0.30,    # ACOPLAMENTO heave-roll  [kg·m]   <- mecanismo
}
ROT = {
    'BG':        0.03,    # braço empuxo-peso submerso [m] (restauração)
    'Drot_ar':   0.05,    # arrasto rotacional ar  [N·m·s/rad]
    'Drot_agua': 0.49,    # arrasto rotacional água (identificado na Parte D)
    'kp_att':    0.6, 'kd_att': 0.25,
}


def M_acoplada(z, p):
    """Matriz de massa 3x3 para [w, p_roll, q_pitch], com massa adicionada
    interpolada por submersão e ACOPLAMENTO fora da diagonal heave<->roll/pitch."""
    f = frac_sub(z, p)
    m = p['m']; Ixx = p['Ixx']; Iyy = p['Iyy']
    M = np.array([
        [m + MA['Zw']*f,  MA['Kpz']*f,      MA['Zq']*f     ],
        [MA['Kpz']*f,     Ixx + MA['Kp']*f, 0.0            ],
        [MA['Zq']*f,      0.0,              Iyy + MA['Mq']*f],
    ])
    return M


def _restaura(z, ang, p):
    """Restauração submersa correta: binário empuxo-peso -rho_w g V_sub BG sin(ang)."""
    return -p['rho_w'] * p['g'] * v_sub(z, p) * ROT['BG'] * np.sin(ang)


def _drot(z, p):
    f = frac_sub(z, p)
    return (1 - f) * ROT['Drot_ar'] + f * ROT['Drot_agua']


def dyn(t, s, p, alvo):
    """s = [z, w, phi, p_roll, theta, q_pitch]. Sistema acoplado:
    M(z) [w_dot, p_dot, q_dot]^T = [F_heave, M_roll, M_pitch]^T."""
    z, w, phi, pr, th, q = s
    # forças generalizadas
    T = thrust_cmd(t, z, w, p, alvo)
    F_heave = T - peso(p) + empuxo(z, p) + arrasto_z(z, w, p)
    drot = _drot(z, p)
    M_roll  = -ROT['kp_att']*phi - ROT['kd_att']*pr + _restaura(z, phi, p) - drot*pr
    M_pitch = -ROT['kp_att']*th  - ROT['kd_att']*q  + _restaura(z, th,  p) - drot*q
    rhs = np.array([F_heave, M_roll, M_pitch])
    acc = np.linalg.solve(M_acoplada(z, p), rhs)     # <- acoplamento heave->atitude
    return [w, acc[0], pr, acc[1], q, acc[2]]


def simular(p, alvo, s0, t_end=20.0, n=2000, ma=None, rot=None):
    global MA, ROT
    if ma is not None: MA = ma
    if rot is not None: ROT = {**ROT, **rot}
    sol = solve_ivp(dyn, [0, t_end], s0, args=(p, alvo), method='DOP853',
                    dense_output=True, rtol=1e-7, atol=1e-7, max_step=0.02)
    t = np.linspace(0, t_end, n)
    z, w, phi, pr, th, q = sol.sol(t)
    return dict(t=t, z=z, phi=np.degrees(phi), theta=np.degrees(th),
                t_cross=t[np.argmin(np.abs(z))])


# ──────────────────────────────────────────────────────────────────
# IDENTIFICAÇÃO do conjunto identificável do modelo acoplado
# ──────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    alvo_map = {'AR->ÁGUA': lambda t: 1.0-0.25*t, 'ÁGUA->AR': lambda t: -3.0+0.30*t}
    s0_map = {'AR->ÁGUA': [1.0,0,0,0,0,0], 'ÁGUA->AR': [-3.0,0,0,0,0,0]}
    ens = []
    for binf, lbl in [('log_37_UnknownDate.bin','AR->ÁGUA'), ('log_38_UnknownDate.bin','ÁGUA->AR')]:
        d = read_bin(binf); t_tr = detect_transicao(d)[0]['t_boot']
        te, re, pe = _exp_att(d, t_tr, pre=4.0, pos=8.0); m = te >= 0
        ens.append((lbl, te[m], re[m]))

    # Parâmetros livres identificáveis: acoplamentos Zq, Kpz e restauração BG e Drot_agua.
    FREE = ['Zq', 'Kpz', 'BG', 'Drot_agua']
    BND = {'Zq': (0.0, 3.0), 'Kpz': (0.0, 3.0), 'BG': (0.002, 0.20), 'Drot_agua': (0.1, 10.0)}

    def apply(x):
        ma = dict(MA); rot = dict(ROT)
        for k, v in zip(FREE, x):
            (ma if k in ma else rot).__setitem__(k, v)
        return ma, rot

    def resid(x):
        ma, rot = apply(x); r = []
        for lbl, te, re in ens:
            s = simular(PARAMS_HYDRONE, alvo_map[lbl], s0_map[lbl], ma=ma, rot=rot)
            ts = s['t'] - s['t_cross']
            r.append(np.interp(te, ts, s['phi']) - re)
        return np.concatenate(r)

    x0 = np.array([MA['Zq'], MA['Kpz'], ROT['BG'], ROT['Drot_agua']])
    lo = np.array([BND[k][0] for k in FREE]); hi = np.array([BND[k][1] for k in FREE])
    print("Identificando modelo ACOPLADO (Zq, Kpz, BG, Drot_agua)...")
    rms0 = np.sqrt(np.mean(resid(x0)**2))
    res = least_squares(resid, x0, bounds=(lo, hi), x_scale='jac', max_nfev=400)
    rms1 = np.sqrt(np.mean(res.fun**2))
    print(f"  RMS roll: {rms0:.2f}° -> {rms1:.2f}°   (platô da Parte D era 1,68°)")
    for k, v in zip(FREE, res.x):
        l, h = BND[k]; flag = ' <- NO LIMITE' if (abs(v-l) < 1e-3 or abs(v-h) < 1e-3) else ' (interior ✓)'
        print(f"    {k:10s}={v:.4f}  [{l},{h}]{flag}")

    # overlay final com o modelo acoplado identificado
    ma, rot = apply(res.x)
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    fig.suptitle('Modelo ACOPLADO (massa adicionada heave↔atitude) — Roll sim x exp',
                 fontweight='bold')
    for ax, (binf, lbl) in zip(axes, [('log_37_UnknownDate.bin','AR->ÁGUA'),
                                       ('log_38_UnknownDate.bin','ÁGUA->AR')]):
        d = read_bin(binf); t_tr = detect_transicao(d)[0]['t_boot']
        te, re, pe = _exp_att(d, t_tr, pre=4.0, pos=8.0)
        s = simular(PARAMS_HYDRONE, alvo_map[lbl], s0_map[lbl], ma=ma, rot=rot)
        ts = s['t'] - s['t_cross']
        ax.plot(te, re, color='#d62728', lw=1.6, label='Roll exp')
        ax.plot(ts, s['phi'], color='#1971c2', lw=1.8, label='Roll sim (acoplado)')
        ax.axvline(0, color='k', ls=':', alpha=.5); ax.set_xlim(-4, 8)
        ax.set_title(lbl); ax.set_xlabel('t − t_transição [s]'); ax.set_ylabel('Roll Δ [°]')
        ax.legend(fontsize=9); ax.grid(alpha=.3)
    plt.tight_layout(rect=[0,0,1,0.95]); plt.savefig('parte_E_acoplado.png', dpi=110); plt.close()
    print("\nSalvo: parte_E_acoplado.png")
